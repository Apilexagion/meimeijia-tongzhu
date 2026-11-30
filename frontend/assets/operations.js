import {api} from './api.js';
import {badge,bindForm,e,empty,formError,heading,input,select,toast} from './ui.js';

const active=ctx=>!ctx.active||ctx.active();
const table=(headers,rows)=>'<div class="table-wrap" tabindex="0"><table><thead><tr>'+headers.map(value=>'<th scope="col">'+e(value)+'</th>').join('')+'</tr></thead><tbody>'+rows+'</tbody></table></div>';
const cells=values=>'<tr>'+values.map(value=>'<td>'+value+'</td>').join('')+'</tr>';
const contractState=item=>item.status==='renewed'?badge('neutral','已续签'):item.daysRemaining===null?badge('active','无固定期限'):item.daysRemaining<0?badge('warning','已到期'):item.daysRemaining<=30?badge('warning','30 天内到期'):badge('active','有效');
const contractRows=items=>items.map(item=>cells([e(item.displayName)+'<div class="muted small">'+e(item.employeeNumber)+'</div>',e(item.contractNumber),e(item.startDate)+' 至 '+e(item.endDate||'无固定期限'),contractState(item),item.status==='active'?'<a class="btn btn-small" href="#contracts/renew/'+encodeURIComponent(item.id)+'">续签登记</a>':'—'])).join('');

async function contracts(ctx,parts){
  const result=await api('/contracts');if(!active(ctx))return;
  if(parts[1]==='new'||parts[1]==='renew'){
    const previous=parts[1]==='renew'?result.items.find(item=>item.id===parts[2]):null;
    if(parts[1]==='renew'&&!previous)throw new Error('原合同不存在');
    const employees=await api('/employees');if(!active(ctx))return;
    const available=employees.items.filter(item=>item.employmentStatus!=='departed');
    const employeeField=previous?'<p>续签员工：'+e(previous.displayName)+' · '+e(previous.employeeNumber)+'</p><input type="hidden" name="employeeId" value="'+e(previous.employeeId)+'">':select('employeeId','员工',available.map(item=>({id:item.id,name:item.displayName+' · '+item.employeeNumber})));
    ctx.show(heading(previous?'合同续签登记':'登记合同元数据','仅登记编号、期限和签署日期；不录入证件、薪资或合同正文。','<a class="btn" href="#contracts">返回台账</a>')+'<section class="card"><div class="card-body"><form id="contract-form"><div class="form-grid">'+employeeField+input('contractNumber','合同编号',{max:80})+select('contractType','期限类型',[{id:'fixed',name:'固定期限'},{id:'open_ended',name:'无固定期限'}],'fixed')+input('startDate','开始日期',{type:'date'})+input('endDate','到期日期',{type:'date'})+input('signedDate','签署日期',{type:'date',required:false})+'</div><p class="field-help">无固定期限合同时留空到期日期。续签开始日期须晚于原合同结束日期。</p>'+formError()+'<div class="form-actions"><button class="btn btn-primary" type="submit">'+(previous?'确认续签登记':'保存登记')+'</button></div></form></div></section>');
    const form=ctx.page.querySelector('#contract-form');
    const sync=()=>{const fixed=form.elements.contractType.value==='fixed';form.elements.endDate.required=fixed;form.elements.endDate.disabled=!fixed;if(!fixed)form.elements.endDate.value='';};form.elements.contractType.addEventListener('change',sync);sync();
    bindForm(form,async data=>{
      await api(previous?'/contracts/'+encodeURIComponent(previous.id)+'/renewals':'/contracts',{method:'POST',body:{employeeId:data.get('employeeId'),contractNumber:data.get('contractNumber'),contractType:data.get('contractType'),startDate:data.get('startDate'),endDate:data.get('endDate')||null,signedDate:data.get('signedDate')||null}});
      if(!active(ctx))return;toast(previous?'续签已登记':'合同元数据已登记');ctx.go('contracts');
    });return;
  }
  const reminders=await api('/contracts/reminders?days=30');if(!active(ctx))return;
  ctx.show(heading('合同元数据台账','维护合同期限与续签历史；到期提醒仅为管理提示。','<a class="btn btn-primary" href="#contracts/new">登记合同</a>')+'<section class="card"><div class="card-header"><h2>到期提醒</h2><span class="muted small">截至 '+e(reminders.asOf)+'，含已过期及未来 30 天</span></div>'+(reminders.items.length?table(['员工','合同编号','期限','状态','操作'],contractRows(reminders.items)):empty('暂无到期提醒'))+'</section><section class="card"><div class="card-header"><h2>全部合同与续签</h2></div>'+(result.items.length?table(['员工','合同编号','期限','状态','操作'],contractRows(result.items)):empty('尚未登记合同','先为已有员工登记合同元数据。'))+'</section>');
}

