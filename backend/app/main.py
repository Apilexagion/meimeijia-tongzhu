from __future__ import annotations
import hashlib,hmac,os,secrets
from datetime import date,datetime,timedelta
from pathlib import Path
from typing import Generator
from fastapi import Depends,FastAPI,HTTPException,Request,Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,ConfigDict,Field
from sqlalchemy import Boolean,Date,DateTime,ForeignKey,Integer,String,Text,UniqueConstraint,select
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import DeclarativeBase,Mapped,Session,mapped_column,sessionmaker
from app.config import create_database_engine
API='/api/v1';ROLES={'admin','hr','manager','knowledge_editor','knowledge_reviewer','employee'};HR={'admin','hr'}
FRONTEND_DIRECTORY=Path(__file__).resolve().parents[2]/'frontend'
def now():return datetime.utcnow()
def uid():return secrets.token_hex(16)
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def hash_password(p):
 salt=secrets.token_bytes(16);return 'scrypt$%s$%s'%(salt.hex(),hashlib.scrypt(p.encode(),salt=salt,n=2**14,r=8,p=1).hex())
def verify_password(p,encoded):
 try:
  scheme,salt,expected=encoded.split('$',2);actual=hashlib.scrypt(p.encode(),salt=bytes.fromhex(salt),n=2**14,r=8,p=1).hex();return scheme=='scrypt' and hmac.compare_digest(actual,expected)
 except (ValueError,TypeError):return False
def camel(s):
 a,*b=s.split('_');return a+''.join(x.title() for x in b)
class In(BaseModel):model_config=ConfigDict(alias_generator=camel,populate_by_name=True,extra='forbid')
class Login(In):username:str=Field(min_length=1,max_length=80);password:str=Field(min_length=1,max_length=256)
class UserIn(In):username:str=Field(min_length=3,max_length=80,pattern=r'^[A-Za-z0-9._-]+$');password:str=Field(min_length=12,max_length=256);role:str;employee_id:str|None=None
class DeptIn(In):name:str=Field(min_length=1,max_length=100)
class PosIn(In):name:str=Field(min_length=1,max_length=100);department_id:str
class HireIn(In):employee_number:str=Field(min_length=1,max_length=40);display_name:str=Field(min_length=1,max_length=100);department_id:str;position_id:str;start_date:date
class Decision(In):action:str;comment:str|None=Field(default=None,max_length=500)
class SpaceIn(In):
 name:str=Field(min_length=1,max_length=120);description:str='';read_roles:list[str]=Field(default_factory=lambda:list(ROLES));department_ids:list[str]=Field(default_factory=list);editor_roles:list[str]=Field(default_factory=lambda:['admin','knowledge_editor']);reviewer_roles:list[str]=Field(default_factory=lambda:['admin','knowledge_reviewer'])
class DocIn(In):space_id:str;title:str=Field(min_length=1,max_length=200);markdown:str=Field(min_length=1,max_length=500000);requires_acknowledgement:bool=False
class DocPatch(In):title:str|None=None;markdown:str|None=None;requires_acknowledgement:bool|None=None
class Base(DeclarativeBase):pass
class User(Base):
 __tablename__='users';id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);username:Mapped[str]=mapped_column(String(80),unique=True);password_hash:Mapped[str]=mapped_column(String(256));role:Mapped[str]=mapped_column(String(32));employee_id:Mapped[str|None]=mapped_column(ForeignKey('employees.id'),unique=True,nullable=True);active:Mapped[bool]=mapped_column(Boolean,default=True)
class Sess(Base):
 __tablename__='sessions';token:Mapped[str]=mapped_column(String(64),primary_key=True);user_id:Mapped[str]=mapped_column(ForeignKey('users.id'));csrf:Mapped[str]=mapped_column(String(64));expires:Mapped[datetime]=mapped_column(DateTime)
class Dept(Base):
 __tablename__='departments';id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);name:Mapped[str]=mapped_column(String(100),unique=True);active:Mapped[bool]=mapped_column(Boolean,default=True)
