import { api } from './api.js';
import { e, roles, badge, link, button, heading, empty, dateTime, localDate, field, input, select, formError, bindForm, modal, toast, mountTable } from './ui.js';

const statusOptions = [['submitted','待审批'],['approved','已通过'],['rejected','已驳回']];
const active = ctx => !ctx.active || ctx.active();
const errorBlock = error => '<div class="alert error" role="alert">' + e(error.message || '加载失败，请重试。') + '</div>';
const cells = values => values.map(value => '<td>' + value + '</td>').join('');
const descriptionList = values => '<dl class="description-list">' + values.map(item => '<div><dt>' + e(item[0]) + '</dt><dd>' + item[1] + '</dd></div>').join('') + '</dl>';
const person = value => value ? e(value) : '—';

export function createAccount(ctx, employee = null) {
  if(!active(ctx))return;
  const allowed = ctx.user.role === 'admin' ? ['admin','hr','manager','knowledge_editor','knowledge_reviewer','employee'] : ['manager','knowledge_editor','employee'];
  const options = allowed.map(id => ({id,name:roles[id]}));
  const accountField = employee ? '<div class="field"><span class="field-label">关联员工</span><p>' + e(employee.displayName) + ' · ' + e(employee.employeeNumber) + '</p><input type="hidden" name="employeeId" value="' + e(employee.id) + '"></div>' : '<p class="field-help">员工账号请从员工详情创建，以关联员工档案。</p>';
  const content = '<form id="account-form">' + formError() + input('username','登录账号',{max:80,min:3,autocomplete:'username',pattern:'[A-Za-z0-9._-]+'}) + input('password','初始密码',{type:'password',max:256,min:12,autocomplete:'new-password',help:'至少 12 位。创建后请通过安全渠道交付。'}) + select('role','角色',options,employee ? 'employee' : 'manager') + accountField + '<div class="dialog-actions"><button class="btn" type="button" data-close>取消</button><button class="btn btn-primary" type="submit">创建账号</button></div></form>';
  modal('创建账号',content,(dialog,close) => {
    const form=dialog.querySelector('#account-form');form.querySelector('[data-close]').onclick=close;
    bindForm(form,async data => {
      await api('/admin/users',{method:'POST',body:{username:data.get('username').trim(),password:data.get('password'),role:data.get('role'),...(employee ? {employeeId:employee.id} : {})}});
      if(!active(ctx)||!dialog.open||dialog.querySelector('#account-form')!==form)return;
      close();toast('账号已创建');await ctx.refresh();
    });
  });
}