async function dataTools(ctx){
  const [departments,positions]=await Promise.all([api('/departments'),api('/positions')]);if(!active(ctx))return;
  ctx.show(heading('员工数据工具','CSV 确认仅创建待他人审批的入职申请；不会直接创建员工档案。')+'<section class="card"><div class="card-header"><h2>模板与安全字段导出</h2></div><div class="card-body stack"><div class="inline"><a class="btn" href="/api/v1/data/employees/template" download>下载导入模板</a><a class="btn" href="/api/v1/data/employees/export" download>导出员工安全字段</a></div><p class="muted">导出仅含工号、姓名、部门岗位、入职日期和在职状态；已防护电子表格公式前缀，并记录导出审计。请按公司数据管理要求保管下载文件。</p></div></section><section class="card"><div class="card-header"><h2>预览员工导入</h2></div><div class="card-body stack"><p class="field-help">UTF-8 CSV，最多 500 行、256 KB；表头顺序必须为 employeeNumber,displayName,departmentId,positionId,startDate。部门和岗位使用系统 ID，日期为 YYYY-MM-DD。编辑后须重新预览。</p><form id="import-form" class="stack"><div class="field"><label for="csvFile">读取 CSV 文件（可选）</label><input id="csvFile" type="file" accept=".csv,text/csv"></div><div class="field"><label for="csvText">CSV 内容</label><textarea id="csvText" name="csvText" maxlength="256000" rows="10" required></textarea></div>'+formError()+'<div class="form-actions"><button class="btn btn-primary" type="submit">校验并预览</button></div></form><div id="preview-result" aria-live="polite"></div></div></section>');
  const form=ctx.page.querySelector('#import-form'),region=ctx.page.querySelector('#preview-result'),source=form.elements.csvText;let previewId=null;
  // Long CSV headers and ID tables must scroll/wrap within a single grid track.
  ctx.page.querySelectorAll('.stack').forEach(el=>{el.style.gridTemplateColumns='minmax(0, 1fr)';});
  ctx.page.querySelectorAll('.field-help').forEach(el=>{el.style.overflowWrap='anywhere';});
  region.style.minWidth='0';
  const reference=document.createElement('details');reference.innerHTML='<summary>查看部门与岗位 ID 对照</summary>'+table(['部门','部门 ID'],departments.items.map(item=>cells([e(item.name),e(item.id)])).join(''))+table(['岗位','岗位 ID','所属部门 ID'],positions.items.map(item=>cells([e(item.name),e(item.id),e(item.departmentId)])).join(''));form.before(reference);
  reference.style.minWidth='0';
  const invalidate=()=>{previewId=null;region.innerHTML='';};source.addEventListener('input',invalidate);
  const picker=ctx.page.querySelector('#csvFile');picker.addEventListener('change',async()=>{
    const file=picker.files[0];if(!file)return;if(file.size>256000){toast('CSV 文件超过 256 KB');return;}
    try{const text=await file.text();if(!active(ctx))return;source.value=text;invalidate();}catch{if(active(ctx))toast('无法读取 CSV 文件');}
  });
  bindForm(form,async data=>{
    previewId=null;const submitted=String(data.get('csvText'));const result=await api('/data/employees/import-preview',{method:'POST',body:{csvText:submitted}});if(!active(ctx)||source.value!==submitted)return;
    previewId=result.previewId;const rows=result.rows.map((row,index)=>cells([e(index+2),e(row.employeeNumber),e(row.displayName),e(row.departmentId),e(row.positionId),e(row.startDate)])).join('');
    const errors=result.errors.map(error=>'<li>第 '+e(error.line)+' 行：'+e(error.messages.join('；'))+'</li>').join('');
    region.innerHTML='<h3>预览 '+e(result.rows.length)+' 行</h3>'+(errors?'<div class="alert error" role="alert"><ul>'+errors+'</ul></div>':'<p class="alert info">校验通过。确认后将产生待审批申请，仍需另一人审批。预览 30 分钟内有效。</p>')+table(['行','工号','姓名','部门 ID','岗位 ID','入职日期'],rows)+(result.canConfirm?'<form id="confirm-import-form">'+formError()+'<div class="form-actions"><button class="btn btn-primary" type="submit">确认生成待审批入职申请</button></div></form>':'');
    const confirm=region.querySelector('#confirm-import-form');if(confirm)bindForm(confirm,async()=>{
      if(!previewId)throw new Error('内容已修改，请重新预览');
      const done=await api('/data/employees/import-confirm',{method:'POST',body:{previewId}});if(!active(ctx))return;previewId=null;toast('已生成 '+done.count+' 条待审批申请');ctx.go('onboarding');
    });
  });
}