class Position(Base):
 __tablename__='positions';__table_args__=(UniqueConstraint('department_id','name'),);id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);name:Mapped[str]=mapped_column(String(100));department_id:Mapped[str]=mapped_column(ForeignKey('departments.id'));active:Mapped[bool]=mapped_column(Boolean,default=True)
class Employee(Base):
 __tablename__='employees';id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);number:Mapped[str]=mapped_column(String(40),unique=True);name:Mapped[str]=mapped_column(String(100));department_id:Mapped[str]=mapped_column(ForeignKey('departments.id'));position_id:Mapped[str]=mapped_column(ForeignKey('positions.id'));status:Mapped[str]=mapped_column(String(20),default='active');start_date:Mapped[date]=mapped_column(Date)
class Hire(Base):
 __tablename__='onboarding';id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);number:Mapped[str]=mapped_column(String(40));name:Mapped[str]=mapped_column(String(100));department_id:Mapped[str]=mapped_column(ForeignKey('departments.id'));position_id:Mapped[str]=mapped_column(ForeignKey('positions.id'));start_date:Mapped[date]=mapped_column(Date);status:Mapped[str]=mapped_column(String(20),default='submitted');created_by:Mapped[str]=mapped_column(ForeignKey('users.id'));decided_by:Mapped[str|None]=mapped_column(String(32),nullable=True);employee_id:Mapped[str|None]=mapped_column(ForeignKey('employees.id'),nullable=True);comment:Mapped[str|None]=mapped_column(String(500),nullable=True);decided_at:Mapped[datetime|None]=mapped_column(DateTime,nullable=True)
class Space(Base):
 __tablename__='spaces';id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);name:Mapped[str]=mapped_column(String(120),unique=True);description:Mapped[str]=mapped_column(String(500),default='');read_roles:Mapped[list]=mapped_column(JSON,default=list);editor_roles:Mapped[list]=mapped_column(JSON,default=list);reviewer_roles:Mapped[list]=mapped_column(JSON,default=list);department_ids:Mapped[list]=mapped_column(JSON,default=list)
class Doc(Base):
 __tablename__='documents';id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);space_id:Mapped[str]=mapped_column(ForeignKey('spaces.id'));title:Mapped[str]=mapped_column(String(200));markdown:Mapped[str]=mapped_column(Text);required:Mapped[bool]=mapped_column(Boolean,default=False);status:Mapped[str]=mapped_column(String(20),default='draft');version:Mapped[int]=mapped_column(Integer,default=0);revision:Mapped[int]=mapped_column(Integer,default=1);published_revision:Mapped[int]=mapped_column(Integer,default=0);owner:Mapped[str]=mapped_column(ForeignKey('users.id'))
class Version(Base):
 __tablename__='versions';__table_args__=(UniqueConstraint('document_id','number'),);id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);document_id:Mapped[str]=mapped_column(ForeignKey('documents.id'));number:Mapped[int]=mapped_column(Integer);title:Mapped[str]=mapped_column(String(200));markdown:Mapped[str]=mapped_column(Text);required:Mapped[bool]=mapped_column(Boolean);published_by:Mapped[str]=mapped_column(ForeignKey('users.id'));published_at:Mapped[datetime]=mapped_column(DateTime,default=now)
class Assignment(Base):
 __tablename__='assignments';__table_args__=(UniqueConstraint('employee_id','document_id','version_id'),);id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);employee_id:Mapped[str]=mapped_column(ForeignKey('employees.id'));document_id:Mapped[str]=mapped_column(ForeignKey('documents.id'));version_id:Mapped[str]=mapped_column(ForeignKey('versions.id'));status:Mapped[str]=mapped_column(String(20),default='pending');completed_at:Mapped[datetime|None]=mapped_column(DateTime,nullable=True)
class Ack(Base):
 __tablename__='acknowledgements';id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);assignment_id:Mapped[str]=mapped_column(ForeignKey('assignments.id'),unique=True);employee_id:Mapped[str]=mapped_column(ForeignKey('employees.id'));document_id:Mapped[str]=mapped_column(ForeignKey('documents.id'));version_id:Mapped[str]=mapped_column(ForeignKey('versions.id'));at:Mapped[datetime]=mapped_column(DateTime,default=now)
