import unittest
from datetime import date, timedelta
from unittest.mock import patch
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from app.main import create_app, hash_password
from app.models import (User, Sess, Dept, Position, Employee, Doc, Version, Space, Assignment, Ack, Audit)
from app.lifecycle import EmploymentHistory, EmploymentProfile, PersonnelRequest, business_today
from app.knowledge_extra import Metadata


class LifecycleTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app('sqlite:///:memory:', cookie_secure=False)
        self.addCleanup(self.app.state.engine.dispose)
        self.client = TestClient(self.app)
        self.addCleanup(self.client.close)
        self.password = 'long-lifecycle-password'
        with self.app.state.session_factory() as db:
            first, second = Dept(name='原部门'), Dept(name='新部门')
            db.add_all([first, second]); db.flush()
            p1, p2 = Position(name='原岗位', department_id=first.id), Position(name='新岗位', department_id=second.id)
            db.add_all([p1, p2]); db.flush()
            employee = Employee(number='EMP-1', name='测试员工', department_id=first.id, position_id=p1.id, start_date=date(2020, 1, 1))
            db.add(employee); db.flush()
            self.employee_id, self.first, self.second, self.p1, self.p2 = employee.id, first.id, second.id, p1.id, p2.id
            self.ids = {}
            for username, role, employee_id in [('admin', 'admin', None), ('hruser', 'hr', None), ('reader', 'employee', employee.id), ('editor', 'knowledge_editor', None)]:
                user = User(username=username, role=role, employee_id=employee_id, password_hash=hash_password(self.password))
                db.add(user); db.flush(); self.ids[username] = user.id
            db.commit()
        self.login('admin')

    def login(self, username, password=None, client=None):
        client = client or self.client
        client.cookies.clear()
        response = client.post('/api/v1/auth/sessions', json={'username': username, 'password': password or self.password})
        self.assertEqual(response.status_code, 201, response.text)
        if client is self.client:
            self.csrf = response.json()['csrfToken']
        return response

    def post(self, path, body=None):
        return self.client.post('/api/v1' + path, json=body or {}, headers={'X-CSRF-Token': self.csrf})

    def patch(self, path, body):
        return self.client.patch('/api/v1' + path, json=body, headers={'X-CSRF-Token': self.csrf})

    def request(self, kind='probation', effective=None, **extra):
        response = self.post('/personnel/requests', {'type': kind, 'employeeId': self.employee_id, 'effectiveDate': (effective or business_today()).isoformat(), **extra})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()['id']

    def approve(self, request_id):
        self.login('hruser')
        response = self.post('/personnel/requests/' + request_id + '/decision', {'action': 'approve', 'comment': '资料已核对'})
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def seed_knowledge(self):
        with self.app.state.session_factory() as db:
            ids = []
            for suffix, department in [('old', self.first), ('new', self.second)]:
                space = Space(name=suffix, department_ids=[department], read_roles=['employee'], editor_roles=['admin'], reviewer_roles=['admin'])
                db.add(space); db.flush()
                document = Doc(space_id=space.id, title=suffix, markdown='published', required=True, status='draft', version=1, owner=self.ids['admin'])
                db.add(document); db.flush()
                version = Version(document_id=document.id, number=1, title=suffix, markdown='published', required=True, published_by=self.ids['admin'])
                db.add(version); db.flush(); ids.append((document.id, version.id))
            task = Assignment(employee_id=self.employee_id, document_id=ids[0][0], version_id=ids[0][1])
            db.add(task); db.commit()
            return ids

    def test_probation_requires_another_approver_and_preserves_existing_history(self):
        request_id = self.request()
        self.assertEqual(self.post('/personnel/requests/' + request_id + '/decision', {'action': 'approve'}).status_code, 422)
        pending = self.client.get('/api/v1/approvals/tasks?status=submitted').json()['items']
        self.assertEqual(pending[0]['kind'], 'personnel')
        self.assertFalse(pending[0]['canDecide'])
        item = self.approve(request_id)
        self.assertEqual(item['status'], 'applied')
        self.assertEqual(self.post('/personnel/requests/' + request_id + '/decision', {'action': 'approve'}).status_code, 409)
        history = self.client.get('/api/v1/employees/' + self.employee_id + '/employment-history').json()
        self.assertEqual(len(history['items']), 2)
        self.assertEqual(history['items'][0]['type'], 'onboarding')
        self.assertEqual(history['items'][1]['before']['probationStatus'], 'unrecorded')
        self.assertEqual(history['current']['probationStatus'], 'regular')
        self.assertEqual(history['current']['employmentStatus'], 'active')
        self.assertEqual(self.post('/personnel/requests', {'type': 'probation', 'employeeId': self.employee_id, 'effectiveDate': business_today().isoformat()}).status_code, 409)

    def test_future_transfer_explicit_idempotent_apply_revokes_sessions_and_reconciles_tasks(self):
        docs = self.seed_knowledge()
        reader = TestClient(self.app); self.addCleanup(reader.close)
        self.login('reader', client=reader)
        due = business_today() + timedelta(days=5)
        request_id = self.request('transfer', due, departmentId=self.second, positionId=self.p2)
        self.assertEqual(self.approve(request_id)['status'], 'scheduled')
        self.assertEqual(self.post('/personnel/apply-due').json()['items'], [])
        self.assertEqual(reader.get('/api/v1/auth/me').status_code, 200)
        with patch('app.lifecycle.business_today', return_value=due):
            result = self.post('/personnel/apply-due').json()
            again = self.post('/personnel/apply-due').json()
        self.assertEqual((result['applied'], result['failed']), (1, 0))
        self.assertEqual(again['items'], [])
        self.assertEqual(reader.get('/api/v1/auth/me').status_code, 401)
        with self.app.state.session_factory() as db:
            employee = db.get(Employee, self.employee_id)
            self.assertEqual((employee.department_id, employee.position_id), (self.second, self.p2))
            tasks = {(item.document_id, item.version_id): item.status for item in db.scalars(select(Assignment)).all()}
            self.assertEqual(tasks[docs[0]], 'cancelled')
            self.assertEqual(tasks[docs[1]], 'pending')
            self.assertEqual(db.scalar(select(func.count()).select_from(EmploymentHistory)), 1)
        self.login('reader')
        self.assertEqual(self.client.get('/api/v1/knowledge/spaces').json()['items'][0]['name'], 'new')

    def test_due_failure_is_recorded_without_partial_changes_or_fake_history(self):
        due = business_today() + timedelta(days=2)
        request_id = self.request('transfer', due, departmentId=self.second, positionId=self.p2)
        self.approve(request_id)
        with self.app.state.session_factory() as db:
            db.get(Position, self.p2).active = False; db.commit()
        with patch('app.lifecycle.business_today', return_value=due):
            result = self.post('/personnel/apply-due').json()
        self.assertEqual((result['applied'], result['failed']), (0, 1))
        self.assertIn('岗位', result['items'][0]['failure'])
        with self.app.state.session_factory() as db:
            self.assertEqual(db.get(Employee, self.employee_id).department_id, self.first)
            self.assertEqual(db.scalar(select(func.count()).select_from(EmploymentHistory)), 0)
            self.assertIsNone(db.get(PersonnelRequest, request_id).applied_at)
            self.assertIsNotNone(db.scalar(select(Audit).where(Audit.action == 'personnel.apply_failed')))

    def test_apply_failure_rolls_back_employee_sessions_and_learning_together(self):
        docs = self.seed_knowledge()
        reader = TestClient(self.app); self.addCleanup(reader.close)
        self.login('reader', client=reader)
        request_id = self.request('transfer', departmentId=self.second, positionId=self.p2)
        with patch('app.lifecycle.EmploymentHistory', side_effect=RuntimeError('injected history write failure')):
            result = self.approve(request_id)
        self.assertEqual(result['status'], 'failed')
        self.assertEqual(reader.get('/api/v1/auth/me').status_code, 200)
        with self.app.state.session_factory() as db:
            self.assertEqual(db.get(Employee, self.employee_id).department_id, self.first)
            tasks = db.scalars(select(Assignment)).all()
            self.assertEqual([(item.document_id, item.version_id, item.status) for item in tasks], [(docs[0][0], docs[0][1], 'pending')])
            self.assertEqual(db.scalar(select(func.count()).select_from(EmploymentHistory)), 0)
            self.assertIsNone(db.get(PersonnelRequest, request_id).applied_at)
            self.assertIsNotNone(db.scalar(select(Audit).where(Audit.action == 'personnel.apply_failed')))

    def test_transfer_never_assigns_archived_document_even_to_a_manager(self):
        docs = self.seed_knowledge()
        with self.app.state.session_factory() as db:
            db.add(Metadata(document_id=docs[1][0], archived=True, tags=[]))
            user = db.get(User, self.ids['reader']); user.role = 'knowledge_editor'
            for space in db.scalars(select(Space)).all():
                space.editor_roles = ['admin', 'knowledge_editor']
            db.commit()
        request_id = self.request('transfer', departmentId=self.second, positionId=self.p2)
        self.assertEqual(self.approve(request_id)['status'], 'applied')
        with self.app.state.session_factory() as db:
            self.assertFalse(db.scalar(select(Assignment).where(Assignment.document_id == docs[1][0])))

    def test_departure_cannot_deactivate_approvers_own_account(self):
        with self.app.state.session_factory() as db:
            db.get(User, self.ids['reader']).employee_id = None; db.flush()
            db.get(User, self.ids['hruser']).employee_id = self.employee_id; db.commit()
        request_id = self.request('departure')
        result = self.approve(request_id)
        self.assertEqual(result['status'], 'failed')
        self.assertIn('自己', result['failure'])
        self.assertEqual(self.client.get('/api/v1/auth/me').status_code, 200)
        with self.app.state.session_factory() as db:
            self.assertEqual(db.get(Employee, self.employee_id).status, 'active')
            self.assertTrue(db.get(User, self.ids['hruser']).active)

    def test_departure_atomically_disables_account_cancels_pending_and_retains_acknowledgements(self):
        docs = self.seed_knowledge()
        reader = TestClient(self.app); self.addCleanup(reader.close)
        self.login('reader', client=reader)
        with self.app.state.session_factory() as db:
            pending = db.scalar(select(Assignment))
            completed = Assignment(employee_id=self.employee_id, document_id=docs[1][0], version_id=docs[1][1], status='completed')
            db.add(completed); db.flush()
            db.add(Ack(assignment_id=completed.id, employee_id=self.employee_id, document_id=docs[1][0], version_id=docs[1][1])); db.commit()
        request_id = self.request('departure')
        self.assertEqual(self.approve(request_id)['status'], 'applied')
        self.assertEqual(reader.get('/api/v1/auth/me').status_code, 401)
        with self.app.state.session_factory() as db:
            self.assertFalse(db.get(User, self.ids['reader']).active)
            self.assertEqual(db.get(Employee, self.employee_id).status, 'departed')
            self.assertEqual({item.status for item in db.scalars(select(Assignment)).all()}, {'cancelled', 'completed'})
            self.assertEqual(db.scalar(select(func.count()).select_from(Ack)), 1)
            self.assertEqual(db.scalar(select(func.count()).select_from(Sess).where(Sess.user_id == self.ids['reader'])), 0)
        self.login('admin')
        self.assertEqual(self.patch('/admin/users/' + self.ids['reader'], {'active': True}).status_code, 409)
        self.assertEqual(self.client.post('/api/v1/auth/sessions', json={'username': 'reader', 'password': self.password}).status_code, 401)

    def test_last_administrator_and_self_disable_protections(self):
        self.assertEqual(self.patch('/admin/users/' + self.ids['admin'], {'active': False}).status_code, 409)
        self.assertEqual(self.patch('/admin/users/' + self.ids['admin'], {'role': 'employee'}).status_code, 409)
        with self.app.state.session_factory() as db:
            db.get(User, self.ids['reader']).employee_id = None
            db.flush()
            db.get(User, self.ids['admin']).employee_id = self.employee_id
            db.commit()
        request_id = self.request('departure')
        result = self.approve(request_id)
        self.assertEqual(result['status'], 'failed')
        with self.app.state.session_factory() as db:
            self.assertEqual(db.get(Employee, self.employee_id).status, 'active')
            self.assertTrue(db.get(User, self.ids['admin']).active)

    def test_account_role_disable_revoke_and_password_flows(self):
        reader = TestClient(self.app); self.addCleanup(reader.close)
        self.login('reader', client=reader)
        changed = self.patch('/admin/users/' + self.ids['reader'], {'role': 'knowledge_editor'})
        self.assertEqual(changed.status_code, 200, changed.text)
        self.assertEqual(reader.get('/api/v1/auth/me').status_code, 401)
        self.login('reader', client=reader)
        self.assertGreater(self.post('/admin/users/' + self.ids['reader'] + '/revoke-sessions').json()['revoked'], 0)
        self.assertEqual(reader.get('/api/v1/auth/me').status_code, 401)
        self.assertEqual(self.patch('/admin/users/' + self.ids['reader'], {'active': False}).status_code, 200)
        self.assertEqual(self.patch('/admin/users/' + self.ids['reader'], {'active': True}).status_code, 200)
        reset = self.post('/admin/users/' + self.ids['reader'] + '/reset-password', {'password': 'new-admin-set-password'})
        self.assertEqual(reset.status_code, 200, reset.text)
        self.login('reader', 'new-admin-set-password')
        self.assertEqual(self.post('/auth/change-password', {'currentPassword': 'wrong', 'newPassword': 'my-own-new-password'}).status_code, 422)
        changed = self.post('/auth/change-password', {'currentPassword': 'new-admin-set-password', 'newPassword': 'my-own-new-password'})
        self.assertEqual(changed.status_code, 200, changed.text)
        self.assertTrue(changed.json()['requiresLogin'])
        self.assertEqual(self.client.get('/api/v1/auth/me').status_code, 401)
        self.login('reader', 'my-own-new-password')

    def test_permissions_validation_and_approval_aggregation(self):
        response = self.post('/onboarding-requests', {'employeeNumber': 'AGG-1', 'displayName': '聚合申请', 'departmentId': self.first, 'positionId': self.p1, 'startDate': date.today().isoformat()})
        self.assertEqual(response.status_code, 201, response.text)
        request_id = self.request()
        self.assertEqual(self.post('/personnel/requests', {'type': 'departure', 'employeeId': self.employee_id, 'effectiveDate': business_today().isoformat()}).status_code, 409)
        kinds = {item['kind'] for item in self.client.get('/api/v1/approvals/tasks').json()['items']}
        self.assertEqual(kinds, {'onboarding', 'personnel'})
        self.login('hruser')
        for path, body in [('/admin/users/' + self.ids['admin'] + '/revoke-sessions', {}), ('/admin/users/' + self.ids['reader'] + '/reset-password', {'password': 'long-reset-password'})]:
            self.assertEqual(self.post(path, body).status_code, 403)
        self.assertEqual(self.patch('/admin/users/' + self.ids['reader'], {'role': 'admin'}).status_code, 403)
        rejected = self.post('/personnel/requests/' + request_id + '/decision', {'action': 'reject'})
        self.assertEqual(rejected.json()['status'], 'rejected')
        self.login('reader')
        for path in ['/personnel/requests', '/approvals/tasks', '/admin/users']:
            self.assertEqual(self.client.get('/api/v1' + path).status_code, 403)
        self.assertEqual(self.post('/personnel/apply-due').status_code, 403)
        self.assertEqual(self.client.get('/api/v1/employees/' + self.employee_id + '/employment-history').status_code, 200)
        self.assertEqual(self.client.get('/api/v1/employees/missing/employment-history').status_code, 404)


if __name__ == '__main__':
    unittest.main()