async function onboarding(ctx,parts) {
  const id=parts[1];
  try {
    if(id && id!=='new') {
      const item=await api('/onboarding-requests/'+encodeURIComponent(id));if(!active(ctx))return;
      const actions=item.canDecide ? '<form id="decision-form" class="stack">'+formError()+field('comment','审批意见','<textarea id="comment" name="comment" maxlength="500" placeholder="补充审批意见（可选）"></textarea>')+'<div class="form-actions"><button class="btn btn-danger" type="submit" name="action" value="reject">驳回申请</button><button class="btn btn-primary" type="submit" name="action" value="approve">同意并建档</button></div></form>' : item.status==='submitted' ? '<p class="alert info">申请人不能审批自己的申请，需由其他人事或管理员处理。</p>' : '';
      const info=[['姓名',e(item.displayName)],['工号',e(item.employeeNumber)],['部门',person(item.departmentName)],['岗位',person(item.positionName)],['入职日期',e(item.startDate)],['申请人',person(item.createdByName)],['申请时间',e(dateTime(item.createdAt))],['审批人',person(item.decidedByName)],['审批时间',e(dateTime(item.decidedAt))],['审批意见',person(item.comment)],['员工档案',item.employeeId?link('/employees/'+item.employeeId,'查看档案'):'尚未建立']];
      const actionPanel=actions?'<section class="card"><div class="card-header"><h2>审批处理</h2></div><div class="card-body">'+actions+'</div></section>':'';
      const statusLabel=(statusOptions.find(option=>option[0]===item.status)||[])[1]||item.status;
      ctx.show(heading('入职申请详情',item.employeeNumber+' · '+statusLabel,link('/onboarding','返回申请列表'))+'<div class="detail-grid"><section class="card"><div class="card-header"><h2>申请信息</h2></div><div class="card-body">'+descriptionList(info)+'</div></section>'+actionPanel+'</div>');
      const form=ctx.page.querySelector('#decision-form');
      if(form)bindForm(form,async(data,event)=>{const action=event.submitter?.value;if(!['approve','reject'].includes(action))throw new Error('请选择同意或驳回。');await api('/onboarding-requests/'+encodeURIComponent(id)+'/decision',{method:'POST',body:{action,comment:data.get('comment')||null}});if(!active(ctx))return;toast(action==='approve'?'已同意并建立员工档案':'已驳回申请');await ctx.refresh();});
      return;
    }
    if(id==='new') {
      const result=await Promise.all([api('/departments'),api('/positions')]);if(!active(ctx))return;
      const depts=result[0].items.filter(item=>item.active).map(item=>({id:item.id,name:item.name}));
      const formHtml='<form id="hire-form"><div class="form-section"><h2>员工信息</h2><div class="form-grid">'+input('employeeNumber','工号',{max:40})+input('displayName','姓名',{max:100})+select('departmentId','部门',depts)+'<div class="field"><label for="positionId">岗位</label><select id="positionId" name="positionId" required><option value="">请选择部门</option></select></div>'+input('startDate','入职日期',{type:'date',value:localDate()})+'</div></div>'+formError()+'<div class="form-actions"><a class="btn" href="#/onboarding">取消</a><button class="btn btn-primary" type="submit">提交申请</button></div></form>';
      ctx.show(heading('新建入职申请','提交后由其他人事或管理员审批。',link('/onboarding','返回申请列表'))+'<section class="card"><div class="card-body">'+formHtml+'</div></section>');
      const form=ctx.page.querySelector('#hire-form'),department=form.elements.departmentId,position=form.elements.positionId;
      form.elements.startDate.max=localDate();
      const update=()=>{const available=result[1].items.filter(item=>item.departmentId===department.value);position.innerHTML='<option value="">'+(available.length?'请选择岗位':'该部门暂无岗位')+'</option>'+available.map(item=>'<option value="'+e(item.id)+'">'+e(item.name)+'</option>').join('');};
      department.addEventListener('change',update);update();
      bindForm(form,async data=>{await api('/onboarding-requests',{method:'POST',body:{employeeNumber:data.get('employeeNumber').trim(),displayName:data.get('displayName').trim(),departmentId:data.get('departmentId'),positionId:data.get('positionId'),startDate:data.get('startDate')}});if(!active(ctx))return;toast('入职申请已提交');ctx.go('/onboarding');});return;
    }
    const result=await api('/onboarding-requests');if(!active(ctx))return;
    ctx.show(heading('入职申请','查看申请状态并处理待审批事项。',link('/onboarding/new','新建申请','btn btn-primary'))+'<div id="list-region"></div>');
    mountTable({title:'入职申请',columns:['员工','部门 / 岗位','申请时间','状态','操作'],rows:result.items.map(item=>({...item,search:[item.employeeNumber,item.displayName,item.departmentName,item.positionName,item.createdByName].join(' ')})),search:'姓名、工号或部门',statuses:statusOptions,row:item=>cells(['<strong>'+e(item.displayName)+'</strong><div class="muted small">'+e(item.employeeNumber)+'</div>',e(item.departmentName||'—')+' / '+e(item.positionName||'—'),e(dateTime(item.createdAt)),badge(item.status),link('/onboarding/'+item.id,'查看')])});
    const initialStatus=new URLSearchParams(location.hash.split('?')[1]||'').get('status'),statusControl=ctx.page.querySelector('#list-status');
    if(statusControl&&statusOptions.some(option=>option[0]===initialStatus)){statusControl.value=initialStatus;statusControl.dispatchEvent(new Event('change',{bubbles:true}));}
  } catch(error) {if(active(ctx))ctx.show(heading(id==='new'?'新建入职申请':'入职申请','')+errorBlock(error));}
}