async function audit(ctx){
  ctx.show(heading('审计记录','按操作、资源类型、操作者 ID 和日期筛选，最多显示最近 500 条。日期使用 UTC。')+'<section class="card"><div class="card-body"><form id="audit-filter"><div class="form-grid">'+input('action','操作名',{required:false,max:80})+input('kind','资源类型',{required:false,max:50})+input('actor_id','操作者 ID',{required:false,max:32})+input('from_date','开始日期（UTC）',{required:false,type:'date'})+input('to_date','结束日期（UTC）',{required:false,type:'date'})+'</div>'+formError()+'<div class="form-actions"><button class="btn" type="submit">筛选记录</button></div></form></div><div id="audit-result" aria-live="polite"></div></section>');
  const form=ctx.page.querySelector('#audit-filter'),region=ctx.page.querySelector('#audit-result');let generation=0;
  const load=async data=>{const run=++generation;const params=new URLSearchParams({limit:'500'});if(data)for(const [key,value]of data.entries())if(value)params.set(key,value);const result=await api('/operations/audit-events?'+params);if(!active(ctx)||run!==generation)return;region.innerHTML=result.items.length?table(['时间（UTC）','操作者 ID','操作','资源','摘要'],result.items.map(item=>cells([e(item.createdAt),e(item.actorId||'系统'),e(item.action),e(item.resourceType)+'<div class="muted small">'+e(item.resourceId)+'</div>','<code>'+e(JSON.stringify(item.details))+'</code>'])).join('')):empty('没有匹配的审计记录');};
  bindForm(form,load);await load();
}

export async function renderOperations(ctx,parts){
  if(!['contracts','data-tools','audit'].includes(parts[0]))return false;
  if(!active(ctx))return true;
  if(!['admin','hr'].includes(ctx.user?.role)){ctx.show(heading('需要人事管理权限','当前账号不能访问此管理页面。'));return true;}
  try{if(parts[0]==='contracts')await contracts(ctx,parts);else if(parts[0]==='data-tools')await dataTools(ctx);else await audit(ctx);}
  catch(error){if(active(ctx))ctx.show(heading('暂时无法加载运营工具','请稍后重试。')+'<div class="alert error" role="alert">'+e(error.message)+'</div>');}
  return true;
}
