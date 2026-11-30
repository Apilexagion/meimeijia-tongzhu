import unittest
from datetime import date, timedelta
from urllib.parse import quote

from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import create_app, hash_password
from app.models import Assignment, Dept, Doc, Employee, Position, User
from app.knowledge_extra import Attachment, CommentInput, Favorite, Folder, Metadata, ReviewEvent, VersionAttachment


class KnowledgeExtraTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app('sqlite:///:memory:', cookie_secure=False)
        self.addCleanup(self.app.state.engine.dispose)
        self.client = TestClient(self.app)
        self.addCleanup(self.client.close)
        self.password = 'knowledge-test-password'
        with self.app.state.session_factory() as db:
            first, second = Dept(name='设计'), Dept(name='工程')
            db.add_all([first, second]); db.flush()
            p1, p2 = Position(name='设计师', department_id=first.id), Position(name='工程师', department_id=second.id)
            db.add_all([p1, p2]); db.flush()
            self.department = first.id
            for name, role, department, position in [('reader', 'employee', first, p1), ('editor', 'knowledge_editor', first, p1), ('reviewer', 'knowledge_reviewer', first, p1), ('outside', 'employee', second, p2)]:
                employee = Employee(number=name, name=name, department_id=department.id, position_id=position.id, start_date=date.today())
                db.add(employee); db.flush()
                db.add(User(username=name, role=role, password_hash=hash_password(self.password), employee_id=employee.id))
            db.add(User(username='admin', role='admin', password_hash=hash_password(self.password)))
            db.commit()
        self.login('admin')
        self.space = self.post('/knowledge/spaces', {'name': '设计知识', 'departmentIds': [self.department]}).json()['id']
        self.document = self.post('/knowledge/documents', {'spaceId': self.space, 'title': '制度v1', 'markdown': '# 正式内容 alpha', 'requiresAcknowledgement': True}).json()['id']

    def login(self, name):
        self.client.cookies.clear()
        response = self.client.post('/api/v1/auth/sessions', json={'username': name, 'password': self.password})
        self.assertEqual(response.status_code, 201, response.text)
        self.csrf = response.json()['csrfToken']

    def get(self, path, **kwargs):
        return self.client.get('/api/v1' + path, **kwargs)

    def post(self, path, data=None):
        return self.client.post('/api/v1' + path, json=data or {}, headers={'X-CSRF-Token': self.csrf})

    def patch(self, path, data):
        return self.client.patch('/api/v1' + path, json=data, headers={'X-CSRF-Token': self.csrf})

    def delete(self, path):
        return self.client.delete('/api/v1' + path, headers={'X-CSRF-Token': self.csrf})

    def publish(self):
        submit = self.post(f'/knowledge/documents/{self.document}/submit-review')
        self.assertEqual(submit.status_code, 200, submit.text)
        response = self.post(f'/knowledge/documents/{self.document}/publish')
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def upload(self, name='procedure.txt', content=b'published attachment', expected=None):
        params = {'filename': name}
        if expected is not None:
            params['expectedRevision'] = expected
        return self.client.post(f'/api/v1/knowledge/documents/{self.document}/attachments', params=params, content=content, headers={'X-CSRF-Token': self.csrf, 'Content-Type': 'application/octet-stream'})

    def test_folders_metadata_publish_and_scope(self):
        root = self.post(f'/knowledge/spaces/{self.space}/folders', {'name': '制度'}).json()['id']
        child = self.post(f'/knowledge/spaces/{self.space}/folders', {'name': '入职', 'parentId': root}).json()['id']
        self.assertEqual(self.patch('/knowledge/folders/' + root, {'name': '循环', 'parentId': child}).status_code, 422)
        self.assertEqual(self.post(f'/knowledge/spaces/{self.space}/folders', {'name': '制度'}).status_code, 409)
        changed = self.patch(f'/knowledge/documents/{self.document}/metadata', {'folderId': child, 'tags': ['制度', '制度', '岗位'], 'reviewDue': date.today().isoformat()})
        self.assertEqual(changed.status_code, 200, changed.text)
        self.assertEqual(changed.json()['tags'], ['制度', '岗位'])
        self.publish()
        self.assertEqual(self.delete('/knowledge/folders/' + child).status_code, 409)
        self.login('reader')
        self.assertEqual(len(self.get(f'/knowledge/spaces/{self.space}/folders').json()['items']), 2)
        self.assertEqual(self.post(f'/knowledge/spaces/{self.space}/folders', {'name': '越权'}).status_code, 403)
        search = self.get('/knowledge/search', params={'folderId': child, 'tag': '制度', 'reviewDue': 'true'}).json()
        self.assertEqual(search['total'], 1)
        self.assertEqual(search['items'][0]['version'], 1)
        self.login('outside')
        self.assertEqual(self.get('/knowledge/search', params={'q': '正式内容'}).json()['items'], [])
        self.assertEqual(self.get(f'/knowledge/spaces/{self.space}/folders').status_code, 404)

    def test_search_and_metadata_never_expose_draft(self):
        self.patch(f'/knowledge/documents/{self.document}/metadata', {'tags': ['已发布']})
        self.publish()
        self.patch(f'/knowledge/documents/{self.document}', {'title': '机密草稿标题', 'markdown': 'draftSecretNeedle'})
        self.patch(f'/knowledge/documents/{self.document}/metadata', {'tags': ['草稿秘密']})
        self.login('reader')
        published = self.get('/knowledge/search', params={'q': 'alpha', 'tag': '已发布'}).json()['items']
        self.assertEqual(published[0]['title'], '制度v1')
        self.assertEqual(published[0]['tags'], ['已发布'])
        self.assertEqual(self.get('/knowledge/search', params={'q': 'draftSecretNeedle'}).json()['items'], [])
        self.assertEqual(self.get('/knowledge/search', params={'tag': '草稿秘密'}).json()['items'], [])
        self.assertEqual(self.get(f'/knowledge/documents/{self.document}/metadata').json()['tags'], ['已发布'])
        self.assertEqual(self.get('/knowledge/search', params={'q': 'x' * 201}).status_code, 422)

    def test_favorites_are_private_and_rechecked_for_access(self):
        self.publish(); self.login('reader')
        self.assertEqual(self.post(f'/knowledge/documents/{self.document}/favorite').status_code, 200)
        self.assertEqual(self.post(f'/knowledge/documents/{self.document}/favorite').status_code, 200)
        self.assertEqual(self.get('/knowledge/search', params={'favorites': 'true'}).json()['total'], 1)
        self.login('editor')
        self.assertEqual(self.get('/knowledge/search', params={'favorites': 'true'}).json()['total'], 0)
        self.login('outside')
        self.assertEqual(self.post(f'/knowledge/documents/{self.document}/favorite').status_code, 404)
        self.login('reader')
        self.assertEqual(self.delete(f'/knowledge/documents/{self.document}/favorite').status_code, 204)
        self.assertEqual(self.get('/knowledge/search', params={'favorites': 'true'}).json()['items'], [])

    def test_attachment_snapshots_block_draft_and_cross_department_download(self):
        first = self.upload('制度 手册.txt', content=b'v1 attachment')
        self.assertEqual(first.status_code, 201, first.text)
        first_id = first.json()['id']; self.publish()
        second = self.upload('revision.txt', b'never leak draft')
        self.assertEqual(second.status_code, 201, second.text)
        second_id = second.json()['id']
        self.assertEqual(self.delete('/knowledge/attachments/' + first_id).status_code, 204)
        self.login('reader')
        visible = self.get(f'/knowledge/documents/{self.document}/attachments').json()['items']
        self.assertEqual([item['id'] for item in visible], [first_id])
        downloaded = self.get('/knowledge/attachments/' + first_id)
        self.assertEqual(downloaded.content, b'v1 attachment')
        self.assertEqual(downloaded.headers['X-Content-Type-Options'], 'nosniff')
        self.assertEqual(downloaded.headers['Content-Disposition'], "attachment; filename=\"download\"; filename*=UTF-8''" + quote('制度 手册.txt', safe=''))
        self.assertEqual(self.get('/knowledge/attachments/' + second_id).status_code, 404)
        self.login('reviewer')
        self.assertEqual(self.upload().status_code, 403)
        self.assertEqual(self.delete('/knowledge/attachments/' + first_id).status_code, 403)
        self.assertEqual(self.get('/knowledge/attachments/' + second_id).status_code, 200)
        self.login('admin'); self.publish(); self.login('reader')
        self.assertEqual(self.get('/knowledge/attachments/' + first_id).status_code, 404)
        self.assertEqual(self.get('/knowledge/attachments/' + first_id, params={'version': 1}).content, b'v1 attachment')
        self.assertEqual(self.get('/knowledge/attachments/' + second_id).content, b'never leak draft')
        self.login('outside')
        self.assertEqual(self.get('/knowledge/attachments/' + first_id, params={'version': 1}).status_code, 404)

    def test_attachment_format_size_and_csrf_validation(self):
        for filename, body in [('image.png', b'not a png'), ('fake.pdf', b'plain text'), ('program.exe', b'MZevil'), ('../escape.txt', b'text'), ('null.txt', b'text\x00binary'), ('empty.txt', b'')]:
            with self.subTest(filename=filename):
                self.assertEqual(self.upload(filename, body).status_code, 422)
        response = self.client.post(f'/api/v1/knowledge/documents/{self.document}/attachments?filename=test.txt', content=b'x', headers={'X-CSRF-Token': self.csrf, 'Content-Length': str(10 * 1024 * 1024 + 1)})
        self.assertEqual(response.status_code, 413)
        self.assertEqual(self.client.post(f'/api/v1/knowledge/documents/{self.document}/attachments?filename=test.txt', content=b'text').status_code, 403)
        self.login('reader')
        self.assertEqual(self.upload().status_code, 403)

    def test_version_read_compare_rollback_requires_fresh_review(self):
        original = self.upload('v1.txt', b'first').json()['id']; self.publish()
        self.patch(f'/knowledge/documents/{self.document}', {'title': '制度v2', 'markdown': '# 正文 beta'})
        self.upload('v2.txt', b'second'); self.publish()
        self.login('reader')
        first = self.get(f'/knowledge/documents/{self.document}/versions/1').json()
        self.assertEqual(first['markdown'], '# 正式内容 alpha')
        self.assertEqual(first['contentVersion'], 1)
        comparison = self.get(f'/knowledge/documents/{self.document}/compare', params={'fromVersion': 1, 'toVersion': 2})
        self.assertIn('beta', comparison.json()['diff'])
        self.assertEqual(self.post(f'/knowledge/documents/{self.document}/rollback', {'version': 1, 'comment': '越权'}).status_code, 403)
        self.login('admin')
        rolled = self.post(f'/knowledge/documents/{self.document}/rollback', {'version': 1, 'comment': '恢复原制度'})
        self.assertEqual(rolled.status_code, 200, rolled.text)
        self.assertEqual(rolled.json()['status'], 'draft')
        self.assertEqual(self.post(f'/knowledge/documents/{self.document}/publish').status_code, 409)
        self.assertEqual([item['id'] for item in self.get(f'/knowledge/documents/{self.document}/attachments').json()['items']], [original])
        self.publish()
        third = self.get(f'/knowledge/documents/{self.document}/versions/3').json()
        self.assertEqual(third['markdown'], first['markdown'])
        self.assertEqual(len(self.get(f'/knowledge/documents/{self.document}/versions').json()['items']), 3)

    def test_review_return_archive_restore_and_due_date(self):
        self.publish()
        self.patch(f'/knowledge/documents/{self.document}', {'markdown': '# 修改'})
        self.assertEqual(self.post(f'/knowledge/documents/{self.document}/submit-review').status_code, 200)
        self.login('reviewer')
        self.assertEqual(self.post(f'/knowledge/documents/{self.document}/return-review', {'comment': ' '}).status_code, 422)
        returned = self.post(f'/knowledge/documents/{self.document}/return-review', {'comment': '请补充依据'})
        self.assertEqual(returned.status_code, 200, returned.text)
        self.assertEqual(self.get(f'/knowledge/documents/{self.document}/metadata').json()['events'][0]['comment'], '请补充依据')
        review = self.post(f'/knowledge/documents/{self.document}/review-check', {'comment': '有效', 'reviewDue': (date.today() + timedelta(days=30)).isoformat()})
        self.assertEqual(review.status_code, 200, review.text)
        archived = self.post(f'/knowledge/documents/{self.document}/archive', {'comment': '制度失效'})
        self.assertEqual(archived.status_code, 200, archived.text)
        self.login('reader')
        for suffix in ['', '/versions', '/metadata', '/attachments']:
            self.assertEqual(self.get(f'/knowledge/documents/{self.document}' + suffix).status_code, 404)
        self.assertEqual(self.get('/knowledge/search').json()['items'], [])
        self.assertEqual(self.get('/me/learning-assignments').json()['items'], [])
        self.login('admin')
        self.assertEqual(self.patch(f'/knowledge/documents/{self.document}', {'markdown': '# blocked'}).status_code, 409)
        self.assertEqual(self.post(f'/knowledge/documents/{self.document}/archive', {'archived': False, 'comment': '恢复使用'}).status_code, 200)
        self.login('reader')
        self.assertEqual(self.get(f'/knowledge/documents/{self.document}').status_code, 200)

    def test_metadata_and_attachment_revisions_prevent_stale_overwrites(self):
        doc = self.get(f'/knowledge/documents/{self.document}').json()
        revision = doc['revision']
        changed = self.patch(f'/knowledge/documents/{self.document}/metadata', {'tags': ['first'], 'expectedRevision': revision})
        self.assertEqual(changed.status_code, 200, changed.text)
        stale = self.patch(f'/knowledge/documents/{self.document}/metadata', {'tags': ['stale'], 'expectedRevision': revision})
        self.assertEqual(stale.status_code, 409, stale.text)
        self.assertEqual(self.get(f'/knowledge/documents/{self.document}/metadata').json()['tags'], ['first'])
        self.assertEqual(self.upload(expected=revision).status_code, 409)
        self.assertEqual(self.get(f'/knowledge/documents/{self.document}/attachments').json()['items'], [])

    def test_review_return_cannot_overwrite_concurrent_publication_or_record_event(self):
        self.assertEqual(self.post(f'/knowledge/documents/{self.document}/submit-review').status_code, 200)
        endpoint = next(route.endpoint for route in self.app.routes if getattr(route, 'path', '').endswith('/return-review'))
        document_cell = dict(zip(endpoint.__code__.co_freevars, endpoint.__closure__))['document']
        original_document = document_cell.cell_contents

        def publish_after_review_read(db, document_id, actor, mode='read'):
            result = original_document(db, document_id, actor, mode)
            # Deterministically interleave a second reviewer's commit after the
            # first reviewer has loaded the old in_review/revision/version.
            published = self.post(f'/knowledge/documents/{self.document}/publish')
            self.assertEqual(published.status_code, 200, published.text)
            return result

        document_cell.cell_contents = publish_after_review_read
        try:
            with self.app.state.session_factory() as db:
                actor = db.scalar(select(User).where(User.username == 'admin'))
                with self.assertRaises(HTTPException) as error:
                    endpoint(self.document, CommentInput(comment='过时退回'), actor, db)
                self.assertEqual(error.exception.status_code, 409)
        finally:
            document_cell.cell_contents = original_document
        with self.app.state.session_factory() as db:
            document = db.get(Doc, self.document)
            self.assertEqual((document.status, document.version), ('published', 1))
            self.assertEqual(db.scalars(select(ReviewEvent).where(ReviewEvent.document_id == self.document, ReviewEvent.action == 'returned')).all(), [])

    def test_archive_restore_includes_unlinked_employees_but_not_disabled_accounts(self):
        with self.app.state.session_factory() as db:
            position = db.scalar(select(Position).where(Position.department_id == self.department))
            unlinked = Employee(number='unlinked', name='未建账号', department_id=self.department, position_id=position.id, start_date=date.today())
            outside = db.scalar(select(Employee).where(Employee.number == 'outside'))
            unlinked_outside = Employee(number='unlinked-outside', name='其他部门未建账号', department_id=outside.department_id, position_id=outside.position_id, start_date=date.today())
            disabled = db.scalar(select(User).where(User.username == 'reader'))
            disabled.active = False
            disabled_id = disabled.employee_id
            db.add_all([unlinked, unlinked_outside]); db.commit()
            unlinked_id, outside_id = unlinked.id, unlinked_outside.id
        self.publish()
        self.assertEqual(self.post(f'/knowledge/documents/{self.document}/archive', {'comment': '暂停'}).status_code, 200)
        self.assertEqual(self.post(f'/knowledge/documents/{self.document}/archive', {'archived': False, 'comment': '恢复'}).status_code, 200)
        with self.app.state.session_factory() as db:
            restored = db.scalar(select(Assignment).where(Assignment.employee_id == unlinked_id, Assignment.document_id == self.document))
            self.assertEqual(restored.status, 'pending')
            restored_id = restored.id
            self.assertEqual(db.scalar(select(Assignment).where(Assignment.employee_id == disabled_id, Assignment.document_id == self.document)).status, 'cancelled')
            self.assertIsNone(db.scalar(select(Assignment).where(Assignment.employee_id == outside_id, Assignment.document_id == self.document)))
        created = self.post('/admin/users', {'username': 'late-reader', 'password': self.password, 'role': 'employee', 'employeeId': unlinked_id})
        self.assertEqual(created.status_code, 201, created.text)
        self.login('late-reader')
        task = self.get('/me/learning-assignments').json()['items'][0]
        self.assertEqual((task['id'], task['status']), (restored_id, 'pending'))
        self.assertEqual(self.post('/me/learning-assignments/' + restored_id + '/acknowledgements').status_code, 201)

    def test_archive_cancels_learning_for_privileged_employee_and_restore_reconciles(self):
        self.publish()
        self.login('editor')
        task = self.get('/me/learning-assignments').json()['items'][0]
        self.login('admin')
        self.assertEqual(self.post(f'/knowledge/documents/{self.document}/archive', {'comment': '停止学习'}).status_code, 200)
        with self.app.state.session_factory() as db:
            self.assertEqual(db.get(Assignment, task['id']).status, 'cancelled')
        self.login('editor')
        self.assertEqual(self.get('/me/learning-assignments').json()['items'], [])
        self.assertEqual(self.post('/me/learning-assignments/' + task['id'] + '/acknowledgements').status_code, 404)
        self.login('admin')
        self.assertEqual(self.post(f'/knowledge/documents/{self.document}/archive', {'archived': False, 'comment': '恢复学习'}).status_code, 200)
        self.login('editor')
        restored = self.get('/me/learning-assignments').json()['items'][0]
        self.assertEqual(restored['id'], task['id'])
        self.assertEqual(restored['status'], 'pending')
        self.assertEqual(self.post('/me/learning-assignments/' + task['id'] + '/acknowledgements').status_code, 201)
