import { api } from './api.js';
import { bindForm, dateTime, e, empty, formError, heading, modal, toast } from './ui.js';
const live = ctx => typeof ctx.active !== 'function' || ctx.active();
const query = values => new URLSearchParams(Object.entries(values).filter(([,v]) => v !== '' && v != null && v !== false)).toString();
const pathFor = doc => `knowledge/${encodeURIComponent(doc.spaceId)}/${encodeURIComponent(doc.id)}`;
const input = (name,label,value='',type='text') => `<div class="field"><label for="${name}">${label}</label><input id="${name}" name="${name}" type="${type}" value="${e(value)}"></div>`;

export function searchPanel(spaceId='') {
  return `<section class="card"><div class="card-header"><h2>检索已发布知识</h2></div><div class="card-body"><form id="knowledge-search-form"><input type="hidden" name="spaceId" value="${e(spaceId)}"><div class="form-grid">${input('q','标题或正文','','search')}${input('tag','标签（精确匹配）')}<div class="inline"><label class="check-label"><input name="favorites" type="checkbox" value="true">仅我的收藏</label><label class="check-label"><input name="reviewDue" type="checkbox" value="true">已到复核日期</label></div></div><div class="form-actions"><button class="btn btn-primary" type="submit">搜索</button></div></form><p class="field-help">只检索有权阅读的最新发布版本，不含草稿与归档内容；最多展示 200 条。</p></div></section>`;
}
export function bindSearch(ctx) {
  ctx.page.querySelector('#knowledge-search-form')?.addEventListener('submit',event=>{event.preventDefault();ctx.go('knowledge/search?'+query(Object.fromEntries(new FormData(event.currentTarget))));});
}
export async function renderSearch(ctx) {
  const params=new URLSearchParams(location.hash.split('?')[1]||'');
  const result=await api('/knowledge/search?'+params);if(!live(ctx))return;
  const rows=result.items.map(doc=>`<article class="task-row"><div class="task-main"><a href="#${e(pathFor(doc))}?published=true"><strong>${e(doc.title)}</strong></a><span class="muted small">${e(doc.spaceName)} · v${e(doc.version)}${doc.favorite?' · 已收藏':''}</span><p>${e(doc.snippet)}</p><div class="inline">${doc.tags.map(tag=>`<span class="badge neutral">${e(tag)}</span>`).join('')}${doc.reviewOverdue?'<span class="badge warning">待复核</span>':''}</div></div></article>`).join('');
  ctx.show(heading('知识检索',`共 ${result.total} 条匹配的已发布文档。`,'<a class="btn" href="#knowledge">返回知识中心</a>')+searchPanel(params.get('spaceId')||'')+`<section class="card"><div class="card-body">${rows||empty('没有匹配的已发布内容','请调整关键词、标签或收藏条件。')}</div></section>`);
  const form=ctx.page.querySelector('#knowledge-search-form');
  for(const key of ['q','tag'])form.elements.namedItem(key).value=params.get(key)||'';
  for(const key of ['favorites','reviewDue'])form.elements.namedItem(key).checked=params.get(key)==='true';
  bindSearch(ctx);
}
function ordered(folders){
  const result=[],seen=new Set();
  function walk(parent,depth){for(const item of folders.filter(item=>(item.parentId||null)===parent)){if(seen.has(item.id))continue;seen.add(item.id);result.push({...item,depth});walk(item.id,depth+1);}}
  walk(null,0);return result;
}
const options=(folders,selected='')=>'<option value="">根目录</option>'+ordered(folders).map(item=>`<option value="${e(item.id)}" ${item.id===selected?'selected':''}>${e('　'.repeat(Math.min(item.depth,8))+item.name)}</option>`).join('');
export function spaceTools(space,folders){
  const tree=ordered(folders).map(item=>`<li><a href="#knowledge/search?${e(query({spaceId:space.id,folderId:item.id}))}">${e('　'.repeat(Math.min(item.depth,8))+item.name)}</a></li>`).join('');
  const form=space.canEdit?`<form id="folder-form"><div class="form-grid"><div class="field"><label for="folderId">操作目录</label><select id="folderId" name="folderId"><option value="">新建目录</option>${ordered(folders).map(item=>`<option value="${e(item.id)}">${e(item.name)}</option>`).join('')}</select></div>${input('name','目录名称')}<div class="field"><label for="parentId">上级目录</label><select id="parentId" name="parentId">${options(folders)}</select></div></div>${formError()}<div class="form-actions"><button class="btn" type="submit" name="intent" value="delete" formnovalidate>删除空目录</button><button class="btn btn-primary" type="submit">保存目录</button></div></form>`:'';
  return searchPanel(space.id)+`<section class="card"><div class="card-header"><h2>知识目录</h2></div><div class="card-body stack">${tree?`<ul>${tree}</ul>`:'<p class="muted">尚未建立目录。</p>'}${form}</div></section>`;
}
export function bindSpaceTools(ctx,space,folders){
  bindSearch(ctx);const form=ctx.page.querySelector('#folder-form');if(!form)return;
  form.elements.folderId.addEventListener('change',()=>{const item=folders.find(item=>item.id===form.elements.folderId.value);form.elements.name.value=item?.name||'';form.elements.parentId.value=item?.parentId||'';});
  bindForm(form,async(data,event)=>{const id=data.get('folderId');if(event.submitter?.value==='delete'){if(!id)throw new Error('请先选择目录。');await api('/knowledge/folders/'+id,{method:'DELETE'});}else await api(id?'/knowledge/folders/'+id:'/knowledge/spaces/'+space.id+'/folders',{method:id?'PATCH':'POST',body:{name:String(data.get('name')).trim(),parentId:data.get('parentId')||null}});if(!live(ctx))return;toast('目录已更新');await ctx.refresh();});
}

