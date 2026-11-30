"""HR-only operational metadata, reviewed CSV intake and filtered audit views."""
from __future__ import annotations
import csv
import io
from datetime import date, datetime, time, timedelta, timezone
from fastapi import Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Date, DateTime, ForeignKey, String, select, update
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, mapped_column
from app.models import Audit, Base, Dept, Employee, Hire, Position, now, uid

API='/api/v1'
CSV_FIELDS=['employeeNumber','displayName','departmentId','positionId','startDate']
SAFE_EXPORT_FIELDS=CSV_FIELDS+['departmentName','positionName','employmentStatus']
def camel(value):
    head,*tail=value.split('_');return head+''.join(part.title() for part in tail)
class Input(BaseModel):
    model_config=ConfigDict(alias_generator=camel,populate_by_name=True,extra='forbid',str_strip_whitespace=True)
class ContractIn(Input):
    employee_id:str
    contract_number:str=Field(min_length=1,max_length=80)
    contract_type:str=Field(default='fixed',pattern='^(fixed|open_ended)$')
    start_date:date
    end_date:date|None=None
    signed_date:date|None=None
class RenewIn(ContractIn):pass
class CSVIn(Input):csv_text:str=Field(min_length=1,max_length=256000)
class ConfirmIn(Input):preview_id:str=Field(min_length=1,max_length=32)
class Contract(Base):
    __tablename__='employment_contracts'
    id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid)
    employee_id:Mapped[str]=mapped_column(ForeignKey('employees.id'))
    contract_number:Mapped[str]=mapped_column(String(80),unique=True)
    contract_type:Mapped[str]=mapped_column(String(20))
    start_date:Mapped[date]=mapped_column(Date)
    end_date:Mapped[date|None]=mapped_column(Date,nullable=True)
    signed_date:Mapped[date|None]=mapped_column(Date,nullable=True)
    status:Mapped[str]=mapped_column(String(20),default='active')
    renewed_from:Mapped[str|None]=mapped_column(ForeignKey('employment_contracts.id'),nullable=True,unique=True)
    created_by:Mapped[str]=mapped_column(ForeignKey('users.id'))
    created_at:Mapped[datetime]=mapped_column(DateTime,default=now)
class ImportPreview(Base):
    __tablename__='employee_import_previews'
    id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid)
    actor_id:Mapped[str]=mapped_column(ForeignKey('users.id'))
    rows:Mapped[list]=mapped_column(JSON)
    expires_at:Mapped[datetime]=mapped_column(DateTime)
    used_at:Mapped[datetime|None]=mapped_column(DateTime,nullable=True)

def company_today():return datetime.now(timezone(timedelta(hours=8))).date()
def csv_safe(value):
    text=str(value or '')
    return "'"+text if text.startswith(('\t','\r','\n')) or text.lstrip().startswith(('=','+','-','@')) else text
