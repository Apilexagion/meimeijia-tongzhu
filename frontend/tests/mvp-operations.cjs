const fs=require('node:fs');
const path=require('node:path');
const {delay}=require('./cdp.cjs');

// Extends the core UI flow; fixtures are created through forms in its fresh memory DB.
module.exports=async function operationsChecks(ctx){
  const {qa,out,ok,open,login,visibleText,capture}=ctx;
  const suffix=String(Date.now()).slice(-8),name='运营导入员工'+suffix,number='OP-'+suffix;
  const date=days=>new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Shanghai'}).format(new Date(Date.now()+days*86400000));
  await login('qa_admin','Tongzhu-QA-Admin-2026');
  await open('data-tools','员工数据工具');await qa.waitFor('Boolean(document.querySelector("details"))');await qa.click('details summary');
  const ids=await qa.eval(()=>{
    const rows=[...document.querySelectorAll('details tr')];
    const department=rows.find(row=>row.cells[0]?.textContent==='联调设计部');
    const position=rows.find(row=>row.cells[0]?.textContent==='联调设计师');
    if(!department||!position)throw new Error('Core flow department/position fixture missing');
    return{department:department.cells[1].textContent,position:position.cells[1].textContent};
  });ok('数据工具 UI 可查部门与岗位 ID',ids.department&&ids.position);
  const csv='employeeNumber,displayName,departmentId,positionId,startDate\n'+[number,name,ids.department,ids.position,date(0)].join(',')+'\n';
  await qa.fill('#csvText',csv.replace(number,'=1+1'));await qa.click('#import-form button[type=submit]');await visibleText('不允许电子表格公式前缀');ok('CSV 公式前缀在页面被拒绝',await qa.eval(()=>!document.querySelector('#confirm-import-form')));
  await qa.fill('#csvText',csv);await qa.click('#import-form button[type=submit]');await qa.waitFor('Boolean(document.querySelector("#confirm-import-form"))');await visibleText(name);await capture('operations-csv-preview');
  await qa.call('Page.setDownloadBehavior',{behavior:'allow',downloadPath:path.resolve(out)});await qa.click('a[href="/api/v1/data/employees/template"]');
  for(let index=0;index<40&&!fs.existsSync(path.join(out,'employee-import-template.csv'));index++)await delay(100);
  ok('CSV 模板通过页面下载',fs.existsSync(path.join(out,'employee-import-template.csv')));
  await qa.click('#confirm-import-form button[type=submit]');await qa.waitFor('document.querySelector("#page h1")?.textContent==="入职申请"');await visibleText(name);
  const requestHref=await qa.eval(name=>[...document.querySelectorAll('tbody tr')].find(row=>row.textContent.includes(name)).querySelector('a').hash,name);await open(requestHref.slice(1),'入职申请详情');
  ok('CSV 确认只生成待他人审批申请',await qa.eval(()=>!document.querySelector('#decision-form')&&document.querySelector('#page').textContent.includes('待审批')));
  await login('qa_hr');await open(requestHref.slice(1),'入职申请详情');await qa.click('#decision-form button[value=approve]');await visibleText('已通过');ok('CSV 员工经他人 UI 审批后建档');
  await open('contracts/new','登记合同元数据');await qa.eval(name=>{const el=document.querySelector('#employeeId');el.value=[...el.options].find(item=>item.textContent.includes(name)).value;el.dispatchEvent(new Event('change',{bubbles:true}));},name);
  await qa.form({'#contractNumber':'CN-'+suffix,'#startDate':date(-365),'#endDate':date(10),'#signedDate':date(-365)});await qa.click('#contract-form button[type=submit]');await qa.waitFor('document.querySelector("#page h1")?.textContent==="合同元数据台账"');await visibleText('CN-'+suffix);
  ok('合同登记与到期提醒可操作',await qa.eval(number=>[...document.querySelectorAll('section')][0].textContent.includes(number),'CN-'+suffix));await capture('operations-contract-reminder');
  const renewHref=await qa.eval(number=>[...document.querySelectorAll('tbody tr')].find(row=>row.textContent.includes(number)).querySelector('a').hash,'CN-'+suffix);await open(renewHref.slice(1),'合同续签登记');
  await qa.form({'#contractNumber':'RN-'+suffix,'#startDate':date(11),'#endDate':date(376),'#signedDate':date(0)});await qa.click('#contract-form button[type=submit]');await qa.waitFor('document.querySelector("#page h1")?.textContent==="合同元数据台账"');await visibleText('已续签');await visibleText('RN-'+suffix);ok('合同续签保留原记录和新期限');await capture('operations-contract-renewed');
  await open('data-tools','员工数据工具');await qa.click('a[href="/api/v1/data/employees/export"]');for(let index=0;index<40&&!fs.existsSync(path.join(out,'employees-safe.csv'));index++)await delay(100);
  ok('员工安全字段通过页面导出',fs.existsSync(path.join(out,'employees-safe.csv')));ok('导出无证件薪资密码字段',!/(password|salary|identityNumber)/i.test(fs.readFileSync(path.join(out,'employees-safe.csv'),'utf8')));
  await open('audit','审计记录');await qa.fill('#action','employees.exported');await qa.click('#audit-filter button[type=submit]');await visibleText('employees.exported');ok('审计筛选可追溯导出');await capture('operations-audit-filter');
  for(const theme of ['light','dark']){
    await qa.eval(theme=>{document.body.dataset.theme=theme;localStorage.setItem('tongzhu-theme',theme);},theme);
    for(const [hash,title]of [['contracts','合同元数据台账'],['data-tools','员工数据工具'],['audit','审计记录']]){
      await open(hash,title);await delay(100);ok('运营 '+hash+' '+(ctx.mobile?'390px':'1440px')+' '+theme+' 无整页横向溢出',await qa.eval(()=>document.documentElement.scrollWidth<=innerWidth));await capture('operations-'+hash+'-'+theme);
    }
  }
  ok('运营页面无未处理浏览器异常',qa.errors.length===0);ok('运营页面无网络失败',qa.failedRequests.length===0);
};