async function employees(ctx,parts) {
  try {
    const id=parts[1];
    if(id) {
      const result=await Promise.all([api('/employees/'+encodeURIComponent(id)),api('/employees/'+encodeURIComponent(id)+'/learning-records'),api('/employees/'+encodeURIComponent(id)+'/employment-history')]);if(!active(ctx))return;
      const employee=result[0],records=result[1];
      const accountAction=employee.accountLinked?'<span class="muted">账号已关联</span>':employee.employmentStatus==='active'?button('create-account','创建关联账号','btn btn-primary'):'';
      const action=accountAction+(employee.employmentStatus==='active'?['probation','transfer','departure'].map(type=>link('personnel/new?employeeId='+encodeURIComponent(id)+'&type='+type,({probation:'发起转正',transfer:'发起异动',departure:'发起离职'})[type])).join(''):'');
      const info=[['姓名',e(employee.displayName)],['工号',e(employee.employeeNumber)],['部门',person(employee.departmentName)],['岗位',person(employee.positionName)],['状态',badge(employee.employmentStatus)],['入职日期',e(employee.startDate)],['登录账号',person(employee.username)]];
      const rows=records.items.length?records.items.map(row=>'<tr>'+cells([e(row.title||row.documentId),e(String(row.version)),e(dateTime(row.acknowledgedAt))])+'</tr>').join(''):'<tr><td colspan="3">'+empty('暂无阅读确认记录')+'</td></tr>';
      const statusLabel=employee.employmentStatus==='active'?'在职':'已离职';
      ctx.show(heading('员工档案',employee.employeeNumber+' · '+statusLabel,link('/employees','返回员工列表')+action)+'<section class="card"><div class="card-header"><h2>基本信息</h2></div><div class="card-body">'+descriptionList(info)+'</div></section><section class="card"><div class="card-header"><h2>知识阅读记录</h2></div><div class="table-wrap"><table><thead><tr><th scope="col">文档</th><th scope="col">版本</th><th scope="col">确认时间</th></tr></thead><tbody>'+rows+'</tbody></table></div></section>');
      const history=result[2];
      const historyRows=history.items.map(item=>'<li><p><strong>'+e(({onboarding:'入职基线',probation:'转正',transfer:'部门 / 岗位异动',departure:'离职'})[item.type]||item.type)+'</strong> · '+e(item.effectiveDate)+'</p><p>'+e(item.after.departmentName||'—')+' / '+e(item.after.positionName||'—')+' · '+e(item.after.employmentStatus==='active'?'在职':'已离职')+(item.after.probationStatus==='regular'?' · 已转正':'')+'</p><p class="muted small">'+(item.appliedAt?'处理于 '+e(dateTime(item.appliedAt)):'来源于已有档案，未补造审批时间')+(item.actorName?' · '+e(item.actorName):'')+'</p></li>').join('');
      ctx.page.insertAdjacentHTML('beforeend','<section class="card"><div class="card-header"><h2>任职与异动历史</h2></div><div class="card-body"><ol class="timeline">'+historyRows+'</ol></div></section>');
      ctx.page.querySelector('[data-action="create-account"]')?.addEventListener('click',()=>createAccount(ctx,employee));return;
    }
    const result=await api('/employees');if(!active(ctx))return;
    ctx.show(heading('员工档案','查看员工档案、在职状态与账号关联情况。')+'<div id="list-region"></div>');
    mountTable({title:'员工档案',columns:['员工','部门 / 岗位','入职日期','账号','状态','操作'],rows:result.items.map(item=>({...item,search:[item.employeeNumber,item.displayName,item.departmentName,item.positionName,item.username].join(' ')})),search:'姓名、工号、部门或账号',row:item=>cells(['<strong>'+e(item.displayName)+'</strong><div class="muted small">'+e(item.employeeNumber)+'</div>',e(item.departmentName||'—')+' / '+e(item.positionName||'—'),e(item.startDate),item.accountLinked?e(item.username):badge('neutral','未关联'),badge(item.employmentStatus),link('/employees/'+item.id,'查看')])});
  } catch(error) {if(active(ctx))ctx.show(heading('员工档案','')+errorBlock(error));}
}