def csv_response(rows,headers,filename):
    out=io.StringIO(newline='');writer=csv.writer(out);writer.writerow(headers)
    for row in rows:writer.writerow([csv_safe(row.get(key,'')) for key in headers])
    return Response(content='\ufeff'+out.getvalue(),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':f'attachment; filename="{filename}"','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
def parse_rows(text):
    try:
        reader=csv.DictReader(io.StringIO(text.lstrip('\ufeff'),newline=''),strict=True)
        if reader.fieldnames!=CSV_FIELDS:raise ValueError('CSV 表头必须依次为 '+','.join(CSV_FIELDS))
        rows=[]
        for number,row in enumerate(reader,2):
            if number>501:raise ValueError('一次最多导入 500 行')
            if None in row or any(value is None for value in row.values()):raise ValueError(f'第 {number} 行列数不正确')
            rows.append({key:value.strip() for key,value in row.items()})
        if not rows:raise ValueError('CSV 没有员工行')
        return rows
    except (csv.Error,UnicodeError,ValueError) as exc:raise HTTPException(422,str(exc)) from exc
def validate_rows(db,rows):
    errors=[];seen=set();today=company_today()
    for line,row in enumerate(rows,2):
        messages=[];number=row['employeeNumber']
        for field,max_len in [('employeeNumber',40),('displayName',100),('departmentId',32),('positionId',32)]:
            value=row[field]
            if not value or len(value)>max_len or any(ord(c)<32 or ord(c)==127 for c in value):messages.append(f'{field} 为空、过长或包含控制字符')
            if value.lstrip().startswith(('=','+','-','@')):messages.append(f'{field} 不允许电子表格公式前缀')
        if number in seen:messages.append('CSV 内工号重复')
        seen.add(number)
        if db.scalar(select(Employee.id).where(Employee.number==number)) or db.scalar(select(Hire.id).where(Hire.number==number,Hire.status=='submitted')):messages.append('工号已存在或已有待审批申请')
        department,position=db.get(Dept,row['departmentId']),db.get(Position,row['positionId'])
        if not department or not department.active or not position or not position.active or position.department_id!=department.id:messages.append('部门与岗位无效或不匹配')
        try:
            start=date.fromisoformat(row['startDate'])
            if start.isoformat()!=row['startDate'] or start>today:raise ValueError()
        except ValueError:messages.append('startDate 必须为不晚于公司当前日期的 YYYY-MM-DD')
        if messages:errors.append({'line':line,'messages':messages})
    return errors
def contract_json(db,item):
    employee=db.get(Employee,item.employee_id);days=(item.end_date-company_today()).days if item.end_date else None
    return {'id':item.id,'employeeId':item.employee_id,'employeeNumber':employee.number if employee else None,'displayName':employee.name if employee else None,'contractNumber':item.contract_number,'contractType':item.contract_type,'startDate':item.start_date.isoformat(),'endDate':item.end_date.isoformat() if item.end_date else None,'signedDate':item.signed_date.isoformat() if item.signed_date else None,'status':item.status,'renewedFrom':item.renewed_from,'daysRemaining':days,'reminder': 'expired' if days is not None and days<0 else 'due' if days is not None and days<=30 else None}
def contract_values(db,data):
    employee=db.get(Employee,data.employee_id)
    if not employee or employee.status=='departed':raise HTTPException(422,'员工不存在或已离职')
    if not data.contract_number.strip() or any(ord(c)<32 for c in data.contract_number):raise HTTPException(422,'合同编号无效')
    if data.contract_type=='fixed' and not data.end_date:raise HTTPException(422,'固定期限合同需要到期日期')
    if data.contract_type=='open_ended' and data.end_date:raise HTTPException(422,'无固定期限合同不填写到期日期')
    if data.end_date and data.end_date<data.start_date:raise HTTPException(422,'到期日期不能早于开始日期')
    if data.signed_date and data.signed_date>company_today():raise HTTPException(422,'签署日期不能晚于公司当前日期')
    return data.model_dump()

def register(app,ctx):
    dbdep,hr=ctx.dbdep,ctx.hr;audit=ctx.audit
    @app.get(API+'/contracts/reminders')
    def reminders(days:int=Query(30,ge=0,le=365),actor=Depends(hr),db:Session=Depends(dbdep)):
        cutoff=company_today()+timedelta(days=days)
        rows=db.scalars(select(Contract).where(Contract.status=='active',Contract.end_date<=cutoff).order_by(Contract.end_date)).all()
        return {'items':[contract_json(db,item) for item in rows],'asOf':company_today().isoformat(),'days':days}
    @app.get(API+'/contracts')
    def contracts(employee_id:str|None=None,actor=Depends(hr),db:Session=Depends(dbdep)):
        query=select(Contract).order_by(Contract.created_at.desc())
        if employee_id:query=query.where(Contract.employee_id==employee_id)
        return {'items':[contract_json(db,item) for item in db.scalars(query).all()]}
    @app.post(API+'/contracts',status_code=201)
    def add_contract(data:ContractIn,actor=Depends(hr),db:Session=Depends(dbdep)):
        item=Contract(**contract_values(db,data),created_by=actor.id);db.add(item)
        try:db.flush();audit(db,actor,'contract.created','contract',item.id);db.commit()
        except IntegrityError as exc:db.rollback();raise HTTPException(409,'合同编号已存在') from exc
        return contract_json(db,item)
    @app.post(API+'/contracts/{contract_id}/renewals',status_code=201)
    def renew(contract_id:str,data:RenewIn,actor=Depends(hr),db:Session=Depends(dbdep)):
        previous=db.get(Contract,contract_id)
        if not previous:raise HTTPException(404,'合同不存在')
        if previous.status!='active':raise HTTPException(409,'合同已续签')
        values=contract_values(db,data)
        if data.employee_id!=previous.employee_id:raise HTTPException(422,'续签必须属于同一员工')
        if data.start_date<=previous.start_date or (previous.end_date and data.start_date<=previous.end_date):raise HTTPException(422,'续签开始日期须晚于原合同结束日期')
        changed=db.execute(update(Contract).where(Contract.id==contract_id,Contract.status=='active').values(status='renewed')).rowcount
        if changed!=1:raise HTTPException(409,'合同已由其他人续签')
        item=Contract(**values,renewed_from=previous.id,created_by=actor.id);db.add(item)
        try:db.flush();audit(db,actor,'contract.renewed','contract',item.id,{'previousContractId':previous.id});db.commit()
        except IntegrityError as exc:db.rollback();raise HTTPException(409,'合同编号或续签记录已存在') from exc
        return contract_json(db,item)
    @app.get(API+'/data/employees/template')
    def template(actor=Depends(hr)):
        return csv_response([],CSV_FIELDS,'employee-import-template.csv')
    @app.post(API+'/data/employees/import-preview')
    def preview(data:CSVIn,actor=Depends(hr),db:Session=Depends(dbdep)):
        if len(data.csv_text.encode('utf-8'))>256000:raise HTTPException(422,'CSV 的 UTF-8 大小不能超过 256 KB')
        rows=parse_rows(data.csv_text);errors=validate_rows(db,rows);item=None
        if not errors:
            item=ImportPreview(actor_id=actor.id,rows=rows,expires_at=now()+timedelta(minutes=30));db.add(item);db.flush()
        audit(db,actor,'employee_import.previewed','employee_import',item.id if item else 'invalid',{'rowCount':len(rows),'errorCount':len(errors)});db.commit()
        return {'previewId':item.id if item else None,'rows':rows,'errors':errors,'canConfirm':not errors,'expiresAt':item.expires_at.isoformat()+'Z' if item else None}
    @app.post(API+'/data/employees/import-confirm',status_code=201)
    def confirm(data:ConfirmIn,actor=Depends(hr),db:Session=Depends(dbdep)):
        item=db.get(ImportPreview,data.preview_id)
        if not item or item.actor_id!=actor.id:raise HTTPException(404,'导入预览不存在')
        if item.used_at or item.expires_at<=now():raise HTTPException(409,'预览已使用或已过期，请重新预览')
        claimed=db.execute(update(ImportPreview).where(ImportPreview.id==item.id,ImportPreview.used_at.is_(None)).values(used_at=now())).rowcount
        if claimed!=1:raise HTTPException(409,'该预览已使用')
        errors=validate_rows(db,item.rows)
        if errors:raise HTTPException(409,'数据已变化，请重新预览并处理冲突')
        ids=[]
        for row in item.rows:
            hire=Hire(number=row['employeeNumber'],name=row['displayName'],department_id=row['departmentId'],position_id=row['positionId'],start_date=date.fromisoformat(row['startDate']),created_by=actor.id,status='submitted');db.add(hire);db.flush();ids.append(hire.id);audit(db,actor,'onboarding.submitted','onboarding',hire.id,{'source':'csv','previewId':item.id})
        audit(db,actor,'employee_import.confirmed','employee_import',item.id,{'count':len(ids)});db.commit()
        return {'requestIds':ids,'count':len(ids),'status':'submitted','message':'已创建入职申请，需其他人事或管理员审批后建档'}
    @app.get(API+'/data/employees/export')
    def export(actor=Depends(hr),db:Session=Depends(dbdep)):
        rows=[]
        for employee in db.scalars(select(Employee).order_by(Employee.number)).all():
            dept,pos=db.get(Dept,employee.department_id),db.get(Position,employee.position_id)
            rows.append({'employeeNumber':employee.number,'displayName':employee.name,'departmentId':employee.department_id,'positionId':employee.position_id,'startDate':employee.start_date.isoformat(),'departmentName':dept.name if dept else '', 'positionName':pos.name if pos else '', 'employmentStatus':employee.status})
        audit(db,actor,'employees.exported','employee_export','csv',{'count':len(rows),'fields':SAFE_EXPORT_FIELDS});db.commit();return csv_response(rows,SAFE_EXPORT_FIELDS,'employees-safe.csv')
    @app.get(API+'/operations/audit-events')
    def events(action:str|None=Query(None,max_length=80),kind:str|None=Query(None,max_length=50),actor_id:str|None=Query(None,max_length=32),from_date:date|None=None,to_date:date|None=None,limit:int=Query(200,ge=1,le=500),actor=Depends(hr),db:Session=Depends(dbdep)):
        if from_date and to_date and from_date>to_date:raise HTTPException(422,'开始日期不能晚于结束日期')
        query=select(Audit).order_by(Audit.at.desc(),Audit.id.desc()).limit(limit)
        if action:query=query.where(Audit.action==action)
        if kind:query=query.where(Audit.kind==kind)
        if actor_id:query=query.where(Audit.actor_id==actor_id)
        if from_date:query=query.where(Audit.at>=datetime.combine(from_date,time.min))
        if to_date:query=query.where(Audit.at<=datetime.combine(to_date,time.max))
        return {'items':[{'id':item.id,'actorId':item.actor_id,'action':item.action,'resourceType':item.kind,'resourceId':item.resource_id,'details':item.details,'createdAt':item.at.isoformat()+'Z'} for item in db.scalars(query).all()]}