export async function documentExtras(ctx,doc,space,publishedOnly){
  const version=doc.contentVersion??doc.currentVersion??doc.version;
  const [meta,history,files,directory]=await Promise.all([api(`/knowledge/documents/${doc.id}/metadata`),api(`/knowledge/documents/${doc.id}/versions`),api(`/knowledge/documents/${doc.id}/attachments${publishedOnly?'?version='+version:''}`),api(`/knowledge/spaces/${space.id}/folders`)]);if(!live(ctx))return '';
  const canEdit=!publishedOnly&&doc.canEdit&&!meta.archived,canReview=!publishedOnly&&meta.canReview;
  const tags=publishedOnly?doc.tags||[]:meta.tags||[];
  const metadata=canEdit?`<form id="metadata-form"><div class="form-grid"><div class="field"><label for="document-folder">所属目录</label><select id="document-folder" name="folderId">${options(directory.items,meta.folderId)}</select></div>${input('tags','标签（逗号分隔，最多20个）',tags.join(', '))}${input('reviewDue','复核日期',meta.reviewDue||'','date')}</div>${formError()}<div class="form-actions"><button class="btn" type="submit">保存目录与标签</button></div></form>`:`<div class="inline">${tags.map(tag=>`<span class="badge neutral">${e(tag)}</span>`).join('')||'<span class="muted">无标签</span>'}</div>`;
  const attachments=files.items.map(file=>`<div class="task-row"><div class="task-main"><a href="/api/v1/knowledge/attachments/${e(file.id)}${files.version!=null?'?version='+files.version:''}" download>${e(file.filename)}</a><span class="muted small">${Math.ceil(file.size/1024)} KB · ${e(file.mediaType)}</span></div>${canEdit?`<button class="btn btn-small" type="button" data-remove-attachment="${e(file.id)}">从草稿移除</button>`:''}</div>`).join('');
  const upload=canEdit?`<form id="attachment-form"><div class="field"><label for="attachment-file">添加附件</label><input id="attachment-file" name="file" type="file" accept=".pdf,.png,.jpg,.jpeg,.txt" required><p class="field-help">PDF、PNG、JPEG、UTF-8 TXT，单个最多10 MB。附件变更产生草稿，重新发布后读者才可见；请先保存正文。</p></div>${formError()}<div class="form-actions"><button class="btn" type="submit">上传至草稿</button></div></form>`:'';
  const rows=history.items.map(item=>`<tr><td><a href="#${e(pathFor(doc))}?version=${item.version}">v${item.version}</a></td><td>${e(item.title)}</td><td>${e(dateTime(item.publishedAt))}</td><td>${canEdit?`<button class="btn btn-small" type="button" data-rollback-version="${item.version}">恢复为草稿</button>`:''}</td></tr>`).join('');
  const versionOptions=items=>items.map(item=>`<option value="${item.version}">v${item.version}</option>`).join('');
  const compare=history.items.length>1?`<form id="version-compare-form"><div class="form-grid"><div class="field"><label for="fromVersion">原版本</label><select id="fromVersion" name="fromVersion">${versionOptions([...history.items].reverse())}</select></div><div class="field"><label for="toVersion">目标版本</label><select id="toVersion" name="toVersion">${versionOptions(history.items)}</select></div></div>${formError()}<div class="form-actions"><button class="btn" type="submit">比较已发布版本</button></div></form><pre class="alert" id="version-diff" hidden style="white-space:pre-wrap;max-height:480px;overflow:auto"></pre>`:'';
  const commentForm=(id,label,button)=>`<form id="${id}"><div class="field"><label for="${id}-comment">${label}</label><textarea id="${id}-comment" name="comment" maxlength="2000" required></textarea></div>${formError()}<div class="form-actions"><button class="btn" type="submit">${button}</button></div></form>`;
  const returned=canReview&&!meta.archived&&doc.status==='in_review'?commentForm('return-review-form','审核退回意见','退回编辑'):'';
  const archived=canReview?commentForm('archive-form',meta.archived?'恢复意见':'归档意见',meta.archived?'恢复文档':'归档文档'):'';
  const review=canReview&&!meta.archived&&history.items.length?`<form id="review-check-form"><div class="form-grid">${input('nextReview','下次复核日期（可留空）','','date')}${input('reviewComment','复核意见')}</div>${formError()}<div class="form-actions"><button class="btn" type="submit">确认内容已复核</button></div></form>`:'';
  const names={returned:'审核退回',rollback:'回滚为草稿',archived:'归档',restored:'恢复',reviewed:'内容复核'};
  const events=meta.events.map(item=>`<li><p><strong>${e(names[item.action]||item.action)}</strong> · ${e(item.actorName)} · ${e(dateTime(item.at))}</p><p>${e(item.comment)}</p></li>`).join('');
  return `<section class="card"><div class="card-header"><h2>目录、标签与复核</h2>${history.items.length?`<button class="btn btn-small" type="button" data-toggle-favorite="${meta.favorite}">${meta.favorite?'取消收藏':'收藏文档'}</button>`:''}</div><div class="card-body stack">${meta.archived?'<div class="alert warning">文档已归档，普通读者不可访问正文、学习或附件。</div>':''}<p class="small muted">复核日期：${e(meta.reviewDue||'未设置')} · 上次复核：${e(meta.reviewedAt?dateTime(meta.reviewedAt):'未记录')}${meta.reviewOverdue?' · 已到复核日期':''}</p>${metadata}${review}</div></section><section class="card"><div class="card-header"><h2>受控附件</h2><span class="muted small">${files.version!=null?'发布版本 v'+files.version:'当前草稿附件'}</span></div><div class="card-body stack">${attachments||'<p class="muted">当前版本没有附件。</p>'}${upload}</div></section><section class="card"><div class="card-header"><h2>发布历史</h2></div>${rows?`<div class="table-wrap" tabindex="0" aria-label="发布历史，小屏可左右滚动"><table><thead><tr><th>版本</th><th>标题</th><th>发布时间</th><th>操作</th></tr></thead><tbody>${rows}</tbody></table></div>`:''}<div class="card-body stack">${compare}<p class="field-help">恢复历史版本生成新草稿并重新审核，不改写原版本和阅读确认。</p></div></section>${returned||archived||events?`<section class="card"><div class="card-header"><h2>审核与归档记录</h2></div><div class="card-body stack">${returned}${archived}${events?`<ul class="timeline">${events}</ul>`:''}</div></section>`:''}`;
}

