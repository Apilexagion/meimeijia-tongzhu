const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {ChromeQA,delay}=require('./cdp.cjs');
const out=process.env.QA_OUTPUT_DIR || fs.mkdtempSync(path.join(require('node:os').tmpdir(),'tongzhu-e2e-'));
const base=process.env.QA_BASE_URL || process.argv.find(arg=>arg.startsWith('--base-url='))?.slice(11) || 'http://127.0.0.1:60521';
const mobile=process.argv.includes('--mobile') || process.env.QA_MOBILE==='1';
const viewportName=mobile?'mobile':'desktop';
const captures=[];
async function capture(name){const filename=name+'-'+viewportName+'.png';await qa.screenshot(path.join(out,filename));captures.push(filename);}
const password='Tongzhu-QA-Users-2026';
let qa; const checks=[];
function ok(name,value=true){assert.ok(value,name);checks.push(name);console.log('PASS '+name);}
async function visibleText(text){await qa.waitFor(`document.querySelector('#page')?.innerText.includes(${JSON.stringify(text)})`,8000);}
async function clickText(text,root='body'){
  const selector=await qa.eval((text,root)=>{const list=[...document.querySelector(root).querySelectorAll('button,a')].filter(x=>x.textContent.trim()===text && x.getBoundingClientRect().width);if(!list.length)throw Error('No control: '+text);list[0].setAttribute('data-qa-click','1');return '[data-qa-click="1"]';},text,root);
  await qa.click(selector);await qa.eval(()=>document.querySelector('[data-qa-click]')?.removeAttribute('data-qa-click'));
}
async function open(hash,title){await qa.eval(hash=>location.hash='#'+hash,hash);await qa.waitFor(`document.querySelector('#page h1')?.textContent===${JSON.stringify(title)}`);}
async function login(username,pw=password){
  if(await qa.eval(()=>Boolean(document.querySelector('[data-action=logout]')))){await qa.click('[data-action=logout]');await qa.waitFor(`Boolean(document.querySelector('#login-form'))`);}
  await qa.form({'#username':username,'#password':pw});await qa.click('#login-form button[type=submit]');await qa.waitFor(`document.querySelector('#page h1')?.textContent==='我的工作台'`);ok('登录 '+username);
}
async function account(username,role){
  await qa.click('[data-action=new-account]');await qa.waitFor(`document.querySelector('#dialog')?.open`);await qa.form({'#account-form #username':username,'#account-form #password':password,'#account-form #role':role});await qa.click('#account-form button[type=submit]');await qa.waitFor(`!document.querySelector('#dialog').open`);await delay(150);
}
async function browserApi(url,method='GET',body){return qa.eval(async(url,method,body)=>{const me=await(await fetch('/api/v1/auth/me')).json();const response=await fetch('/api/v1'+url,{method,headers:{'Content-Type':'application/json','X-CSRF-Token':me.csrfToken},...(body?{body:JSON.stringify(body)}:{})});return{status:response.status,data:response.status===204?null:await response.json()};},url,method,body);}
async function noError(){ok('无未处理浏览器异常',qa.errors.length===0);}
(async()=>{
 fs.mkdirSync(out,{recursive:true});qa=await ChromeQA.launch({outputDirectory:out});await qa.device({width:mobile?390:1440,height:mobile?844:1000,mobile});
 try{
  await qa.goto(base);await qa.waitFor(`Boolean(document.querySelector('#login-form'))`);
  await qa.form({'#username':'qa_admin','#password':'wrong-password'});await qa.click('#login-form button[type=submit]');await qa.waitFor(`!document.querySelector('[data-form-error]').hidden`);ok('错误密码可见反馈');
  await capture('login-light');
  await login('qa_admin','Tongzhu-QA-Admin-2026');
  await qa.goto(base+'/?restore=1#home');await qa.waitFor(`document.querySelector('#page h1')?.textContent==='我的工作台'`);ok('刷新恢复会话');
  const cookies=await qa.cookies();ok('会话HttpOnly且限定API路径',cookies.some(x=>x.name==='tz_session'&&x.httpOnly&&x.path==='/api/v1'));
  ok('根页面不读取认证Cookie',await qa.eval(()=>!document.cookie.includes('tz_session')&&!document.cookie.includes('tz_csrf')));
  await open('organization','部门与岗位');
  await qa.click('[data-action=add-department]');await qa.fill('#organization-form #name','联调设计部');await qa.click('#organization-form button[type=submit]');await qa.waitFor(`!document.querySelector('#dialog').open`);await visibleText('联调设计部');
  await qa.click('[data-action=add-position]');await qa.fill('#organization-form #name','联调设计师');await qa.eval(()=>{const el=document.querySelector('#organization-form #departmentId');el.value=[...el.options].find(x=>x.text==='联调设计部').value;el.dispatchEvent(new Event('change',{bubbles:true}));});await qa.click('#organization-form button[type=submit]');await qa.waitFor(`!document.querySelector('#dialog').open`);await visibleText('联调设计师');ok('空库组织岗位可创建');
  await account('qa_hr','hr');await account('qa_editor','knowledge_editor');await account('qa_reviewer','knowledge_reviewer');ok('管理员创建分工账号');
  await login('qa_hr');await open('onboarding/new','新建入职申请');
  await qa.form({'#employeeNumber':'QA-001','#displayName':'联调员工'});
  await qa.eval(()=>{const el=document.querySelector('#departmentId');el.value=[...el.options].find(x=>x.text==='联调设计部').value;el.dispatchEvent(new Event('change',{bubbles:true}));});
  await qa.eval(()=>{const el=document.querySelector('#positionId');el.value=[...el.options].find(x=>x.text==='联调设计师').value;});
  await qa.click('#hire-form button[type=submit]');await qa.waitFor(`document.querySelector('#page h1')?.textContent==='入职申请'`);await visibleText('联调员工');
  const requestId=(await browserApi('/onboarding-requests')).data.items[0].id;
  await open('onboarding/'+requestId,'入职申请详情');ok('申请人不能看到自批表单',await qa.eval(()=>!document.querySelector('#decision-form')));
  const selfDecision=await browserApi('/onboarding-requests/'+requestId+'/decision','POST',{action:'approve'});ok('服务端拒绝自批',selfDecision.status===422);
  await login('qa_admin','Tongzhu-QA-Admin-2026');await open('onboarding/'+requestId,'入职申请详情');await qa.fill('#comment','联调资料已核对');await qa.click('#decision-form button[value=approve]');await visibleText('已通过');ok('他人审批建档');
  const employeeId=(await browserApi('/onboarding-requests/'+requestId)).data.employeeId;
  await open('employees/'+employeeId,'员工档案');await qa.click('[data-action=create-account]');await qa.form({'#account-form #username':'qa_employee','#account-form #password':password});await qa.click('#account-form button[type=submit]');await qa.waitFor(`!document.querySelector('#dialog').open`);await visibleText('qa_employee');ok('账号关联员工档案');
  await open('knowledge','知识中心');await clickText('新建知识空间');await qa.waitFor(`Boolean(document.querySelector('#space-form'))`);await qa.form({'#name':'入职联调知识','#description':'纯虚构联调内容'});await qa.click('#space-form button[type=submit]');await visibleText('入职联调知识');
  const spaceId=(await browserApi('/knowledge/spaces')).data.items[0].id;ok('知识授权空间可创建');
  await login('qa_editor');await open('knowledge/'+spaceId,'入职联调知识');await clickText('新建草稿');await qa.waitFor(`Boolean(document.querySelector('#document-form'))`);await qa.form({'#title':'入职指引 v1','#markdown':'# 入职指引\n\n请核对制度与工作流程。\n\n- 了解部门\n- 确认岗位\n\n<script>window.qaXss=1</script>\n[unsafe](javascript:alert(1))','input[name=requiresAcknowledgement]':true});await clickText('预览正文');ok('Markdown脚本不执行',await qa.eval(()=>!window.qaXss&&!document.querySelector('#md-preview script')&&!document.querySelector('#md-preview a[href^="javascript:"]')));await clickText('编辑正文');await qa.click('#document-form button[type=submit]');await qa.waitFor(`Boolean(document.querySelector('#edit-document-form'))`);
  const documentId=(await browserApi('/knowledge/documents?space_id='+spaceId)).data.items[0].id;
  await qa.click('#edit-document-form button[value=submit]');await visibleText('待审核');ok('编辑提交审核');
  await login('qa_admin','Tongzhu-QA-Admin-2026');await open('knowledge/'+spaceId+'/'+documentId,'入职指引 v1');await qa.fill('#title','未保存的临时标题');ok('未保存修改不能直接发布',await qa.eval(()=>document.querySelector('[data-action=publish-document]').disabled&&document.querySelector('[data-publish-hint]').textContent.includes('先保存')));
  await login('qa_reviewer');await open('knowledge/'+spaceId+'/'+documentId,'入职指引 v1');await qa.click('[data-action=publish-document]');await visibleText('已发布版本 v1');ok('审核角色发布v1');
  await login('qa_employee');await open('learning','我的学习');await clickText('开始阅读');await qa.waitFor(`Boolean(document.querySelector('[data-action=ack]'))`);
  const assignmentsV1=(await browserApi('/me/learning-assignments')).data.items;const assignmentV1=assignmentsV1.find(x=>x.status==='pending');
  await qa.click('[data-action=ack]');await qa.waitFor(`document.querySelector('#page h1')?.textContent==='我的学习'`);await visibleText('已确认');ok('员工阅读确认v1');
  const forbidden=await browserApi('/employees');ok('员工无法查看HR员工目录',forbidden.status===403);
  await login('qa_editor');await open('knowledge/'+spaceId+'/'+documentId,'入职指引 v1');await qa.form({'#title':'入职指引 v2','#markdown':'# 入职指引（修订）\n\n新增：现场作业需要双人复核。\n\n- 保留历史确认\n- 新版本重新学习'});await qa.click('#edit-document-form button[value=save]');await visibleText('待发布修改');ok('已发布文档可修订为草稿');
  await login('qa_employee');const readerDraft=(await browserApi('/knowledge/documents/'+documentId)).data;ok('修订草稿对读者保密',readerDraft.title==='入职指引 v1'&&readerDraft.markdown.includes('请核对制度')&&!readerDraft.markdown.includes('双人复核'));
  await login('qa_editor');await open('knowledge/'+spaceId+'/'+documentId,'入职指引 v2');await qa.click('#edit-document-form button[value=submit]');await visibleText('待审核');
  await login('qa_reviewer');await open('knowledge/'+spaceId+'/'+documentId,'入职指引 v2');await qa.click('[data-action=publish-document]');await visibleText('已发布版本 v2');ok('审核发布v2');
  await login('qa_employee');await open('learning','我的学习');const after=(await browserApi('/me/learning-assignments')).data.items;
  ok('历史v1确认保留且v2独立待学',after.some(x=>x.version===1&&x.status==='completed')&&after.some(x=>x.version===2&&x.status==='pending'));
  await open('learning/'+assignmentV1.id,'入职指引 v1');ok('旧确认不展示新版正文',await qa.eval(()=>!document.querySelector('.markdown')&&document.querySelector('#page').textContent.includes('历史版本 1')));
  const repeat=await browserApi('/me/learning-assignments/'+assignmentV1.id+'/acknowledgements','POST',{});ok('重复确认旧任务被拒绝',repeat.status===409);
  await open('learning','我的学习');await clickText('开始阅读');await qa.waitFor(`Boolean(document.querySelector('[data-action=ack]'))`);await capture('learning-v2');await qa.click('[data-action=ack]');await qa.waitFor(`document.querySelector('#page h1')?.textContent==='我的学习'`);
  const records=(await browserApi('/employees/'+employeeId+'/learning-records')).data.items;ok('v1和v2均有独立确认记录',records.length===2&&records.map(x=>x.version).sort().join(',')==='1,2'&&records.every(x=>x.title&&x.acknowledgedAt));
  await capture('learning-history');
  await login('qa_hr');await open('employees/'+employeeId,'员工档案');await visibleText('入职指引 v2');ok('HR可追溯两版标题与确认时间');await capture('employee-records');
  if(process.env.QA_EXTENSION){
   const extensions=process.env.QA_EXTENSION.split(',').filter(Boolean);
   for(const extension of extensions) await require(path.resolve(__dirname,extension))({qa,base,out,mobile,password,ok,open,login,clickText,visibleText,browserApi,capture,ids:{requestId,employeeId,spaceId,documentId}});
  }
  await noError();
  const result={date:'2026-11-30',base,database:'sqlite:///:memory:',viewport:mobile?{width:390,height:844,touch:true}:{width:1440,height:1000},checks,browserExceptions:qa.errors,networkFailures:qa.failedRequests,captures,ids:{requestId,employeeId,spaceId,documentId}};fs.writeFileSync(path.join(out,'e2e-results.json'),JSON.stringify(result,null,2));
 }catch(error){fs.writeFileSync(path.join(out,'e2e-failure.json'),JSON.stringify({error:error.stack,checks,location:await qa.eval('location.href'),text:await qa.eval('document.body.innerText'),browserExceptions:qa.errors,networkFailures:qa.failedRequests},null,2));await qa.screenshot(path.join(out,'e2e-failure.png'));throw error;}
 finally{await qa.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
