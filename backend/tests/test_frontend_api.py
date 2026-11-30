import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import Dept,Employee,Position,User,create_app,hash_password


class FrontendApiTest(unittest.TestCase):
 def setUp(self):
  self.app=create_app('sqlite:///:memory:',cookie_secure=False)
  self.addCleanup(self.app.state.engine.dispose)
  self.client=TestClient(self.app)
  self.addCleanup(self.client.close)
  self.password='long-frontend-password'
  self.employee_ids={}
  with self.app.state.session_factory() as db:
   design=Dept(name='设计部');other=Dept(name='工程部')
   db.add_all([design,other]);db.flush()
   design_position=Position(name='设计师',department_id=design.id)
   other_position=Position(name='项目经理',department_id=other.id)
   db.add_all([design_position,other_position]);db.flush()
   self.department_id=design.id;self.position_id=design_position.id
   for username,role,department,position in [
    ('reader','employee',design,design_position),
    ('editor','knowledge_editor',design,design_position),
    ('reviewer','knowledge_reviewer',design,design_position),
    ('outsider','knowledge_editor',other,other_position),
   ]:
    employee=Employee(number=username,name=username+'姓名',department_id=department.id,position_id=position.id,start_date=date.today())
    db.add(employee);db.flush();self.employee_ids[username]=employee.id
    db.add(User(username=username,password_hash=hash_password(self.password),role=role,employee_id=employee.id))
   for username,role in [('admin','admin'),('hruser','hr')]:
    db.add(User(username=username,password_hash=hash_password(self.password),role=role))
   db.commit()
  self.login('admin')

 def login(self,username):
  self.client.cookies.clear()
  response=self.client.post('/api/v1/auth/sessions',json={'username':username,'password':self.password})
  self.assertEqual(response.status_code,201,response.text)
  self.csrf=response.json()['csrfToken']
  return response

 def post(self,path,body=None):
  return self.client.post('/api/v1'+path,json=body or {},headers={'X-CSRF-Token':self.csrf})

 def space(self):
  response=self.post('/knowledge/spaces',{'name':'设计知识','departmentIds':[self.department_id]})
  self.assertEqual(response.status_code,201,response.text)
  return response.json()['id']

 def document(self,space):
  response=self.post('/knowledge/documents',{'spaceId':space,'title':'已发布标题','markdown':'# 已发布正文','requiresAcknowledgement':True})
  self.assertEqual(response.status_code,201,response.text)
  return response.json()['id']

 def test_login_and_refresh_return_only_session_bound_csrf(self):
  response=self.login('reader')
  self.assertEqual(response.headers['Cache-Control'],'no-store')
  self.assertEqual(self.csrf,self.client.cookies.get('tz_csrf'))
  session_cookie=next(value for value in response.headers.get_list('set-cookie') if value.startswith('tz_session='))
  self.assertIn('HttpOnly',session_cookie)
  self.assertIn('Path=/api/v1',session_cookie)
  refreshed=self.client.get('/api/v1/auth/me')
  self.assertEqual(refreshed.status_code,200,refreshed.text)
  self.assertEqual(refreshed.json()['csrfToken'],self.csrf)
  self.assertEqual(refreshed.headers['Cache-Control'],'no-store')
  for cookie in self.client.cookies.jar:
   if cookie.name=='tz_csrf':cookie.value='tampered-value'
  rejected=self.client.get('/api/v1/auth/me')
  self.assertEqual(rejected.status_code,403,rejected.text)
  self.assertNotIn('csrfToken',rejected.json())
  self.client.cookies.clear()
  self.assertEqual(self.client.get('/api/v1/auth/me').status_code,401)

 def test_onboarding_list_detail_filter_and_decision_capabilities(self):
  self.login('hruser')
  created=self.post('/onboarding-requests',{'employeeNumber':'NEW-001','displayName':'新员工','departmentId':self.department_id,'positionId':self.position_id,'startDate':date.today().isoformat()})
  self.assertEqual(created.status_code,201,created.text)
  request_id=created.json()['id']
  own=self.client.get('/api/v1/onboarding-requests',params={'status':'submitted'}).json()['items']
  self.assertEqual(len(own),1)
  self.assertFalse(own[0]['canDecide'])
  self.assertEqual(own[0]['createdByName'],'hruser')
  self.assertEqual(own[0]['departmentName'],'设计部')
  self.assertEqual(own[0]['positionName'],'设计师')
  self.assertTrue(own[0]['createdAt'].endswith('Z'))
  self.assertIsNone(own[0]['decidedAt'])
  self.assertIsNone(own[0]['employeeId'])
  self.assertEqual(self.client.get('/api/v1/onboarding-requests/'+request_id).json(),own[0])
  self.login('admin')
  pending=self.client.get('/api/v1/onboarding-requests/'+request_id).json()
  self.assertTrue(pending['canDecide'])
  approved=self.post('/onboarding-requests/'+request_id+'/decision',{'action':'approve','comment':'资料已核对'})
  self.assertEqual(approved.status_code,200,approved.text)
  self.assertEqual(self.client.get('/api/v1/onboarding-requests',params={'status':'submitted'}).json()['items'],[])
  item=self.client.get('/api/v1/onboarding-requests',params={'status':'approved'}).json()['items'][0]
  self.assertFalse(item['canDecide'])
  self.assertEqual(item['decidedByName'],'admin')
  self.assertTrue(item['decidedAt'].endswith('Z'))
  self.assertEqual(item['comment'],'资料已核对')
  self.assertEqual(item['employeeId'],approved.json()['employeeId'])
  self.assertEqual(self.client.get('/api/v1/onboarding-requests',params={'status':'unknown'}).status_code,422)
  self.assertEqual(self.client.get('/api/v1/onboarding-requests/missing').status_code,404)
  self.login('reader')
  self.assertEqual(self.client.get('/api/v1/onboarding-requests').status_code,403)
  self.assertEqual(self.client.get('/api/v1/onboarding-requests/'+request_id).status_code,403)
  self.client.cookies.clear()
  self.assertEqual(self.client.get('/api/v1/onboarding-requests').status_code,401)

 def test_employee_account_linkage_and_detail_access(self):
  created=self.post('/onboarding-requests',{'employeeNumber':'NEW-002','displayName':'待开通员工','departmentId':self.department_id,'positionId':self.position_id,'startDate':date.today().isoformat()})
  self.assertEqual(created.status_code,201,created.text)
  self.login('hruser')
  approved=self.post('/onboarding-requests/'+created.json()['id']+'/decision',{'action':'approve'})
  self.assertEqual(approved.status_code,200,approved.text)
  employee_id=approved.json()['employeeId']
  item=next(value for value in self.client.get('/api/v1/employees').json()['items'] if value['id']==employee_id)
  self.assertFalse(item['accountLinked'])
  self.assertIsNone(item['username'])
  self.assertEqual(item['departmentName'],'设计部')
  self.assertEqual(self.client.get('/api/v1/employees/'+employee_id).json(),item)
  linked=self.post('/admin/users',{'username':'newemployee','password':self.password,'role':'employee','employeeId':employee_id})
  self.assertEqual(linked.status_code,201,linked.text)
  item=self.client.get('/api/v1/employees/'+employee_id).json()
  self.assertTrue(item['accountLinked'])
  self.assertEqual(item['username'],'newemployee')
  self.assertNotIn('passwordHash',item)
  self.login('newemployee')
  self.assertEqual(self.client.get('/api/v1/employees/'+employee_id).status_code,200)
  self.assertEqual(self.client.get('/api/v1/employees/'+self.employee_ids['reader']).status_code,404)
  self.assertEqual(self.client.get('/api/v1/employees').status_code,403)

 def test_space_capabilities_require_role_and_department_scope(self):
  space=self.space()
  for username,can_edit,can_publish in [('editor',True,False),('reviewer',False,True),('reader',False,False),('admin',True,True)]:
   with self.subTest(username=username):
    self.login(username)
    item=self.client.get('/api/v1/knowledge/spaces').json()['items'][0]
    self.assertEqual(item['id'],space)
    self.assertEqual((item['canEdit'],item['canPublish']),(can_edit,can_publish))
    self.assertEqual(item['departmentIds'],[self.department_id])
    self.assertIn('employee',item['readRoles'])
    self.assertIn('knowledge_editor',item['editorRoles'])
    self.assertIn('knowledge_reviewer',item['reviewerRoles'])
  self.login('outsider')
  self.assertEqual(self.client.get('/api/v1/knowledge/spaces').json()['items'],[])
  self.assertEqual(self.client.get('/api/v1/knowledge/documents',params={'spaceId':space}).status_code,404)

 def test_drafts_and_document_actions_are_visible_only_to_authorized_managers(self):
  space=self.space();document=self.document(space)
  self.login('reader')
  self.assertEqual(self.client.get('/api/v1/knowledge/documents',params={'spaceId':space}).json()['items'],[])
  self.assertEqual(self.client.get('/api/v1/knowledge/documents/'+document).status_code,404)
  self.login('editor')
  self.assertEqual(self.client.get('/api/v1/knowledge/documents/'+document,params={'published':'true'}).status_code,404)
  item=self.client.get('/api/v1/knowledge/documents',params={'space_id':space}).json()['items'][0]
  self.assertEqual((item['status'],item['version']),('draft',0))
  self.assertEqual((item['canEdit'],item['canSubmit'],item['canPublish']),(True,True,False))
  self.assertEqual(self.post('/knowledge/documents/'+document+'/submit-review').status_code,200)
  self.login('reviewer')
  item=self.client.get('/api/v1/knowledge/documents/'+document).json()
  self.assertEqual(item['spaceId'],space)
  self.assertTrue(item['requiresAcknowledgement'])
  self.assertEqual((item['canEdit'],item['canSubmit'],item['canPublish']),(False,False,True))
  self.assertEqual(self.post('/knowledge/documents/'+document+'/publish').status_code,200)
  self.assertFalse(self.client.get('/api/v1/knowledge/documents/'+document).json()['canPublish'])
  self.login('outsider')
  self.assertEqual(self.client.get('/api/v1/knowledge/documents/'+document).status_code,404)
  self.assertEqual(self.post('/knowledge/documents/'+document+'/publish').status_code,404)

 def test_readers_keep_published_title_body_and_required_flag_during_revision(self):
  space=self.space();document=self.document(space)
  self.assertEqual(self.post('/knowledge/documents/'+document+'/submit-review').status_code,200)
  published=self.post('/knowledge/documents/'+document+'/publish')
  self.assertEqual(published.status_code,200,published.text)
  patched=self.client.patch('/api/v1/knowledge/documents/'+document,json={'title':'保密草稿标题','markdown':'# 保密草稿正文','requiresAcknowledgement':False},headers={'X-CSRF-Token':self.csrf})
  self.assertEqual(patched.status_code,200,patched.text)
  self.login('reader')
  response=self.client.get('/api/v1/knowledge/documents',params={'spaceId':space})
  self.assertEqual(response.status_code,200,response.text)
  item=response.json()['items'][0]
  self.assertEqual((item['title'],item['status'],item['version']),('已发布标题','published',1))
  self.assertTrue(item['requiresAcknowledgement'])
  self.assertFalse(any(item[key] for key in ('canEdit','canSubmit','canPublish')))
  detail=self.client.get('/api/v1/knowledge/documents/'+document).json()
  self.assertEqual(detail['title'],'已发布标题')
  self.assertEqual(detail['markdown'],'# 已发布正文')
  self.assertEqual(detail['versionId'],published.json()['versionId'])
  self.assertTrue(detail['requiresAcknowledgement'])
  self.login('editor')
  draft=self.client.get('/api/v1/knowledge/documents/'+document).json()
  self.assertEqual((draft['title'],draft['markdown'],draft['status']),('保密草稿标题','# 保密草稿正文','draft'))
  self.assertFalse(draft['requiresAcknowledgement'])
  self.assertTrue(draft['canSubmit'])
  self.assertEqual(self.client.get('/api/v1/knowledge/documents').status_code,422)
  self.assertEqual(self.client.get('/api/v1/knowledge/documents',params={'spaceId':space,'space_id':'other'}).status_code,422)

 def test_learning_and_new_hires_use_published_version_while_a_revision_is_pending(self):
  space=self.space();document=self.document(space)
  self.assertEqual(self.post('/knowledge/documents/'+document+'/submit-review').status_code,200)
  published=self.post('/knowledge/documents/'+document+'/publish')
  self.assertEqual(published.status_code,200,published.text)
  version_id=published.json()['versionId']
  edited=self.client.patch('/api/v1/knowledge/documents/'+document,json={'title':'未发布新标题','markdown':'# 未发布新内容','requiresAcknowledgement':False},headers={'X-CSRF-Token':self.csrf})
  self.assertEqual(edited.status_code,200,edited.text)
  self.login('editor')
  draft=self.client.get('/api/v1/knowledge/documents/'+document).json()
  self.assertEqual(draft['title'],'未发布新标题')
  self.assertIsNone(draft['contentVersion'])
  immutable=self.client.get('/api/v1/knowledge/documents/'+document,params={'published':'true'})
  self.assertEqual(immutable.status_code,200,immutable.text)
  immutable=immutable.json()
  self.assertEqual((immutable['title'],immutable['markdown'],immutable['status']),('已发布标题','# 已发布正文','published'))
  self.assertEqual((immutable['contentVersion'],immutable['versionId']),(1,version_id))
  self.assertTrue(immutable['requiresAcknowledgement'])
  self.assertTrue(immutable['canEdit'])
  assignment=self.client.get('/api/v1/me/learning-assignments').json()['items'][0]
  self.assertEqual(assignment['versionId'],immutable['versionId'])
  self.assertEqual(self.post('/me/learning-assignments/'+assignment['id']+'/acknowledgements').status_code,201)
  record=self.client.get('/api/v1/employees/'+self.employee_ids['editor']+'/learning-records').json()['items'][0]
  self.assertEqual((record['title'],record['versionId']),('已发布标题',version_id))
  for state in ('draft','in_review'):
   with self.subTest(revision_status=state):
    self.login('admin')
    if state=='in_review':self.assertEqual(self.post('/knowledge/documents/'+document+'/submit-review').status_code,200)
    request=self.post('/onboarding-requests',{'employeeNumber':'NEW-'+state,'displayName':'修订期间入职','departmentId':self.department_id,'positionId':self.position_id,'startDate':date.today().isoformat()})
    self.assertEqual(request.status_code,201,request.text)
    self.login('hruser')
    approved=self.post('/onboarding-requests/'+request.json()['id']+'/decision',{'action':'approve'})
    self.assertEqual(approved.status_code,200,approved.text)
    username='new_'+state
    account=self.post('/admin/users',{'username':username,'password':self.password,'role':'employee','employeeId':approved.json()['employeeId']})
    self.assertEqual(account.status_code,201,account.text)
    self.login(username)
    tasks=self.client.get('/api/v1/me/learning-assignments').json()['items']
    self.assertEqual(len(tasks),1)
    self.assertEqual((tasks[0]['version'],tasks[0]['versionId'],tasks[0]['status']),(1,version_id,'pending'))
    content=self.client.get('/api/v1/knowledge/documents/'+document,params={'published':'true'}).json()
    self.assertEqual(content['versionId'],tasks[0]['versionId'])
    self.assertEqual(content['title'],'已发布标题')

 def test_static_frontend_does_not_capture_unknown_api_or_backend_paths(self):
  with tempfile.TemporaryDirectory() as directory:
   frontend=Path(directory)
   (frontend/'assets').mkdir()
   (frontend/'index.html').write_text('<main>Frontend fixture</main>',encoding='utf-8')
   (frontend/'assets'/'app.js').write_text('window.fixture=true;',encoding='utf-8')
   with patch('app.main.FRONTEND_DIRECTORY',frontend):
    app=create_app('sqlite:///:memory:',cookie_secure=False)
   try:
    with TestClient(app) as client:
     self.assertIn('Frontend fixture',client.get('/').text)
     self.assertEqual(client.get('/assets/app.js').text,'window.fixture=true;')
     missing=client.get('/api/v1/does-not-exist')
     self.assertEqual(missing.status_code,404)
     self.assertEqual(missing.json(),{'detail':'Not Found'})
     self.assertEqual(client.get('/backend/app/main.py').status_code,404)
     self.assertEqual(client.get('/assets/%2e%2e/index.html').status_code,404)
   finally:app.state.engine.dispose()


if __name__=='__main__':unittest.main()