export function bindDocumentExtras(ctx,doc,space,publishedOnly){
  const path=`/knowledge/documents/${encodeURIComponent(doc.id)}`;
  const protect=()=>{const form=ctx.page.querySelector('#edit-document-form');if(form&&(form.elements.title.value!==doc.title||form.elements.markdown.value!==doc.markdown||form.elements.requiresAcknowledgement.checked!==doc.requiresAcknowledgement))throw new Error('正文有未保存修改，请先保存草稿。');};
  const run=async(work,message)=>{protect();await work();if(!live(ctx))return;toast(message);await ctx.refresh();};
  const form=(id,handler)=>{const el=ctx.page.querySelector(id);if(el)bindForm(el,handler);};
  form('#metadata-form',async data=>run(()=>api(path+'/metadata',{method:'PATCH',body:{folderId:data.get('folderId')||null,tags:String(data.get('tags')||'').split(/[,，]/).map(t=>t.trim()).filter(Boolean),reviewDue:data.get('reviewDue')||null,expectedRevision:doc.revision}}),'元数据已保存为待审核修改'));
  form('#attachment-form',async data=>{
    protect();const file=data.get('file');if(!file?.size||file.size>10*1024*1024)throw new Error('请选择非空且不超过10 MB的附件。');
    const session=await api('/auth/me');if(!live(ctx))return;
    const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),30000);
    try{const response=await fetch('/api/v1'+path+'/attachments?'+query({filename:file.name,expectedRevision:doc.revision}),{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/octet-stream','X-CSRF-Token':session.csrfToken},body:file,signal:controller.signal});const result=await response.json();if(!response.ok)throw new Error(typeof result.detail==='string'?result.detail:'上传失败，请检查附件格式。');if(!live(ctx))return;toast('附件已加入草稿，请重新提交审核');await ctx.refresh();}finally{clearTimeout(timer);}
  });
  for(const button of ctx.page.querySelectorAll('[data-remove-attachment]'))button.addEventListener('click',async()=>{button.disabled=true;try{await run(()=>api('/knowledge/attachments/'+button.dataset.removeAttachment+'?'+query({expectedRevision:doc.revision}),{method:'DELETE'}),'已从草稿移除，发布版本原附件仍保留');}catch(error){if(live(ctx)){toast(error.message);button.disabled=false;}}});
  const favorite=ctx.page.querySelector('[data-toggle-favorite]');favorite?.addEventListener('click',async()=>{favorite.disabled=true;try{const remove=favorite.dataset.toggleFavorite==='true';await api(path+'/favorite',{method:remove?'DELETE':'POST'});if(!live(ctx))return;favorite.dataset.toggleFavorite=remove?'false':'true';favorite.textContent=remove?'收藏文档':'取消收藏';favorite.disabled=false;}catch(error){if(live(ctx)){toast(error.message);favorite.disabled=false;}}});
  form('#version-compare-form',async data=>{const result=await api(path+'/compare?'+query({fromVersion:data.get('fromVersion'),toVersion:data.get('toVersion')}));if(!live(ctx))return;const box=ctx.page.querySelector('#version-diff');box.hidden=false;box.textContent=(result.diff||'两个版本标题与正文无差异。')+'\n\n原版标签：'+result.fromMetadata.tags.join('、')+'\n目标标签：'+result.toMetadata.tags.join('、');});
  for(const button of ctx.page.querySelectorAll('[data-rollback-version]'))button.addEventListener('click',()=>{try{protect();}catch(error){toast(error.message);return;}const version=Number(button.dataset.rollbackVersion);modal('恢复 v'+version+' 为草稿',`<p class="muted">当前草稿将替换为该版本的正文、目录、标签和附件，之后仍需重新审核。</p><form id="rollback-form"><div class="field"><label for="rollback-comment">恢复原因</label><textarea id="rollback-comment" name="comment" maxlength="2000" required></textarea></div>${formError()}<div class="dialog-actions"><button class="btn btn-primary" type="submit">确认恢复为草稿</button></div></form>`,(dialog,close)=>bindForm(dialog.querySelector('#rollback-form'),async data=>{await api(path+'/rollback',{method:'POST',body:{version,comment:data.get('comment'),expectedRevision:doc.revision}});if(!live(ctx))return;close();toast('历史版本已恢复为草稿');await ctx.refresh();}));});
  form('#return-review-form',async data=>run(()=>api(path+'/return-review',{method:'POST',body:{comment:data.get('comment')}}),'已退回编辑并保存意见'));
  form('#archive-form',async data=>run(()=>api(path+'/archive',{method:'POST',body:{archived:!doc.archived,comment:data.get('comment')}}),doc.archived?'文档已恢复':'文档已归档'));
  form('#review-check-form',async data=>run(()=>api(path+'/review-check',{method:'POST',body:{comment:data.get('reviewComment'),reviewDue:data.get('nextReview')||null}}),'已记录本次复核'));
}
