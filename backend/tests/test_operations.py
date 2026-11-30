import csv
import io
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import date, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from app.main import create_app, hash_password
from app.models import Audit, Dept, Employee, Hire, Position, User
from app.operations import CSV_FIELDS, ImportPreview, company_today
from maintenance import copy_database, sha256, verify


class OperationsTest(unittest.TestCase):
    def setUp(self):
        self.app=create_app('sqlite:///:memory:',cookie_secure=False);self.client=TestClient(self.app)
        with self.app.state.session_factory() as db:
            for username,role in [('admin','admin'),('hr','hr'),('employee','employee')]:db.add(User(username=username,role=role,password_hash=hash_password('fixture-password-2026')))
            dept=Dept(name='测试部门');db.add(dept);db.flush();pos=Position(name='测试岗位',department_id=dept.id);db.add(pos);db.flush()
            employee=Employee(number='BASE-001',name='测试员工',department_id=dept.id,position_id=pos.id,start_date=company_today());db.add(employee);db.commit()
            self.department,self.position,self.employee=dept.id,pos.id,employee.id
        self.login('admin')
    def tearDown(self):self.client.close();self.app.state.engine.dispose()
    def login(self,username):
        self.client.cookies.clear();r=self.client.post('/api/v1/auth/sessions',json={'username':username,'password':'fixture-password-2026'});self.assertEqual(r.status_code,201,r.text);self.csrf=r.json()['csrfToken']
    def post(self,path,data):return self.client.post('/api/v1'+path,json=data,headers={'X-CSRF-Token':self.csrf})
    def make_csv(self,number='CSV-001',name='导入员工',department=None,position=None,start=None):
        out=io.StringIO(newline='');writer=csv.writer(out);writer.writerow(CSV_FIELDS);writer.writerow([number,name,department or self.department,position or self.position,start or company_today().isoformat()]);return out.getvalue()
    def counts(self):
        with self.app.state.session_factory() as db:return tuple(db.scalar(select(func.count()).select_from(model)) for model in [Employee,Hire])
    def preview(self,**kwargs):return self.post('/data/employees/import-preview',{'csvText':self.make_csv(**kwargs)})
    def contract(self,**kwargs):return {'employeeId':self.employee,'contractNumber':'CN-001','contractType':'fixed','startDate':(company_today()-timedelta(days=365)).isoformat(),'endDate':(company_today()+timedelta(days=10)).isoformat(),**kwargs}
    def test_contract_renewal_reminder_and_minimal_metadata(self):
        created=self.post('/contracts',self.contract());self.assertEqual(created.status_code,201,created.text);contract=created.json();self.assertEqual(contract['reminder'],'due')
        reminders=self.client.get('/api/v1/contracts/reminders').json()['items'];self.assertEqual([x['id'] for x in reminders],[contract['id']])
        renewed=self.post('/contracts/'+contract['id']+'/renewals',self.contract(contractNumber='CN-002',startDate=(company_today()+timedelta(days=11)).isoformat(),endDate=(company_today()+timedelta(days=376)).isoformat()));self.assertEqual(renewed.status_code,201,renewed.text);self.assertEqual(renewed.json()['renewedFrom'],contract['id'])
        self.assertEqual(self.post('/contracts/'+contract['id']+'/renewals',self.contract(contractNumber='CN-003')).status_code,409)
        self.assertEqual(self.client.get('/api/v1/contracts/reminders').json()['items'],[])
        self.assertEqual(self.post('/contracts',self.contract(contractNumber='CN-004',salary=1000)).status_code,422)
        self.assertEqual(self.post('/contracts',self.contract(contractNumber='CN-004',identityNumber='test')).status_code,422)
    def test_contract_validation_and_renewal_atomicity(self):
        for changes in [{'endDate':None},{'endDate':'2000-01-01'},{'contractType':'open_ended'},{'employeeId':'missing'}]:self.assertEqual(self.post('/contracts',self.contract(**changes)).status_code,422)
        original=self.post('/contracts',self.contract()).json()
        self.assertEqual(self.post('/contracts',self.contract()).status_code,409)
        bad=self.post('/contracts/'+original['id']+'/renewals',self.contract(contractNumber='CN-002'));self.assertEqual(bad.status_code,422,bad.text)
        self.assertEqual(self.client.get('/api/v1/contracts').json()['items'][0]['status'],'active')
    def test_csv_preview_confirm_creates_only_requests_and_other_approval(self):
        initial=self.counts();preview=self.preview();self.assertEqual(preview.status_code,200,preview.text);data=preview.json();self.assertTrue(data['canConfirm']);self.assertEqual(self.counts(),initial)
        done=self.post('/data/employees/import-confirm',{'previewId':data['previewId']});self.assertEqual(done.status_code,201,done.text);self.assertEqual(self.counts(),(initial[0],initial[1]+1));request=done.json()['requestIds'][0]
        self.assertEqual(self.post('/data/employees/import-confirm',{'previewId':data['previewId']}).status_code,409)
        self.assertEqual(self.post('/onboarding-requests/'+request+'/decision',{'action':'approve'}).status_code,422)
        self.login('hr');approved=self.post('/onboarding-requests/'+request+'/decision',{'action':'approve'});self.assertEqual(approved.status_code,200,approved.text);self.assertEqual(self.counts()[0],initial[0]+1)
    def test_csv_rejects_malformed_sensitive_columns_and_limits(self):
        for text in ['employeeNumber,displayName,identityNumber\n1,姓名,123\n',','.join(CSV_FIELDS)+'\nshort,row\n',','.join(CSV_FIELDS)+'\n',self.make_csv().replace('CSV-001','x'*41),self.make_csv().replace('CSV-001','=SUM(1+1)')]:
            result=self.post('/data/employees/import-preview',{'csvText':text})
            self.assertTrue(result.status_code==422 or not result.json()['canConfirm'],result.text)
        result=self.post('/data/employees/import-preview',{'csvText':self.make_csv()+self.make_csv().split('\n')[1]+'\n'});self.assertFalse(result.json()['canConfirm'])
        self.assertEqual(self.post('/data/employees/import-preview',{'csvText':'x'*256001}).status_code,422)
        self.assertEqual(self.post('/data/employees/import-preview',{'csvText':'汉'*100000}).status_code,422)
        huge=self.make_csv().splitlines()[0]+'\n'+'\n'.join(self.make_csv(number=f'N-{n}').splitlines()[1] for n in range(501))
        self.assertEqual(self.post('/data/employees/import-preview',{'csvText':huge}).status_code,422)
    def test_csv_preview_revalidates_and_is_bound_to_actor(self):
        preview=self.preview().json();self.login('hr');self.assertEqual(self.post('/data/employees/import-confirm',{'previewId':preview['previewId']}).status_code,404)
        self.login('admin')
        with self.app.state.session_factory() as db:db.get(Position,self.position).active=False;db.commit()
        self.assertEqual(self.post('/data/employees/import-confirm',{'previewId':preview['previewId']}).status_code,409)
        self.assertEqual(self.counts(),(1,0))
        with self.app.state.session_factory() as db:db.get(Position,self.position).active=True;db.get(ImportPreview,preview['previewId']).expires_at=company_today()-timedelta(days=1);db.commit()
        self.assertEqual(self.post('/data/employees/import-confirm',{'previewId':preview['previewId']}).status_code,409)
    def test_csv_validation_handles_future_duplicate_and_department_mismatch(self):
        for kwargs in [{'number':'BASE-001'},{'start':(company_today()+timedelta(days=1)).isoformat()},{'department':'missing'},{'position':'missing'},{'name':'=cmd()'},{'start':'20260101'}]:
            result=self.preview(**kwargs);self.assertEqual(result.status_code,200,result.text);self.assertFalse(result.json()['canConfirm']);self.assertIsNone(result.json()['previewId'])
    def test_safe_export_formula_protection_and_audit_filters(self):
        with self.app.state.session_factory() as db:db.get(Employee,self.employee).name=' =1+1';db.commit()
        template=self.client.get('/api/v1/data/employees/template');self.assertEqual(next(csv.reader(io.StringIO(template.text.lstrip('\ufeff')))),CSV_FIELDS)
        exported=self.client.get('/api/v1/data/employees/export');self.assertEqual(exported.status_code,200);rows=list(csv.DictReader(io.StringIO(exported.text.lstrip('\ufeff'))));self.assertEqual(rows[0]['displayName'],"' =1+1");self.assertNotIn('password',exported.text);self.assertIn('no-store',exported.headers['Cache-Control'])
        events=self.client.get('/api/v1/operations/audit-events?action=employees.exported&kind=employee_export').json()['items'];self.assertEqual(len(events),1);self.assertEqual(events[0]['details']['count'],1)
        self.assertEqual(self.client.get('/api/v1/operations/audit-events?from_date=2026-12-01&to_date=2026-11-01').status_code,422)
    def test_operations_permissions_and_csrf(self):
        self.assertEqual(self.client.post('/api/v1/contracts',json=self.contract()).status_code,403)
        self.login('employee')
        for path in ['/contracts','/contracts/reminders','/data/employees/template','/data/employees/export','/operations/audit-events']:self.assertEqual(self.client.get('/api/v1'+path).status_code,403,path)
        self.assertEqual(self.preview().status_code,403)
        self.assertEqual(self.post('/contracts',self.contract()).status_code,403)


class MaintenanceTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.directory=Path(self.temp.name);self.source=self.directory/'source.sqlite'
        with closing(sqlite3.connect(self.source)) as db:db.execute('CREATE TABLE fixture(id INTEGER PRIMARY KEY, value TEXT)');db.execute('INSERT INTO fixture(value) VALUES(?)',('preserved',));db.commit()
    def tearDown(self):self.temp.cleanup()
    def test_backup_verify_restore_without_source_change_or_overwrite(self):
        before=sha256(self.source);backup=self.directory/'backup.sqlite';result=copy_database(self.source,backup)
        self.assertEqual(sha256(self.source),before);self.assertEqual(verify(backup,result['manifest'])['manifestVerified'],True)
        restored=self.directory/'restored.sqlite';copy_database(backup,restored,'restore',result['manifest'])
        with closing(sqlite3.connect(restored)) as db:self.assertEqual(db.execute('SELECT value FROM fixture').fetchone()[0],'preserved')
        with self.assertRaises(FileExistsError):copy_database(self.source,backup)
        with self.assertRaises(ValueError):copy_database(self.source,self.directory/'bad-restore.sqlite','restore')
        self.assertFalse((self.directory/'bad-restore.sqlite').exists())
    def test_manifest_tamper_is_rejected(self):
        backup=self.directory/'backup.sqlite';result=copy_database(self.source,backup)
        with closing(sqlite3.connect(backup)) as db:db.execute("UPDATE fixture SET value='tampered'");db.commit()
        with self.assertRaises(ValueError):verify(backup,result['manifest'])
    def test_migrate_only_new_copy_and_current_schema(self):
        before=sha256(self.source);target=self.directory/'migrated.sqlite';result=copy_database(self.source,target,'migrate');self.assertEqual(sha256(self.source),before);self.assertEqual(result['userVersion'],2)
        checked=verify(target,result['manifest'],True);self.assertIn('employment_contracts',checked['tables']);self.assertIn('employee_import_previews',checked['tables'])
        with closing(sqlite3.connect(target)) as db:self.assertEqual(db.execute('SELECT value FROM fixture').fetchone()[0],'preserved')
        with self.assertRaises(ValueError):verify(self.source,require_current=True)
    def test_invalid_sqlite_produces_no_destination(self):
        invalid=self.directory/'invalid.sqlite';invalid.write_text('not a database');target=self.directory/'never.sqlite'
        with self.assertRaises(sqlite3.Error):copy_database(invalid,target)
        self.assertFalse(target.exists())
    def test_backup_captures_committed_live_wal(self):
        with closing(sqlite3.connect(self.source)) as writer:
            writer.execute('PRAGMA journal_mode=WAL');writer.execute('PRAGMA wal_autocheckpoint=0');writer.execute('INSERT INTO fixture(value) VALUES(?)',('live-wal',));writer.commit()
            before=sha256(self.source);backup=self.directory/'wal-backup.sqlite';copy_database(self.source,backup)
            self.assertEqual(sha256(self.source),before)
            with closing(sqlite3.connect(backup)) as db:self.assertEqual(db.execute('SELECT value FROM fixture ORDER BY id').fetchall(),[('preserved',),('live-wal',)])
    def test_migrate_rejects_missing_columns_and_preserves_source(self):
        broken=self.directory/'broken.sqlite'
        with closing(sqlite3.connect(broken)) as db:db.execute('CREATE TABLE users(id TEXT PRIMARY KEY)');db.commit()
        before=sha256(broken);target=self.directory/'failed-migration.sqlite'
        with self.assertRaises(ValueError):copy_database(broken,target,'migrate')
        self.assertEqual(sha256(broken),before);self.assertFalse(target.exists());self.assertFalse(Path(str(target)+'.manifest.json').exists())

if __name__=='__main__':unittest.main()
