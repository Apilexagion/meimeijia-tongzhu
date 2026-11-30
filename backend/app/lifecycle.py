"""Personnel and account lifecycle. Default approval: another HR/admin, one step."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from fastapi import Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Date, DateTime, ForeignKey, String, Text, delete, func, select, update
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import Mapped, Session, mapped_column
from app.models import (Base, User, Sess, Dept, Position, Employee, Hire, Space,
                        Doc, Version, Assignment, uid, now)
from app.knowledge_extra import Metadata

API = '/api/v1'
ROLES = {'admin', 'hr', 'manager', 'knowledge_editor', 'knowledge_reviewer', 'employee'}
HR = {'admin', 'hr'}
KINDS = {'probation', 'transfer', 'departure'}
STATUSES = {'submitted', 'scheduled', 'applied', 'rejected', 'failed'}
APPROVAL_POLICY = '预置单节点：由申请人以外的人事或管理员审批；待公司制度确认。'

try:
    COMPANY_ZONE = ZoneInfo('Asia/Shanghai')
except ZoneInfoNotFoundError:
    COMPANY_ZONE = timezone(timedelta(hours=8), name='Asia/Shanghai')


def business_today():
    return datetime.now(COMPANY_ZONE).date()


def camel(value):
    first, *rest = value.split('_')
    return first + ''.join(word.title() for word in rest)


class Input(BaseModel):
    model_config = ConfigDict(alias_generator=camel, populate_by_name=True, extra='forbid')


class PersonnelInput(Input):
    type: str
    employee_id: str
    effective_date: date
    department_id: str | None = None
    position_id: str | None = None
    comment: str = Field(default='', max_length=1000)


class DecisionInput(Input):
    action: str
    comment: str = Field(default='', max_length=1000)


class AccountInput(Input):
    active: bool | None = None
    role: str | None = None


class PasswordInput(Input):
    password: str = Field(min_length=12, max_length=256)


class OwnPasswordInput(Input):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=12, max_length=256)


class EmploymentProfile(Base):
    __tablename__ = 'employment_profiles'
    employee_id: Mapped[str] = mapped_column(ForeignKey('employees.id'), primary_key=True)
    probation_status: Mapped[str] = mapped_column(String(24), default='unrecorded')


class PersonnelRequest(Base):
    __tablename__ = 'personnel_requests'
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    kind: Mapped[str] = mapped_column(String(24))
    employee_id: Mapped[str] = mapped_column(ForeignKey('employees.id'))
    effective_date: Mapped[date] = mapped_column(Date)
    department_id: Mapped[str | None] = mapped_column(ForeignKey('departments.id'), nullable=True)
    position_id: Mapped[str | None] = mapped_column(ForeignKey('positions.id'), nullable=True)
    reason: Mapped[str] = mapped_column(Text, default='')
    status: Mapped[str] = mapped_column(String(24), default='submitted')
    created_by: Mapped[str] = mapped_column(ForeignKey('users.id'))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    decided_by: Mapped[str | None] = mapped_column(String(32), nullable=True)
    decision_comment: Mapped[str] = mapped_column(Text, default='')
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    applied_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    failure: Mapped[str | None] = mapped_column(Text, nullable=True)
    before: Mapped[dict] = mapped_column(JSON, default=dict)


class EmploymentHistory(Base):
    __tablename__ = 'employment_history'
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=uid)
    employee_id: Mapped[str] = mapped_column(ForeignKey('employees.id'))
    request_id: Mapped[str] = mapped_column(ForeignKey('personnel_requests.id'), unique=True)
    kind: Mapped[str] = mapped_column(String(24))
    effective_date: Mapped[date] = mapped_column(Date)
    before: Mapped[dict] = mapped_column(JSON)
    after: Mapped[dict] = mapped_column(JSON)
    actor_id: Mapped[str] = mapped_column(ForeignKey('users.id'))
    at: Mapped[datetime] = mapped_column(DateTime, default=now)


def register(app, ctx):
    dbdep, current, hr = ctx.dbdep, ctx.current, ctx.hr

    def iso(value):
        return value.isoformat() + 'Z' if value else None

    def name(db, user_id):
        user = db.get(User, user_id) if user_id else None
        employee = ctx.employee_of(db, user) if user else None
        return employee.name if employee else user.username if user else None

    def snapshot(db, employee):
        department, position = db.get(Dept, employee.department_id), db.get(Position, employee.position_id)
        profile = db.get(EmploymentProfile, employee.id)
        return {'departmentId': employee.department_id, 'departmentName': department.name if department else None,
                'positionId': employee.position_id, 'positionName': position.name if position else None,
                'employmentStatus': employee.status, 'probationStatus': profile.probation_status if profile else 'unrecorded'}

    def request_view(db, item, actor):
        employee = db.get(Employee, item.employee_id)
        department, position = db.get(Dept, item.department_id) if item.department_id else None, db.get(Position, item.position_id) if item.position_id else None
        return {'id': item.id, 'kind': 'personnel', 'type': item.kind, 'title': {'probation': '转正申请', 'transfer': '部门岗位异动', 'departure': '离职申请'}[item.kind], 'detailPath': 'approvals/personnel/' + item.id, 'employeeId': item.employee_id,
                'employeeNumber': employee.number if employee else None, 'displayName': employee.name if employee else None,
                'effectiveDate': item.effective_date.isoformat(), 'departmentId': item.department_id,
                'departmentName': department.name if department else None, 'positionId': item.position_id,
                'positionName': position.name if position else None, 'comment': item.reason, 'before': item.before,
                'status': item.status, 'createdBy': item.created_by, 'createdByName': name(db, item.created_by),
                'createdAt': iso(item.created_at), 'decidedBy': item.decided_by, 'decidedByName': name(db, item.decided_by),
                'decisionComment': item.decision_comment, 'decidedAt': iso(item.decided_at), 'appliedAt': iso(item.applied_at),
                'failure': item.failure, 'canDecide': actor.role in HR and item.status == 'submitted' and item.created_by != actor.id,
                'approvalPolicy': APPROVAL_POLICY}

    def revoke(db, user):
        return db.execute(delete(Sess).where(Sess.user_id == user.id)).rowcount

    def protect_admin(db, user, new_active, new_role, actor):
        if user.id == actor.id and not new_active:
            raise HTTPException(409, '不能停用自己的账号')
        if user.active and user.role == 'admin' and (not new_active or new_role != 'admin'):
            # Serialize last-admin decisions on databases supporting row locks.
            db.execute(update(User).where(User.role == 'admin', User.active.is_(True)).values(active=User.active))
            count = db.scalar(select(func.count()).select_from(User).where(User.active.is_(True), User.role == 'admin'))
            if count <= 1:
                raise HTTPException(409, '必须保留至少一个启用的管理员账号')

    def recalculate_learning(db, employee, user=None):
        # Keep every confirmation. Only pending/cancelled tasks are reconciled.
        user = user or db.scalar(select(User).where(User.employee_id == employee.id))
        eligible = set()
        active_user = user is None or user.active
        for space in db.scalars(select(Space)).all():
            allowed = ctx.can_read(user, employee, space) if user else ('employee' in set(space.read_roles + space.editor_roles + space.reviewer_roles) and (not space.department_ids or employee.department_id in space.department_ids))
            if employee.status != 'active' or not active_user or not allowed:
                continue
            for document in db.scalars(select(Doc).where(Doc.space_id == space.id, Doc.version > 0)).all():
                metadata = db.get(Metadata, document.id)
                if metadata and metadata.archived:
                    continue
                version = db.scalar(select(Version).where(Version.document_id == document.id, Version.number == document.version))
                if version and version.required:
                    eligible.add((document.id, version.id))
        tasks = db.scalars(select(Assignment).where(Assignment.employee_id == employee.id)).all()
        for task in tasks:
            if task.status == 'pending' and (task.document_id, task.version_id) not in eligible:
                task.status = 'cancelled'
        existing = {(task.document_id, task.version_id): task for task in tasks}
        for key in eligible:
            if key not in existing:
                db.add(Assignment(employee_id=employee.id, document_id=key[0], version_id=key[1]))
            elif existing[key].status == 'cancelled':
                existing[key].status = 'pending'

    def apply_request(db, item, actor):
        employee = db.get(Employee, item.employee_id)
        if not employee or employee.status != 'active':
            raise HTTPException(409, '员工已不在职，不能生效此申请')
        before = snapshot(db, employee)
        for key in ('departmentId', 'positionId', 'employmentStatus', 'probationStatus'):
            if item.before.get(key) != before.get(key):
                raise HTTPException(409, '任职信息已变更；请重新提交申请，避免覆盖后续人事变更')
        account = db.scalar(select(User).where(User.employee_id == employee.id))
        if item.kind == 'probation':
            profile = db.get(EmploymentProfile, employee.id)
            if profile and profile.probation_status == 'regular':
                raise HTTPException(409, '员工已完成转正')
            if not profile:
                profile = EmploymentProfile(employee_id=employee.id)
                db.add(profile)
            profile.probation_status = 'regular'
        elif item.kind == 'transfer':
            department, position = db.get(Dept, item.department_id), db.get(Position, item.position_id)
            if not department or not department.active or not position or not position.active or position.department_id != department.id:
                raise HTTPException(409, '目标部门或岗位不存在、停用或不匹配')
            employee.department_id, employee.position_id = department.id, position.id
            if account:
                revoke(db, account)
        else:
            if account:
                protect_admin(db, account, False, account.role, actor)
                account.active = False
                revoke(db, account)
            employee.status = 'departed'
        db.flush()
        if item.kind in {'transfer', 'departure'}:
            recalculate_learning(db, employee, account)
        item.status, item.applied_at, item.failure = 'applied', ctx.now(), None
        db.add(EmploymentHistory(employee_id=employee.id, request_id=item.id, kind=item.kind,
                                 effective_date=item.effective_date, before=before, after=snapshot(db, employee), actor_id=actor.id))
        ctx.audit(db, actor, 'personnel.applied', 'personnel', item.id, {'type': item.kind, 'employeeId': employee.id, 'effectiveDate': item.effective_date.isoformat()})

    def safely_apply(db, item, actor):
        try:
            with db.begin_nested():
                apply_request(db, item, actor)
                db.flush()
        except HTTPException as error:
            item.status, item.failure = 'failed', str(error.detail)
            ctx.audit(db, actor, 'personnel.apply_failed', 'personnel', item.id, {'reason': item.failure})
        except Exception:
            item.status, item.failure = 'failed', '数据库执行失败，未生效；请由管理员检查后重新提交。'
            ctx.audit(db, actor, 'personnel.apply_failed', 'personnel', item.id, {'reason': item.failure})

    @app.post(f'{API}/personnel/requests', status_code=201)
    def create_request(data: PersonnelInput, actor: User = Depends(hr), db: Session = Depends(dbdep)):
        if data.type not in KINDS:
            raise HTTPException(422, '申请类型须为 probation、transfer 或 departure')
        employee = db.get(Employee, data.employee_id)
        if not employee or employee.status != 'active':
            raise HTTPException(409, '员工不存在或已离职')
        if data.effective_date < employee.start_date:
            raise HTTPException(422, '生效日期不能早于入职日期')
        if db.scalar(select(PersonnelRequest).where(PersonnelRequest.employee_id == employee.id, PersonnelRequest.status.in_(['submitted', 'scheduled']))):
            raise HTTPException(409, '该员工已有待审批或待生效的人事申请')
        if data.type == 'transfer':
            department, position = db.get(Dept, data.department_id) if data.department_id else None, db.get(Position, data.position_id) if data.position_id else None
            if not department or not department.active or not position or not position.active or position.department_id != department.id:
                raise HTTPException(422, '目标部门和岗位无效或不匹配')
            if (employee.department_id, employee.position_id) == (department.id, position.id):
                raise HTTPException(422, '目标部门和岗位与当前任职相同')
        elif data.department_id or data.position_id:
            raise HTTPException(422, '仅异动申请可填写目标部门和岗位')
        before = snapshot(db, employee)
        if data.type == 'probation' and before['probationStatus'] == 'regular':
            raise HTTPException(409, '员工已完成转正')
        item = PersonnelRequest(kind=data.type, employee_id=employee.id, effective_date=data.effective_date,
                                department_id=data.department_id, position_id=data.position_id, reason=data.comment,
                                created_by=actor.id, before=before)
        db.add(item); db.flush()
        ctx.audit(db, actor, 'personnel.submitted', 'personnel', item.id, {'type': item.kind, 'employeeId': employee.id})
        db.commit()
        return request_view(db, item, actor)

    @app.get(f'{API}/personnel/requests')
    def requests(status: str | None = None, actor: User = Depends(hr), db: Session = Depends(dbdep)):
        if status is not None and status not in STATUSES:
            raise HTTPException(422, '申请状态无效')
        query = select(PersonnelRequest).order_by(PersonnelRequest.created_at.desc(), PersonnelRequest.id)
        if status:
            query = query.where(PersonnelRequest.status == status)
        return {'items': [request_view(db, item, actor) for item in db.scalars(query).all()], 'approvalPolicy': APPROVAL_POLICY}

    @app.get(f'{API}/personnel/requests/{{request_id}}')
    def request_detail(request_id: str, actor: User = Depends(hr), db: Session = Depends(dbdep)):
        item = db.get(PersonnelRequest, request_id)
        if not item:
            raise HTTPException(404, '人事申请不存在')
        return request_view(db, item, actor)

    @app.post(f'{API}/personnel/requests/{{request_id}}/decision')
    def decide(request_id: str, data: DecisionInput, actor: User = Depends(hr), db: Session = Depends(dbdep)):
        item = db.get(PersonnelRequest, request_id)
        if not item:
            raise HTTPException(404, '人事申请不存在')
        if item.created_by == actor.id:
            raise HTTPException(422, '申请人不能审批自己的申请')
        if data.action not in {'approve', 'reject'}:
            raise HTTPException(422, '请选择 approve 或 reject')
        claimed = db.execute(update(PersonnelRequest).where(PersonnelRequest.id == item.id, PersonnelRequest.status == 'submitted').values(status='scheduled'))
        if claimed.rowcount != 1:
            db.rollback(); raise HTTPException(409, '当前申请状态不可审批')
        item.decided_by, item.decided_at, item.decision_comment = actor.id, ctx.now(), data.comment
        item.status = 'rejected' if data.action == 'reject' else 'scheduled'
        ctx.audit(db, actor, 'personnel.' + data.action, 'personnel', item.id, {'effectiveDate': item.effective_date.isoformat()})
        if data.action == 'approve' and item.effective_date <= business_today():
            safely_apply(db, item, actor)
        db.commit()
        return request_view(db, item, actor)

    @app.post(f'{API}/personnel/apply-due')
    def apply_due(actor: User = Depends(hr), db: Session = Depends(dbdep)):
        today = business_today()
        ids = db.scalars(select(PersonnelRequest.id).where(PersonnelRequest.status == 'scheduled', PersonnelRequest.effective_date <= today).order_by(PersonnelRequest.effective_date, PersonnelRequest.created_at)).all()
        results = []
        for request_id in ids:
            claimed = db.execute(update(PersonnelRequest).where(PersonnelRequest.id == request_id, PersonnelRequest.status == 'scheduled').values(status='applying'))
            if claimed.rowcount != 1:
                db.rollback(); continue
            item = db.get(PersonnelRequest, request_id, populate_existing=True)
            safely_apply(db, item, actor)
            db.commit(); results.append(request_view(db, item, actor))
        return {'businessDate': today.isoformat(), 'timezone': 'Asia/Shanghai', 'items': results,
                'applied': sum(item['status'] == 'applied' for item in results), 'failed': sum(item['status'] == 'failed' for item in results)}

    @app.get(f'{API}/employees/{{employee_id}}/employment-history')
    def employment_history(employee_id: str, actor: User = Depends(current), db: Session = Depends(dbdep)):
        employee = db.get(Employee, employee_id)
        if not employee or (actor.role not in HR and actor.employee_id != employee.id):
            raise HTTPException(404, '员工不存在')
        rows = db.scalars(select(EmploymentHistory).where(EmploymentHistory.employee_id == employee.id).order_by(EmploymentHistory.at, EmploymentHistory.id)).all()
        hire = db.scalar(select(Hire).where(Hire.employee_id == employee.id, Hire.status == 'approved'))
        baseline = dict(rows[0].before) if rows else snapshot(db, employee)
        if hire:
            department, position = db.get(Dept, hire.department_id), db.get(Position, hire.position_id)
            baseline.update({'departmentId': hire.department_id, 'departmentName': department.name if department else None, 'positionId': hire.position_id, 'positionName': position.name if position else None, 'employmentStatus': 'active', 'probationStatus': 'unrecorded'})
        items = [{'id': 'baseline-' + employee.id, 'type': 'onboarding', 'effectiveDate': employee.start_date.isoformat(), 'before': None, 'after': baseline, 'appliedAt': iso(hire.decided_at) if hire else None, 'source': 'existing_record'}]
        items += [{'id': item.id, 'requestId': item.request_id, 'type': item.kind, 'effectiveDate': item.effective_date.isoformat(), 'before': item.before, 'after': item.after, 'actorName': name(db, item.actor_id), 'appliedAt': iso(item.at)} for item in rows]
        return {'employeeId': employee.id, 'current': snapshot(db, employee), 'items': items}

    @app.get(f'{API}/approvals/tasks')
    def approval_tasks(status: str | None = None, actor: User = Depends(hr), db: Session = Depends(dbdep)):
        if status is not None and status not in STATUSES | {'approved'}:
            raise HTTPException(422, '审批状态无效')
        items = [{**ctx.hire_view(db, item, actor), 'kind': 'onboarding', 'type': 'onboarding', 'title': '入职申请', 'detailPath': 'approvals/onboarding/' + item.id, 'approvalPolicy': APPROVAL_POLICY} for item in db.scalars(select(Hire)).all()]
        items += [request_view(db, item, actor) for item in db.scalars(select(PersonnelRequest)).all()]
        if status:
            items = [item for item in items if item['status'] == status]
        items.sort(key=lambda item: (item['createdAt'] or '', item['id']), reverse=True)
        return {'items': items, 'approvalPolicy': APPROVAL_POLICY}

    @app.get(f'{API}/approvals/tasks/{{kind}}/{{request_id}}')
    def approval_task(kind: str, request_id: str, actor: User = Depends(hr), db: Session = Depends(dbdep)):
        if kind == 'personnel':
            return request_detail(request_id, actor, db)
        if kind == 'onboarding':
            item = db.get(Hire, request_id)
            if item:
                return {**ctx.hire_view(db, item, actor), 'kind': kind, 'type': kind, 'title': '入职申请', 'detailPath': 'approvals/onboarding/' + item.id, 'approvalPolicy': APPROVAL_POLICY}
        raise HTTPException(404, '审批任务不存在')

    def can_manage(actor, target):
        return actor.role == 'admin' or (actor.role == 'hr' and target.role in {'manager', 'knowledge_editor', 'employee'})

    def target_user(db, user_id, actor):
        target = db.get(User, user_id)
        if not target:
            raise HTTPException(404, '账号不存在')
        if not can_manage(actor, target):
            raise HTTPException(403, '无权管理该账号')
        return target

    def user_view(db, target, actor):
        employee = ctx.employee_of(db, target)
        return {'id': target.id, 'username': target.username, 'role': target.role, 'active': target.active,
                'employeeId': target.employee_id, 'displayName': employee.name if employee else None,
                'employeeNumber': employee.number if employee else None, 'employmentStatus': employee.status if employee else None,
                'sessionCount': db.scalar(select(func.count()).select_from(Sess).where(Sess.user_id == target.id, Sess.expires > ctx.now())),
                'canManage': can_manage(actor, target), 'canResetPassword': actor.role == 'admin', 'isCurrent': target.id == actor.id}

    @app.get(f'{API}/admin/users')
    def users(actor: User = Depends(hr), db: Session = Depends(dbdep)):
        return {'items': [user_view(db, target, actor) for target in db.scalars(select(User).order_by(User.username)).all()]}

    @app.patch(f'{API}/admin/users/{{user_id}}')
    def edit_user(user_id: str, data: AccountInput, actor: User = Depends(hr), db: Session = Depends(dbdep)):
        target = target_user(db, user_id, actor)
        values = data.model_dump(exclude_unset=True)
        if not values or any(value is None for value in values.values()):
            raise HTTPException(422, '请提供有效的启用状态或角色')
        new_active, new_role = values.get('active', target.active), values.get('role', target.role)
        if new_role not in ROLES:
            raise HTTPException(422, '角色无效')
        if actor.role != 'admin' and new_role not in {'manager', 'knowledge_editor', 'employee'}:
            raise HTTPException(403, '只有管理员可以分配此角色')
        employee = ctx.employee_of(db, target)
        if new_active and employee and employee.status != 'active':
            raise HTTPException(409, '离职员工账号不能重新启用')
        protect_admin(db, target, new_active, new_role, actor)
        changed = target.active != new_active or target.role != new_role
        previous = {'active': target.active, 'role': target.role}
        target.active, target.role = new_active, new_role
        if changed:
            revoke(db, target)
            if employee:
                recalculate_learning(db, employee, target)
            ctx.audit(db, actor, 'user.updated', 'user', target.id, {'before': previous, 'after': {'active': new_active, 'role': new_role}})
        db.commit()
        return user_view(db, target, actor)

    @app.post(f'{API}/admin/users/{{user_id}}/revoke-sessions')
    def revoke_sessions(user_id: str, actor: User = Depends(hr), db: Session = Depends(dbdep)):
        target = target_user(db, user_id, actor)
        count = revoke(db, target)
        ctx.audit(db, actor, 'user.sessions_revoked', 'user', target.id, {'count': count})
        db.commit(); return {'id': target.id, 'revoked': count}

    @app.post(f'{API}/admin/users/{{user_id}}/reset-password')
    def reset_password(user_id: str, data: PasswordInput, actor: User = Depends(hr), db: Session = Depends(dbdep)):
        if actor.role != 'admin':
            raise HTTPException(403, '仅管理员可重置密码')
        target = target_user(db, user_id, actor)
        target.password_hash = ctx.hash_password(data.password)
        count = revoke(db, target)
        ctx.audit(db, actor, 'user.password_reset', 'user', target.id, {'revoked': count})
        db.commit(); return {'id': target.id, 'revoked': count}

    @app.post(f'{API}/auth/change-password')
    def change_password(data: OwnPasswordInput, actor: User = Depends(current), db: Session = Depends(dbdep)):
        if not ctx.verify_password(data.current_password, actor.password_hash):
            raise HTTPException(422, '当前密码不正确')
        if data.current_password == data.new_password:
            raise HTTPException(422, '新密码须与当前密码不同')
        actor.password_hash = ctx.hash_password(data.new_password)
        count = revoke(db, actor)
        ctx.audit(db, actor, 'user.password_changed', 'user', actor.id, {'revoked': count})
        db.commit(); return {'changed': True, 'revoked': count, 'requiresLogin': True}
