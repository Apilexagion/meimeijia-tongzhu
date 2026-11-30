import unittest
from datetime import date
from fastapi.testclient import TestClient
from sqlalchemy import func,select
from app.main import Audit,Doc,User,Employee,hash_password,create_app

class FlowTest(unittest.TestCase):
 def setUp(self):
  self.app=create_app('sqlite:///:memory:',cookie_secure=False)
  self.client=TestClient(self.app)
  with self.app.state.session_factory() as db:
   db.add(User(username='admin',password_hash=hash_password('long-admin-password'),role='admin'));db.add(User(username='hruser',password_hash=hash_password('long-hr-password'),role='hr'));db.commit()
  self.login('admin','long-admin-password')
 def login(self,user,password):
  r=self.client.post('/api/v1/auth/sessions',json={'username':user,'password':password});self.assertEqual(r.status_code,201,r.text)
  self.csrf=self.client.cookies.get('tz_csrf')
 def post(self,path,body=None):return self.client.post('/api/v1'+path,json=body or {},headers={'X-CSRF-Token':self.csrf})
 def test_onboarding_knowledge_relearning(self):
  d=self.post('/departments',{'name':'设计部'});self.assertEqual(d.status_code,201,d.text);dept=d.json()['id']
  p=self.post('/positions',{'name':'室内设计师','departmentId':dept});self.assertEqual(p.status_code,201,p.text);pos=p.json()['id']
  s=self.post('/knowledge/spaces',{'name':'员工入职','departmentIds':[dept]});self.assertEqual(s.status_code,201,s.text);space=s.json()['id']
  doc=self.post('/knowledge/documents',{'spaceId':space,'title':'入职须知','markdown':'# 欢迎','requiresAcknowledgement':True});self.assertEqual(doc.status_code,201,doc.text);docid=doc.json()['id']
  self.assertEqual(self.post(f'/knowledge/documents/{docid}/submit-review').status_code,200)
  v1=self.post(f'/knowledge/documents/{docid}/publish');self.assertEqual(v1.status_code,200,v1.text)

  self.login('hruser','long-hr-password')
  hire=self.post('/onboarding-requests',{'employeeNumber':'MMJ-001','displayName':'测试员工','departmentId':dept,'positionId':pos,'startDate':date.today().isoformat()});self.assertEqual(hire.status_code,201,hire.text);hid=hire.json()['id']
  self.assertEqual(self.post(f'/onboarding-requests/{hid}/decision',{'action':'approve'}).status_code,422)
  self.client.cookies.clear();self.login('admin','long-admin-password')
  approved=self.post(f'/onboarding-requests/{hid}/decision',{'action':'approve'});self.assertEqual(approved.status_code,200,approved.text);employee=approved.json()['employeeId']
  self.assertEqual(self.post(f'/onboarding-requests/{hid}/decision',{'action':'approve'}).status_code,409)
  created=self.post('/admin/users',{'username':'newhire','password':'long-employee-password','role':'employee','employeeId':employee});self.assertEqual(created.status_code,201,created.text)
  self.client.cookies.clear();self.login('newhire','long-employee-password')
  items=self.client.get('/api/v1/me/learning-assignments').json()['items'];self.assertEqual(len(items),1);assignment=items[0]
  self.assertEqual(self.post(f"/me/learning-assignments/{assignment['id']}/acknowledgements").status_code,201)
  self.assertEqual(self.post(f"/me/learning-assignments/{assignment['id']}/acknowledgements").status_code,409)
  self.client.cookies.clear();self.login('admin','long-admin-password')
  edited=self.client.patch(f'/api/v1/knowledge/documents/{docid}',json={'markdown':'# 更新版'},headers={'X-CSRF-Token':self.csrf});self.assertEqual(edited.status_code,200,edited.text)
  self.client.cookies.clear();self.login('newhire','long-employee-password')
  visible=self.client.get(f'/api/v1/knowledge/documents/{docid}');self.assertEqual(visible.status_code,200,visible.text);self.assertEqual(visible.json()['markdown'],'# 欢迎')
  self.client.cookies.clear();self.login('admin','long-admin-password')
  self.assertEqual(self.post(f'/knowledge/documents/{docid}/publish').status_code,409)
  self.assertEqual(self.post(f'/knowledge/documents/{docid}/submit-review').status_code,200)
  self.assertEqual(self.post(f'/knowledge/documents/{docid}/publish').status_code,200)
  self.client.cookies.clear();self.login('admin','long-admin-password')
  edited=self.client.patch(f'/api/v1/knowledge/documents/{docid}',json={'markdown':'# 第三版'},headers={'X-CSRF-Token':self.csrf});self.assertEqual(edited.status_code,200,edited.text)
  self.assertEqual(self.post(f'/knowledge/documents/{docid}/submit-review').status_code,200)
  self.assertEqual(self.post(f'/knowledge/documents/{docid}/publish').status_code,200)
  self.client.cookies.clear();self.login('newhire','long-employee-password')
  items=self.client.get('/api/v1/me/learning-assignments').json()['items'];self.assertEqual(len(items),3)
  v1=next(x for x in items if x['version']==1);v2=next(x for x in items if x['version']==2);latest=next(x for x in items if x['version']==3)
  self.assertEqual(v1['status'],'completed');self.assertEqual(v2['status'],'superseded');self.assertTrue(v2['requiresRelearning'])
  self.assertEqual(self.post(f"/me/learning-assignments/{v2['id']}/acknowledgements").status_code,409)
  self.assertEqual(self.post(f"/me/learning-assignments/{latest['id']}/acknowledgements").status_code,201)
  self.assertEqual(self.client.get(f'/api/v1/employees/{employee}/learning-records').status_code,200)
 def test_csrf_and_roles(self):
  self.assertEqual(self.client.post('/api/v1/departments',json={'name':'无 CSRF'}).status_code,403)
  self.client.cookies.clear();self.login('hruser','long-hr-password')
  self.assertEqual(self.post('/admin/users',{'username':'tryadmin','password':'long-password','role':'admin'}).status_code,403)
  self.assertEqual(self.client.delete('/api/v1/auth/session',headers={'X-CSRF-Token':self.csrf}).status_code,204)
  self.assertEqual(self.client.get('/api/v1/auth/me').status_code,401)
 def test_department_scope_hides_and_blocks_editor_actions(self):
  design=self.post('/departments',{'name':'设计部'}).json()['id']
  other=self.post('/departments',{'name':'工程部'}).json()['id']
  p1=self.post('/positions',{'name':'设计师','departmentId':design}).json()['id']
  p2=self.post('/positions',{'name':'项目经理','departmentId':other}).json()['id']
  space=self.post('/knowledge/spaces',{'name':'设计规范','departmentIds':[design]}).json()['id']
  doc=self.post('/knowledge/documents',{'spaceId':space,'title':'设计流程','markdown':'# 草稿'}).json()['id']
  with self.app.state.session_factory() as db:
   e=Employee(number='ENG-001',name='工程员工',department_id=other,position_id=p2,start_date=date.today());db.add(e);db.flush()
   editor=User(username='othereditor',password_hash=hash_password('long-editor-password'),role='knowledge_editor',employee_id=e.id);db.add(editor);db.commit()
  self.client.cookies.clear();self.login('othereditor','long-editor-password')
  self.assertEqual(self.client.get(f'/api/v1/knowledge/documents/{doc}').status_code,404)
  self.assertEqual(self.client.patch(f'/api/v1/knowledge/documents/{doc}',json={'markdown':'# 越权'},headers={'X-CSRF-Token':self.csrf}).status_code,404)
  self.assertEqual(self.post(f'/knowledge/documents/{doc}/submit-review').status_code,404)
  self.assertEqual(self.post(f'/knowledge/documents/{doc}/publish').status_code,404)
 def test_document_creation_requires_editor_role_and_department_scope(self):
  design=self.post('/departments',{'name':'设计部'}).json()['id']
  other=self.post('/departments',{'name':'工程部'}).json()['id']
  design_pos=self.post('/positions',{'name':'设计师','departmentId':design}).json()['id']
  other_pos=self.post('/positions',{'name':'项目经理','departmentId':other}).json()['id']
  space=self.post('/knowledge/spaces',{'name':'设计规范','departmentIds':[design]}).json()['id']
  password='long-editor-password'
  with self.app.state.session_factory() as db:
   for number,username,role,department,position in [
    ('DES-001','scopededitor','knowledge_editor',design,design_pos),
    ('ENG-001','outsideeditor','knowledge_editor',other,other_pos),
    ('DES-002','scopedreader','employee',design,design_pos),
   ]:
    employee=Employee(number=number,name=username,department_id=department,position_id=position,start_date=date.today())
    db.add(employee);db.flush()
    db.add(User(username=username,password_hash=hash_password(password),role=role,employee_id=employee.id))
   db.add(User(username='unlinkededitor',password_hash=hash_password(password),role='knowledge_editor'))
   db.commit()
  def counts():
   with self.app.state.session_factory() as db:
    return db.scalar(select(func.count()).select_from(Doc)),db.scalar(select(func.count()).select_from(Audit))
  for username in ['outsideeditor','scopedreader','unlinkededitor']:
   with self.subTest(username=username):
    self.client.cookies.clear();self.login(username,password)
    before=counts()
    rejected=self.post('/knowledge/documents',{'spaceId':space,'title':'不可创建','markdown':'# 草稿'})
    self.assertEqual(rejected.status_code,404,rejected.text)
    self.assertEqual(counts(),before,'拒绝请求不得创建文档或成功审计记录')
  self.client.cookies.clear();self.login('scopededitor',password)
  before=counts()
  created=self.post('/knowledge/documents',{'spaceId':space,'title':'设计流程','markdown':'# 草稿'})
  self.assertEqual(created.status_code,201,created.text)
  self.assertEqual(created.json()['status'],'draft')
  self.assertEqual(counts(),(before[0]+1,before[1]+1))
  with self.app.state.session_factory() as db:
   document=db.get(Doc,created.json()['id'])
   editor=db.scalar(select(User).where(User.username=='scopededitor'))
   self.assertEqual((document.space_id,document.owner),(space,editor.id))
   event=db.scalar(select(Audit).where(Audit.action=='document.created',Audit.resource_id==document.id))
   self.assertIsNotNone(event)
   self.assertEqual((event.actor_id,event.kind),(editor.id,'document'))
 def tearDown(self):self.client.close();self.app.state.engine.dispose()

if __name__=='__main__':unittest.main()