class Audit(Base):
 __tablename__='audit';id:Mapped[str]=mapped_column(String(32),primary_key=True,default=uid);actor_id:Mapped[str|None]=mapped_column(String(32),nullable=True);action:Mapped[str]=mapped_column(String(80));kind:Mapped[str]=mapped_column(String(50));resource_id:Mapped[str]=mapped_column(String(64));details:Mapped[dict]=mapped_column(JSON,default=dict);at:Mapped[datetime]=mapped_column(DateTime,default=now)
def emp_json(e):return {'id':e.id,'employeeNumber':e.number,'displayName':e.name,'departmentId':e.department_id,'positionId':e.position_id,'employmentStatus':e.status,'startDate':e.start_date.isoformat()}
def audit(db,u,action,kind,rid,details=None):db.add(Audit(actor_id=u.id if u else None,action=action,kind=kind,resource_id=rid,details=details or {}))
def can_read(u,e,s):return u.role in set(s.read_roles+s.editor_roles+s.reviewer_roles) and (not s.department_ids or u.role=='admin' or bool(e and e.department_id in s.department_ids))
def create_app(database_url=None,cookie_secure=None):
 engine=create_database_engine(database_url);factory=sessionmaker(engine,expire_on_commit=False,class_=Session);Base.metadata.create_all(engine)
 secure=cookie_secure if cookie_secure is not None else os.getenv('TONGZHU_COOKIE_SECURE','true').lower()=='true';app=FastAPI(title='美美佳·同筑 API',version='0.1.0');app.state.session_factory=factory;app.state.engine=engine
 def dbdep()->Generator[Session,None,None]:
  db=factory()
  try:yield db
  finally:db.close()
 def current(req:Request,db:Session=Depends(dbdep)):
  raw=req.cookies.get('tz_session')
  if not raw:raise HTTPException(401,'请先登录')
  s=db.get(Sess,digest(raw))
  if not s or s.expires<=now():raise HTTPException(401,'会话无效或已过期')
  u=db.get(User,s.user_id)
  if not u or not u.active:raise HTTPException(401,'账号已停用')
  if req.method not in {'GET','HEAD','OPTIONS'}:
   c=req.cookies.get('tz_csrf','');h=req.headers.get('x-csrf-token','')
   if not c or not h or not hmac.compare_digest(c,h) or not hmac.compare_digest(digest(c),s.csrf):raise HTTPException(403,'CSRF 校验失败')
  return u
 def hr(u:User=Depends(current)):
  if u.role not in HR:raise HTTPException(403,'需要人事管理权限')
  return u
 def employee_of(db,u):return db.get(Employee,u.employee_id) if u.employee_id else None
 def person_name(db,user_id):
  user=db.get(User,user_id) if user_id else None
  employee=employee_of(db,user) if user else None
  return employee.name if employee else user.username if user else None
 def employee_view(db,employee):
  department,position=db.get(Dept,employee.department_id),db.get(Position,employee.position_id)
  account=db.scalar(select(User).where(User.employee_id==employee.id))
  return {**emp_json(employee),'departmentName':department.name if department else None,'positionName':position.name if position else None,'username':account.username if account else None,'accountLinked':account is not None}
 def hire_view(db,hire,actor):
  department,position=db.get(Dept,hire.department_id),db.get(Position,hire.position_id)
  submitted=db.scalar(select(Audit).where(Audit.kind=='onboarding',Audit.resource_id==hire.id,Audit.action=='onboarding.submitted').order_by(Audit.at).limit(1))
  return {'id':hire.id,'employeeNumber':hire.number,'displayName':hire.name,'departmentId':hire.department_id,'departmentName':department.name if department else None,'positionId':hire.position_id,'positionName':position.name if position else None,'startDate':hire.start_date.isoformat(),'status':hire.status,'createdBy':hire.created_by,'createdByName':person_name(db,hire.created_by),'createdAt':submitted.at.isoformat()+'Z' if submitted else None,'decidedBy':hire.decided_by,'decidedByName':person_name(db,hire.decided_by),'decidedAt':hire.decided_at.isoformat()+'Z' if hire.decided_at else None,'comment':hire.comment,'employeeId':hire.employee_id,'canDecide':actor.role in HR and hire.status=='submitted' and hire.created_by!=actor.id}
 def space_capabilities(user,employee,space):
  visible=can_read(user,employee,space)
  return {'canEdit':visible and user.role in space.editor_roles,'canPublish':visible and user.role in space.reviewer_roles}
 def document_view(db,document,space,user,employee,include_content=False,published_only=False):
  abilities=space_capabilities(user,employee,space)
  manage=(abilities['canEdit'] or abilities['canPublish']) and not published_only
  version=db.scalar(select(Version).where(Version.document_id==document.id,Version.number==document.version)) if document.version else None
  if not manage and not version:return None
  source=document if manage else version
  result={'id':document.id,'spaceId':document.space_id,'title':source.title,'status':document.status if manage else 'published','version':document.version,'currentVersion':document.version,'contentVersion':document.version if not manage or document.status=='published' else None,'requiresAcknowledgement':source.required,'canEdit':abilities['canEdit'],'canPublish':abilities['canPublish'] and document.status=='in_review' and document.revision>document.published_revision,'canSubmit':abilities['canEdit'] and document.status=='draft' and document.revision>document.published_revision}
  if include_content:result.update({'markdown':source.markdown,'versionId':version.id if version else None})
  return result
 @app.get('/health/live')
 def live():return {'status':'ok'}
 @app.get('/health/ready')
 def ready(db:Session=Depends(dbdep)):db.execute(select(1));return {'status':'ready'}
 @app.post(f'{API}/auth/sessions',status_code=201)
 def login(data:Login,res:Response,db:Session=Depends(dbdep)):
  u=db.scalar(select(User).where(User.username==data.username))
  if not u or not u.active or not verify_password(data.password,u.password_hash):raise HTTPException(401,'用户名或密码错误')
  token,csrf=secrets.token_urlsafe(32),secrets.token_urlsafe(32);exp=now()+timedelta(hours=12);db.add(Sess(token=digest(token),user_id=u.id,csrf=digest(csrf),expires=exp));db.commit();res.set_cookie('tz_session',token,max_age=43200,httponly=True,secure=secure,samesite='strict',path=API);res.set_cookie('tz_csrf',csrf,max_age=43200,httponly=False,secure=secure,samesite='strict',path=API);res.headers['Cache-Control']='no-store';return {'id':u.id,'username':u.username,'role':u.role,'employeeId':u.employee_id,'csrfToken':csrf}
 @app.get(f'{API}/auth/me')
 def me(req:Request,res:Response,u:User=Depends(current),db:Session=Depends(dbdep)):
  session=db.get(Sess,digest(req.cookies.get('tz_session','')));csrf=req.cookies.get('tz_csrf','')
  if not csrf or not session or not hmac.compare_digest(digest(csrf),session.csrf):raise HTTPException(403,'CSRF 校验失败，请重新登录')
  e=employee_of(db,u);res.headers['Cache-Control']='no-store';return {'id':u.id,'username':u.username,'role':u.role,'employeeId':u.employee_id,'employee':emp_json(e) if e else None,'csrfToken':csrf}
 @app.delete(f'{API}/auth/session',status_code=204)
 def logout(req:Request,res:Response,u:User=Depends(current),db:Session=Depends(dbdep)):
  s=db.get(Sess,digest(req.cookies.get('tz_session','')))
  if s:db.delete(s);db.commit()
  res.delete_cookie('tz_session',path=API,secure=secure,httponly=True,samesite='strict');res.delete_cookie('tz_csrf',path=API,secure=secure,samesite='strict');res.status_code=204;return res
 @app.post(f'{API}/admin/users',status_code=201)
 def add_user(data:UserIn,actor:User=Depends(hr),db:Session=Depends(dbdep)):
  if data.role not in ROLES:raise HTTPException(422,'无效角色')
  if actor.role!='admin' and data.role in {'admin','hr','knowledge_reviewer'}:raise HTTPException(403,'只有管理员可分配此角色')
  if data.employee_id and not db.get(Employee,data.employee_id):raise HTTPException(404,'员工不存在')
  u=User(username=data.username,password_hash=hash_password(data.password),role=data.role,employee_id=data.employee_id);db.add(u)
  try:db.flush();audit(db,actor,'user.created','user',u.id);db.commit()
  except Exception as exc:db.rollback();raise HTTPException(409,'用户名或员工账号已存在') from exc
  return {'id':u.id,'username':u.username,'role':u.role,'employeeId':u.employee_id}
 @app.get(f'{API}/departments')
 def departments(u:User=Depends(current),db:Session=Depends(dbdep)):return {'items':[{'id':x.id,'name':x.name,'active':x.active} for x in db.scalars(select(Dept).order_by(Dept.name)).all()]}
 @app.post(f'{API}/departments',status_code=201)
 def add_dept(data:DeptIn,actor:User=Depends(hr),db:Session=Depends(dbdep)):
  x=Dept(name=data.name.strip());db.add(x)
  try:db.flush();audit(db,actor,'department.created','department',x.id);db.commit()
  except Exception as exc:db.rollback();raise HTTPException(409,'部门名称已存在') from exc
  return {'id':x.id,'name':x.name}
 @app.get(f'{API}/positions')
 def positions(department_id:str|None=None,u:User=Depends(current),db:Session=Depends(dbdep)):
  q=select(Position).order_by(Position.name)
  if department_id:q=q.where(Position.department_id==department_id)
  return {'items':[{'id':x.id,'name':x.name,'departmentId':x.department_id} for x in db.scalars(q).all()]}
 @app.post(f'{API}/positions',status_code=201)
 def add_pos(data:PosIn,actor:User=Depends(hr),db:Session=Depends(dbdep)):
  d=db.get(Dept,data.department_id)
  if not d or not d.active:raise HTTPException(422,'部门不存在或已停用')
  x=Position(name=data.name.strip(),department_id=d.id);db.add(x)
  try:db.flush();audit(db,actor,'position.created','position',x.id);db.commit()
  except Exception as exc:db.rollback();raise HTTPException(409,'该部门下岗位名称已存在') from exc
  return {'id':x.id,'name':x.name,'departmentId':x.department_id}
 @app.post(f'{API}/onboarding-requests',status_code=201)
 def create_hire(data:HireIn,actor:User=Depends(hr),db:Session=Depends(dbdep)):
  d,p=db.get(Dept,data.department_id),db.get(Position,data.position_id)
  if not d or not d.active or not p or not p.active or p.department_id!=d.id:raise HTTPException(422,'部门与岗位无效或不匹配')
  if data.start_date>date.today():raise HTTPException(422,'当前版本不支持未来生效日期；请在生效日再提交')
  if db.scalar(select(Employee).where(Employee.number==data.employee_number)):raise HTTPException(409,'工号已存在')
  x=Hire(number=data.employee_number,name=data.display_name,department_id=d.id,position_id=p.id,start_date=data.start_date,created_by=actor.id);db.add(x);db.flush();audit(db,actor,'onboarding.submitted','onboarding',x.id);db.commit();return {'id':x.id,'status':x.status}
 @app.get(f'{API}/onboarding-requests')
 def hires(status:str|None=None,actor:User=Depends(hr),db:Session=Depends(dbdep)):
  if status is not None and status not in {'submitted','approved','rejected'}:raise HTTPException(422,'不支持的申请状态')
  query=select(Hire)
  if status:query=query.where(Hire.status==status)
  items=[hire_view(db,hire,actor) for hire in db.scalars(query).all()]
  items.sort(key=lambda item:(item['createdAt'] or '',item['id']),reverse=True)
  return {'items':items}
 @app.get(f'{API}/onboarding-requests/{{request_id}}')
 def get_hire(request_id:str,actor:User=Depends(hr),db:Session=Depends(dbdep)):
  hire=db.get(Hire,request_id)
  if not hire:raise HTTPException(404,'入职申请不存在')
  return hire_view(db,hire,actor)
 @app.post(f'{API}/onboarding-requests/{{request_id}}/decision')
 def decide(request_id:str,data:Decision,actor:User=Depends(hr),db:Session=Depends(dbdep)):
  x=db.get(Hire,request_id)
  if not x:raise HTTPException(404,'入职申请不存在')
  if x.status!='submitted':raise HTTPException(409,'当前申请状态不可审批')
  if x.created_by==actor.id:raise HTTPException(422,'申请人不能审批自己的申请')
  if data.action not in {'approve','reject'}:raise HTTPException(422,'action 仅支持 approve 或 reject')
  if data.action=='approve':
   d,p=db.get(Dept,x.department_id),db.get(Position,x.position_id)
   if not d or not d.active or not p or not p.active or p.department_id!=d.id:raise HTTPException(409,'部门或岗位不可用')
   if db.scalar(select(Employee).where(Employee.number==x.number)):raise HTTPException(409,'工号已被使用')
   e=Employee(number=x.number,name=x.name,department_id=d.id,position_id=p.id,start_date=x.start_date);db.add(e);db.flush();x.employee_id=e.id
   for s in db.scalars(select(Space)).all():
    if 'employee' not in s.read_roles:continue
    if s.department_ids and d.id not in s.department_ids:continue
    for doc in db.scalars(select(Doc).where(Doc.space_id==s.id,Doc.version>0)).all():
     v=db.scalar(select(Version).where(Version.document_id==doc.id,Version.number==doc.version))
     if v and v.required:db.add(Assignment(employee_id=e.id,document_id=doc.id,version_id=v.id))
  x.status='approved' if data.action=='approve' else 'rejected';x.decided_by=actor.id;x.comment=data.comment;x.decided_at=now();audit(db,actor,'onboarding.'+x.status,'onboarding',x.id,{'employeeId':x.employee_id});db.commit();return {'id':x.id,'status':x.status,'employeeId':x.employee_id}
 @app.get(f'{API}/employees')
 def employees(actor:User=Depends(hr),db:Session=Depends(dbdep)):return {'items':[employee_view(db,e) for e in db.scalars(select(Employee).order_by(Employee.number)).all()]}
 @app.get(f'{API}/employees/{{employee_id}}')
 def employee_detail(employee_id:str,u:User=Depends(current),db:Session=Depends(dbdep)):
  employee=db.get(Employee,employee_id)
  if not employee or (u.role not in HR and u.employee_id!=employee.id):raise HTTPException(404,'员工不存在')
  return employee_view(db,employee)
 @app.get(f'{API}/me/employee')
 def my_employee(u:User=Depends(current),db:Session=Depends(dbdep)):
  e=employee_of(db,u)
  if not e:raise HTTPException(404,'账号尚未关联员工档案')
  return emp_json(e)
 @app.post(f'{API}/knowledge/spaces',status_code=201)
 def add_space(data:SpaceIn,actor:User=Depends(current),db:Session=Depends(dbdep)):
  if actor.role!='admin':raise HTTPException(403,'只有管理员可创建知识空间')
  if any(r not in ROLES for r in data.read_roles+data.editor_roles+data.reviewer_roles):raise HTTPException(422,'知识空间包含无效角色')
  if any(not db.get(Dept,d) for d in data.department_ids):raise HTTPException(422,'授权部门不存在')
  s=Space(**data.model_dump());db.add(s)
  try:db.flush();audit(db,actor,'space.created','space',s.id);db.commit()
  except Exception as exc:db.rollback();raise HTTPException(409,'知识空间名称已存在') from exc
  return {'id':s.id,'name':s.name}
 @app.get(f'{API}/knowledge/spaces')
 def spaces(u:User=Depends(current),db:Session=Depends(dbdep)):
  e=employee_of(db,u);return {'items':[{'id':s.id,'name':s.name,'description':s.description,'departmentIds':s.department_ids,'readRoles':s.read_roles,'editorRoles':s.editor_roles,'reviewerRoles':s.reviewer_roles,**space_capabilities(u,e,s)} for s in db.scalars(select(Space).order_by(Space.name)).all() if can_read(u,e,s)]}
 @app.post(f'{API}/knowledge/documents',status_code=201)
 def add_doc(data:DocIn,actor:User=Depends(current),db:Session=Depends(dbdep)):
  s=db.get(Space,data.space_id)
  if not s or actor.role not in s.editor_roles or not can_read(actor,employee_of(db,actor),s):raise HTTPException(404,'知识空间不存在或不可编辑')
  d=Doc(space_id=s.id,title=data.title,markdown=data.markdown,required=data.requires_acknowledgement,owner=actor.id);db.add(d);db.flush();audit(db,actor,'document.created','document',d.id);db.commit();return {'id':d.id,'status':d.status,'version':d.version}
 @app.patch(f'{API}/knowledge/documents/{{document_id}}')
 def edit_doc(document_id:str,data:DocPatch,actor:User=Depends(current),db:Session=Depends(dbdep)):
  d=db.get(Doc,document_id);s=db.get(Space,d.space_id) if d else None
  if not d or not s or actor.role not in s.editor_roles or not can_read(actor,employee_of(db,actor),s):raise HTTPException(404,'文档不存在或不可编辑')
  vals=data.model_dump(exclude_unset=True)
  if not vals:raise HTTPException(422,'至少提供一个待更新字段')
  for k,v in vals.items():setattr(d,{'requires_acknowledgement':'required'}.get(k,k),v)
  d.revision+=1
  d.status='draft'
  audit(db,actor,'document.updated','document',d.id);db.commit();return {'id':d.id,'status':d.status,'version':d.version}
 @app.post(f'{API}/knowledge/documents/{{document_id}}/publish')
 def publish(document_id:str,actor:User=Depends(current),db:Session=Depends(dbdep)):
  d=db.get(Doc,document_id);s=db.get(Space,d.space_id) if d else None
  if not d or not s or actor.role not in s.reviewer_roles or not can_read(actor,employee_of(db,actor),s):raise HTTPException(404,'文档不存在或不可发布')
  if d.status!='in_review':raise HTTPException(409,'文档须先提交审核')
  if not d.title.strip() or not d.markdown.strip():raise HTTPException(422,'标题和正文不能为空')
  if d.revision<=d.published_revision:raise HTTPException(409,'内容没有新修改')
  v=Version(document_id=d.id,number=d.version+1,title=d.title,markdown=d.markdown,required=d.required,published_by=actor.id);db.add(v);db.flush();d.version=v.number;d.published_revision=d.revision;d.status='published'
  for old in db.scalars(select(Assignment).where(Assignment.document_id==d.id,Assignment.status=='pending')).all():old.status='superseded'
  if v.required and 'employee' in s.read_roles:
   q=select(Employee).where(Employee.status=='active')
   if s.department_ids:q=q.where(Employee.department_id.in_(s.department_ids))
   for e in db.scalars(q).all():db.add(Assignment(employee_id=e.id,document_id=d.id,version_id=v.id))
  audit(db,actor,'document.published','document',d.id,{'version':v.number});db.commit();return {'id':d.id,'status':d.status,'version':v.number,'versionId':v.id}
 @app.post(f'{API}/knowledge/documents/{{document_id}}/submit-review')
 def submit_review(document_id:str,actor:User=Depends(current),db:Session=Depends(dbdep)):
  d=db.get(Doc,document_id);s=db.get(Space,d.space_id) if d else None
  if not d or not s or actor.role not in s.editor_roles or not can_read(actor,employee_of(db,actor),s):raise HTTPException(404,'文档不存在或不可编辑')
  if d.revision<=d.published_revision:raise HTTPException(409,'文档没有待审核的修改')
  d.status='in_review';audit(db,actor,'document.submitted_for_review','document',d.id,{'revision':d.revision});db.commit();return {'id':d.id,'status':d.status}
 @app.get(f'{API}/knowledge/documents')
 def docs(space_id:str|None=None,spaceId:str|None=None,u:User=Depends(current),db:Session=Depends(dbdep)):
  if not (space_id or spaceId) or (space_id and spaceId and space_id!=spaceId):raise HTTPException(422,'请提供一致的知识空间 ID')
  space_id=space_id or spaceId
  s,e=db.get(Space,space_id),employee_of(db,u)
  if not s or not can_read(u,e,s):raise HTTPException(404,'知识空间不可见')
  items=[item for d in db.scalars(select(Doc).where(Doc.space_id==s.id)).all() if (item:=document_view(db,d,s,u,e)) is not None]
  items.sort(key=lambda item:item['title'])
  return {'items':items}
 @app.get(f'{API}/knowledge/documents/{{document_id}}')
 def get_doc(document_id:str,published:bool=False,u:User=Depends(current),db:Session=Depends(dbdep)):
  d=db.get(Doc,document_id)
  if not d:raise HTTPException(404,'文档不可见')
  s,e=db.get(Space,d.space_id),employee_of(db,u)
  if not s or not can_read(u,e,s):raise HTTPException(404,'文档不可见')
  result=document_view(db,d,s,u,e,include_content=True,published_only=published)
  if result is None:raise HTTPException(404,'文档不可见')
  return result
 @app.get(f'{API}/me/learning-assignments')
 def assignments(u:User=Depends(current),db:Session=Depends(dbdep)):
  e=employee_of(db,u)
  if not e:raise HTTPException(404,'账号尚未关联员工档案')
  rows=db.execute(select(Assignment,Doc,Version).join(Doc,Assignment.document_id==Doc.id).join(Version,Assignment.version_id==Version.id).where(Assignment.employee_id==e.id)).all();out=[]
  for a,d,v in rows:
   s=db.get(Space,d.space_id)
   if s and can_read(u,e,s):out.append({'id':a.id,'documentId':d.id,'title':v.title,'version':v.number,'versionId':v.id,'status':a.status,'currentVersion':d.version,'requiresRelearning':d.version>v.number})
  return {'items':out}
 @app.post(f'{API}/me/learning-assignments/{{assignment_id}}/acknowledgements',status_code=201)
 def acknowledge(assignment_id:str,u:User=Depends(current),db:Session=Depends(dbdep)):
  e=employee_of(db,u);a=db.get(Assignment,assignment_id)
  if not e or not a or a.employee_id!=e.id:raise HTTPException(404,'学习任务不存在')
  d,v=db.get(Doc,a.document_id),db.get(Version,a.version_id);s=db.get(Space,d.space_id) if d else None
  if not d or not v or not s or not can_read(u,e,s):raise HTTPException(404,'学习任务不存在')
  if a.status!='pending':raise HTTPException(409,'该学习任务已完成')
  if v.number!=d.version:raise HTTPException(409,'文档已更新，请完成最新版本学习')
  a.status='completed';a.completed_at=now();db.add(Ack(assignment_id=a.id,employee_id=e.id,document_id=d.id,version_id=v.id));audit(db,u,'learning.acknowledged','document',d.id,{'version':v.number});db.commit();return {'assignmentId':a.id,'status':a.status,'versionId':v.id}
 @app.get(f'{API}/employees/{{employee_id}}/learning-records')
 def records(employee_id:str,u:User=Depends(current),db:Session=Depends(dbdep)):
  e=db.get(Employee,employee_id)
  if not e or (u.role not in HR and u.employee_id!=e.id):raise HTTPException(404,'员工不存在')
  rows=db.execute(select(Ack,Version).join(Version,Ack.version_id==Version.id).where(Ack.employee_id==e.id)).all();return {'items':[{'documentId':a.document_id,'title':v.title,'versionId':a.version_id,'version':v.number,'acknowledgedAt':a.at.isoformat()+'Z'} for a,v in rows]}
 @app.get(f'{API}/admin/audit-events')
 def audit_events(actor:User=Depends(hr),db:Session=Depends(dbdep)):
  rows=db.scalars(select(Audit).order_by(Audit.at.desc()).limit(200)).all();return {'items':[{'id':a.id,'actorId':a.actor_id,'action':a.action,'resourceType':a.kind,'resourceId':a.resource_id,'details':a.details,'createdAt':a.at.isoformat()+'Z'} for a in rows]}
 frontend_directory=FRONTEND_DIRECTORY
 @app.get('/',include_in_schema=False)
 def frontend_index():
  index=frontend_directory/'index.html'
  if not index.is_file():raise HTTPException(404,'业务前端尚未安装')
  return FileResponse(index,headers={'Cache-Control':'no-cache'})
 if (frontend_directory/'assets').is_dir():app.mount('/assets',StaticFiles(directory=frontend_directory/'assets'),name='frontend-assets')
 return app
app=create_app()
