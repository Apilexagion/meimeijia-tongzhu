"""Cross-module regression: protected data survives failed and repeated actions."""
import unittest
from datetime import date
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.main import create_app, hash_password
from app.models import Assignment, Audit, Dept, Doc, Employee, Hire, Position, User, Version


class ConsistencyTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app('sqlite:///:memory:', cookie_secure=False)
        self.addCleanup(self.app.state.engine.dispose)
        self.client = TestClient(self.app)
        self.addCleanup(self.client.close)
        with self.app.state.session_factory() as db:
            for name, role in [('admin', 'admin'), ('hruser', 'hr')]:
                db.add(User(username=name, role=role, password_hash=hash_password('consistency-password')))
            db.commit()
        self.login('admin')
        self.department = self.post('/departments', {'name': '设计'}).json()['id']
        self.position = self.post('/positions', {'name': '设计师', 'departmentId': self.department}).json()['id']
        self.space = self.post('/knowledge/spaces', {'name': '必读制度'}).json()['id']
        self.document = self.post('/knowledge/documents', {'spaceId': self.space, 'title': '制度', 'markdown': '# 原正文', 'requiresAcknowledgement': True}).json()['id']

    def login(self, name):
        self.client.cookies.clear()
        response = self.client.post('/api/v1/auth/sessions', json={'username': name, 'password': 'consistency-password'})
        self.assertEqual(response.status_code, 201, response.text)
        self.csrf = response.json()['csrfToken']

    def post(self, path, body=None):
        return self.client.post('/api/v1' + path, json=body or {}, headers={'X-CSRF-Token': self.csrf})

    def test_failed_publication_rolls_back_claim_and_can_be_retried(self):
        path = '/knowledge/documents/' + self.document
        self.assertEqual(self.post(path + '/submit-review').status_code, 200)
        self.assertEqual(self.post(path + '/submit-review').status_code, 409)
        with patch('app.main.knowledge_extra.publish_snapshot', side_effect=RuntimeError('injected snapshot failure')):
            with self.assertRaisesRegex(RuntimeError, 'injected snapshot failure'):
                self.post(path + '/publish')
        with self.app.state.session_factory() as db:
            document = db.get(Doc, self.document)
            self.assertEqual((document.status, document.version), ('in_review', 0))
            self.assertEqual(db.scalar(select(func.count()).select_from(Version)), 0)
            self.assertEqual(db.scalar(select(func.count()).select_from(Audit).where(Audit.action == 'document.published')), 0)
        self.assertEqual(self.post(path + '/publish').status_code, 200)
        self.assertEqual(self.post(path + '/publish').status_code, 409)

    def test_new_hire_skips_archive_and_failed_approval_keeps_request_pending(self):
        path = '/knowledge/documents/' + self.document
        self.assertEqual(self.post(path + '/submit-review').status_code, 200)
        self.assertEqual(self.post(path + '/publish').status_code, 200)
        self.assertEqual(self.post(path + '/archive', {'comment': '已失效'}).status_code, 200)
        self.login('hruser')
        created = self.post('/onboarding-requests', {'employeeNumber': 'CONS-001', 'displayName': '虚构员工', 'departmentId': self.department, 'positionId': self.position, 'startDate': date.today().isoformat()})
        self.assertEqual(created.status_code, 201, created.text)
        request_id = created.json()['id']
        self.login('admin')
        with self.app.state.session_factory() as db:
            db.get(Dept, self.department).active = False
            db.commit()
        self.assertEqual(self.post('/onboarding-requests/' + request_id + '/decision', {'action': 'approve'}).status_code, 409)
        with self.app.state.session_factory() as db:
            self.assertEqual(db.get(Hire, request_id).status, 'submitted')
            self.assertEqual(db.scalar(select(func.count()).select_from(Employee)), 0)
            db.get(Dept, self.department).active = True
            db.commit()
        approved = self.post('/onboarding-requests/' + request_id + '/decision', {'action': 'approve'})
        self.assertEqual(approved.status_code, 200, approved.text)
        self.assertEqual(self.post('/onboarding-requests/' + request_id + '/decision', {'action': 'approve'}).status_code, 409)
        with self.app.state.session_factory() as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(Employee)), 1)
            self.assertEqual(db.scalar(select(func.count()).select_from(Assignment)), 0)

    def test_null_blank_and_stale_document_writes_leave_content_unchanged(self):
        path = '/api/v1/knowledge/documents/' + self.document
        for values in [{'title': None}, {'markdown': '   '}, {'requiresAcknowledgement': None}]:
            response = self.client.patch(path, json=values, headers={'X-CSRF-Token': self.csrf})
            self.assertEqual(response.status_code, 422, response.text)
        saved = self.client.patch(path, json={'title': '新标题', 'expectedRevision': 1}, headers={'X-CSRF-Token': self.csrf})
        self.assertEqual(saved.status_code, 200, saved.text)
        stale = self.client.patch(path, json={'markdown': '过时覆盖', 'expectedRevision': 1}, headers={'X-CSRF-Token': self.csrf})
        self.assertEqual(stale.status_code, 409, stale.text)
        with self.app.state.session_factory() as db:
            document = db.get(Doc, self.document)
            self.assertEqual((document.title, document.markdown, document.revision), ('新标题', '# 原正文', 2))