async function organization(ctx) {
  try {
    const result=await Promise.all([api('/departments'),api('/positions')]);if(!active(ctx))return;
    const depts=result[0].items,positions=result[1].items,byId=new Map(depts.map(item=>[item.id,item.name]));
    const departmentRows=depts.length?depts.map(item=>'<tr>'+cells([e(item.name),badge(item.active?'active':'neutral',item.active?'启用':'停用')])+'</tr>').join(''):'<tr><td colspan="2">'+empty('暂无部门')+'</td></tr>';
    const positionRows=positions.length?positions.map(item=>'<tr>'+cells([e(item.name),e(byId.get(item.departmentId)||'—')])+'</tr>').join(''):'<tr><td colspan="2">'+empty('暂无岗位')+'</td></tr>';
    const actions=button('add-department','新增部门','btn btn-primary')+button('add-position','新增岗位');
    ctx.show(heading('部门与岗位','维护组织架构基础信息。',actions)+'<section class="card"><div class="card-header"><h2>部门</h2></div><div class="table-wrap"><table><thead><tr><th scope="col">部门名称</th><th scope="col">状态</th></tr></thead><tbody>'+departmentRows+'</tbody></table></div></section><section class="card"><div class="card-header"><h2>岗位</h2></div><div class="table-wrap"><table><thead><tr><th scope="col">岗位名称</th><th scope="col">所属部门</th></tr></thead><tbody>'+positionRows+'</tbody></table></div></section>');
    ctx.page.querySelector('[data-action="add-department"]').onclick=()=>organizationForm(ctx,false,depts);ctx.page.querySelector('[data-action="add-position"]').onclick=()=>organizationForm(ctx,true,depts);
  } catch(error) {if(active(ctx))ctx.show(heading('部门与岗位','')+errorBlock(error));}
}

function organizationForm(ctx,isPosition,departments) {
  if(!active(ctx))return;
  const options=departments.filter(item=>item.active).map(item=>({id:item.id,name:item.name}));if(isPosition&&!options.length){toast('请先创建启用状态的部门');return;}
  const content='<form id="organization-form">'+formError()+input('name',isPosition?'岗位名称':'部门名称',{max:100})+(isPosition?select('departmentId','所属部门',options):'')+'<div class="dialog-actions"><button class="btn" type="button" data-close>取消</button><button class="btn btn-primary" type="submit">保存</button></div></form>';
  modal(isPosition?'新增岗位':'新增部门',content,(dialog,close)=>{
    const form=dialog.querySelector('#organization-form');
    dialog.querySelector('[data-close]').onclick=close;form.querySelector('[data-close]').onclick=close;
    bindForm(form,async data=>{
      await api(isPosition?'/positions':'/departments',{method:'POST',body:{name:data.get('name').trim(),...(isPosition?{departmentId:data.get('departmentId')}:{})}});
      if(!active(ctx)||!dialog.open||dialog.querySelector('#organization-form')!==form)return;
      close();toast(isPosition?'岗位已创建':'部门已创建');await ctx.refresh();
    });
  });
}

export async function renderHR(ctx,parts) {
  if(parts[0]==='onboarding'){await onboarding(ctx,parts);return true;}
  if(parts[0]==='employees'){await employees(ctx,parts);return true;}
  if(parts[0]==='organization'&&parts.length===1){await organization(ctx);return true;}
  return false;
}
