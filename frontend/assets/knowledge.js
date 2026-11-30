import { api } from './api.js';
import { badge, bindForm, button, e, empty, formError, heading, markdown, roles, toast } from './ui.js';
import { bindDocumentExtras, bindSearch, bindSpaceTools, documentExtras, renderSearch, searchPanel, spaceTools } from './knowledge-extra.js';

const roleOptions = Object.entries(roles);
const stateNames = { draft: '草稿', in_review: '待审核', published: '已发布' };
const base = 'knowledge';

function active(ctx) { return typeof ctx?.active !== 'function' || ctx.active(); }
function roleSelect(name, label, selected, help) {
  const options = roleOptions.map(([key, value]) => `<option value="${e(key)}" ${selected.includes(key) ? 'selected' : ''}>${e(value)}</option>`).join('');
  return `<div class="field"><label for="${name}">${e(label)}</label><select id="${name}" name="${name}" multiple size="${Math.min(6, roleOptions.length)}" required>${options}</select><p class="field-help">${e(help)}</p></div>`;
}
function statusChip(state) { return badge(state, stateNames[state] || state || '未知'); }
function previewControls(markdownText, id = 'markdown') {
  return `<div class="field full"><div class="inline"><label for="${id}">Markdown 正文</label><button class="btn btn-small btn-text" type="button" data-preview-toggle aria-controls="md-preview" aria-pressed="false">预览正文</button></div><textarea id="${id}" name="markdown" maxlength="500000" required>${e(markdownText)}</textarea><div id="md-preview" class="markdown card-body" hidden aria-label="正文预览"></div><p class="field-help">支持标题、列表、引用、代码和安全链接；原始 HTML 会作为文本显示。</p></div>`;
}
function bindPreview(root) {
  const toggle = root.querySelector('[data-preview-toggle]');
  const source = root.querySelector('textarea[name=markdown]');
  const preview = root.querySelector('#md-preview');
  if (!toggle || !source || !preview) return;
  const draw = () => { preview.innerHTML = markdown(source.value); };
  toggle.addEventListener('click', () => {
    const show = preview.hidden;
    if (show) draw();
    preview.hidden = !show;
    source.hidden = show;
    toggle.setAttribute('aria-pressed', String(show));
    toggle.textContent = show ? '编辑正文' : '预览正文';
  });
  source.addEventListener('input', () => { if (!preview.hidden) draw(); });
}
function statusAction(doc, spaceId) {
  if (doc.archived) return '<span class="badge neutral">已归档</span>';
  if (doc.canPublish) return button('publish-document', '发布版本', 'btn btn-small btn-primary', `data-doc-id="${e(doc.id)}" data-space-id="${e(spaceId)}"`);
  if (doc.canSubmit) return button('submit-document', '提交审核', 'btn btn-small', `data-doc-id="${e(doc.id)}" data-space-id="${e(spaceId)}"`);
  return '';
}
function documentRow(doc, space) {
  const spaceId = space.id;
  const canManage = space.canEdit || space.canPublish;
  const version = doc.contentVersion ?? doc.currentVersion ?? doc.version ?? 0;
  const detailPath = `${base}/${encodeURIComponent(spaceId)}/${encodeURIComponent(doc.id)}${canManage ? '' : '?published=true'}`;
  const title = `<a href="#${e(detailPath)}">${e(doc.title)}</a>`;
  return `<tr><td>${title}<div class="field-help">${doc.requiresAcknowledgement ? '需确认阅读' : '普通文档'}</div></td><td>${statusChip(doc.status)}</td><td>${version ? `v${e(version)}` : '尚未发布'}</td><td><div class="inline">${statusAction(doc, spaceId)}<a class="btn btn-small" href="#${e(detailPath)}">${canManage ? '查看详情' : `阅读 v${e(version)}`}</a></div></td></tr>`;
}

async function renderSpaceList(ctx, parts) {
  const result = await api('/knowledge/spaces');
  if (!active(ctx)) return;
  const spaces = result.items || [];
  const canCreate = ctx.user?.role === 'admin';
  const actions = canCreate ? `<button class="btn btn-primary" type="button" data-action="new-space">新建知识空间</button>` : '';
  const rows = spaces.map(space => `<tr><td><a href="#${base}/${e(encodeURIComponent(space.id))}">${e(space.name)}</a></td><td>${e(space.description || '未填写')}</td><td>${space.departmentIds?.length ? e(space.departmentIds.length) + ' 个部门' : '全部部门'}</td><td><div class="inline">${space.canEdit ? '<span class="badge neutral">可编辑</span>' : ''}${space.canPublish ? '<span class="badge info">可审核发布</span>' : ''}<a class="btn btn-small" href="#${base}/${e(encodeURIComponent(space.id))}">打开</a></div></td></tr>`).join('');
  ctx.show(`${heading('知识中心', '按授权范围浏览制度与岗位知识。', actions, '内容管理')}<section class="card"><div class="card-header"><h2>知识空间</h2><span class="muted small">${spaces.length} 个可访问空间</span></div>${spaces.length ? `<div class="table-wrap"><table><thead><tr><th>空间</th><th>说明</th><th>适用范围</th><th>我的权限</th></tr></thead><tbody>${rows}</tbody></table></div>` : empty('当前没有可访问的知识空间', canCreate ? '创建空间并设置阅读、编辑和审核角色后，可开始整理知识。' : '管理员或知识管理员可为你的角色和部门授权知识空间。')}</section>`);
  ctx.page.insertAdjacentHTML('beforeend', searchPanel());
  bindSearch(ctx);
  ctx.page.querySelector('[data-action=new-space]')?.addEventListener('click', () => ctx.go('knowledge/new-space'));
}

async function renderSpace(ctx, parts) {
  const spaceId = parts[1];
  const [spacesResult, docsResult, foldersResult] = await Promise.all([api('/knowledge/spaces'), api(`/knowledge/documents?space_id=${encodeURIComponent(spaceId)}`), api(`/knowledge/spaces/${encodeURIComponent(spaceId)}/folders`)]);
  if (!active(ctx)) return;
  const space = (spacesResult.items || []).find(item => item.id === spaceId);
  if (!space) {
    ctx.show(`${heading('知识空间不可见', '你当前没有该空间的访问权限。', `<a class="btn" href="#knowledge">返回知识中心</a>`, '知识中心')}${empty('无法打开该空间', '空间可能已移除，或当前账号不在授权范围内。')}`);
    return;
  }
  const docs = docsResult.items || [];
  const actions = space.canEdit ? `<a class="btn btn-primary" href="#knowledge/new?spaceId=${e(encodeURIComponent(space.id))}">新建草稿</a>` : '';
  const rows = docs.map(doc => documentRow(doc, space)).join('');
  ctx.show(`${heading(space.name, space.description || '空间文档与发布状态。', actions, '知识空间')}<section class="card"><div class="card-header"><h2>文档</h2><span class="muted small">${docs.length} 篇可见文档</span></div>${docs.length ? `<div class="table-wrap"><table><thead><tr><th>文档</th><th>状态</th><th>版本</th><th>操作</th></tr></thead><tbody>${rows}</tbody></table></div>` : empty('空间中还没有可见文档', space.canEdit ? '新建一篇草稿开始整理知识。' : '发布内容后会显示在这里。', space.canEdit ? `<a class="btn btn-primary" href="#knowledge/new?spaceId=${e(encodeURIComponent(space.id))}">新建草稿</a>` : '')}</section>`);
  bindDocumentActions(ctx, space.id);
  ctx.page.insertAdjacentHTML('beforeend', spaceTools(space, foldersResult.items || []));
  bindSpaceTools(ctx, space, foldersResult.items || []);
}

async function renderNewDocument(ctx, parts) {
  const params = new URLSearchParams(window.location.hash.split('?')[1] || '');
  const spaceId = params.get('spaceId') || '';
  const spacesResult = await api('/knowledge/spaces');
  if (!active(ctx)) return;
  const spaces = (spacesResult.items || []).filter(space => space.canEdit);
  const space = spaces.find(item => item.id === spaceId);
  if (!space) {
    ctx.show(`${heading('新建知识草稿', '仅空间授权编辑者可以新建。', `<a class="btn" href="#${spaceId ? `knowledge/${e(encodeURIComponent(spaceId))}` : 'knowledge'}">返回</a>`, '知识中心')}${empty('当前账号无草稿创建权限', '请选择一个可编辑的知识空间，或联系管理员调整授权。')}`);
    return;
  }
  ctx.show(`${heading('新建知识草稿', '保存后可继续编辑并提交审核。', `<a class="btn" href="#knowledge/${e(encodeURIComponent(spaceId))}">返回空间</a>`, space.name)}<section class="card"><div class="card-body"><form id="document-form"><div class="form-section"><h2>文档内容</h2><div class="form-grid"><div class="field full"><label for="title">文档标题</label><input id="title" name="title" maxlength="200" required></div>${previewControls('')}<div class="field full"><label class="check-label"><input type="checkbox" name="requiresAcknowledgement" value="true">发布后要求员工确认阅读</label><p class="field-help">为该知识空间中适用的在职员工生成学习任务，关联账号后可查看。</p></div></div></div>${formError()}<div class="form-actions"><a class="btn" href="#knowledge/${e(encodeURIComponent(spaceId))}">取消</a><button class="btn btn-primary" type="submit">保存草稿</button></div></form></div></section>`);
  const form = ctx.page.querySelector('#document-form');
  bindPreview(form);
  bindForm(form, async data => {
    const created = await api('/knowledge/documents', { method: 'POST', body: { spaceId, title: String(data.get('title') || '').trim(), markdown: String(data.get('markdown') || ''), requiresAcknowledgement: data.get('requiresAcknowledgement') === 'true' } });
    if (!active(ctx)) return;
    toast('草稿已保存');
    ctx.go(`knowledge/${encodeURIComponent(spaceId)}/${encodeURIComponent(created.id)}`);
  });
}

async function renderNewSpace(ctx) {
  if (ctx.user?.role !== 'admin') {
    ctx.show(`${heading('新建知识空间', '仅管理员可以建立知识空间。', `<a class="btn" href="#knowledge">返回</a>`, '知识中心')}${empty('需要管理员权限', '请联系管理员创建空间并设置授权范围。')}`);
    return;
  }
  const departmentsResult = await api('/departments');
  if (!active(ctx)) return;
  const departments = departmentsResult.items || [];
  const departmentOptions = departments.map(department => `<option value="${e(department.id)}">${e(department.name)}</option>`).join('');
  ctx.show(`${heading('新建知识空间', '设置可阅读、编辑与审核发布的角色范围。', `<a class="btn" href="#knowledge">返回</a>`, '知识中心')}<section class="card"><div class="card-body"><form id="space-form"><div class="form-grid"><div class="field"><label for="name">空间名称</label><input id="name" name="name" maxlength="120" required></div><div class="field"><label for="description">空间说明</label><input id="description" name="description" maxlength="500"></div>${roleSelect('readRoles', '可阅读角色', ['admin', 'employee'], '管理员角色需保留在阅读、编辑或审核授权中，才能继续管理该空间。按住 Ctrl 或 Command 可多选。')}<div class="field"><label for="departmentIds">可阅读部门</label><select id="departmentIds" name="departmentIds" multiple size="${Math.max(3, Math.min(8, departments.length || 3))}">${departmentOptions}</select><p class="field-help">留空表示不限制部门。按住 Ctrl 或 Command 可多选。</p></div>${roleSelect('editorRoles', '可编辑角色', ['admin', 'knowledge_editor'], '编辑者可创建草稿并提交审核。')} ${roleSelect('reviewerRoles', '可审核发布角色', ['admin', 'knowledge_reviewer'], '审核者可发布已提交的修改。')}</div>${formError()}<div class="form-actions"><a class="btn" href="#knowledge">取消</a><button class="btn btn-primary" type="submit">创建空间</button></div></form></div></section>`);
  bindForm(ctx.page.querySelector('#space-form'), async data => {
    const created = await api('/knowledge/spaces', { method: 'POST', body: {
      name: String(data.get('name') || '').trim(), description: String(data.get('description') || '').trim(),
      readRoles: data.getAll('readRoles'), departmentIds: data.getAll('departmentIds'),
      editorRoles: data.getAll('editorRoles'), reviewerRoles: data.getAll('reviewerRoles'),
    } });
    if (!active(ctx)) return;
    toast('知识空间已创建');
    ctx.go(`knowledge/${encodeURIComponent(created.id)}`);
  });
}

async function renderDocument(ctx, parts) {
  const spaceId = parts[1], documentId = parts[2];
  const params = new URLSearchParams(window.location.hash.split('?')[1] || '');
  const historical = params.get('version');
  const publishedOnly = params.get('published') === 'true' || Boolean(historical);
  const [spacesResult, doc] = await Promise.all([
    api('/knowledge/spaces'),
    api(`/knowledge/documents/${encodeURIComponent(documentId)}${historical ? '/versions/' + encodeURIComponent(historical) : publishedOnly ? '?published=true' : ''}`),
  ]);
  if (!active(ctx)) return;
  const space = (spacesResult.items || []).find(item => item.id === spaceId);
  if (!space || doc.spaceId !== spaceId) {
    ctx.show(`${heading('文档不可见', '你当前没有该文档的访问权限。', `<a class="btn" href="#knowledge">返回知识中心</a>`, '知识中心')}${empty('无法打开这篇文档', '文档可能已移除，或当前账号不在授权范围内。')}`);
    return;
  }
  const version = doc.contentVersion ?? doc.currentVersion ?? doc.version ?? 0;
  const publishedLink = version && !publishedOnly ? `<a class="btn btn-small" href="#knowledge/${e(encodeURIComponent(spaceId))}/${e(encodeURIComponent(documentId))}?published=true">查看已发布 v${e(version)}</a>` : '';
  const actions = `${publishedLink}<a class="btn btn-small" href="#knowledge/${e(encodeURIComponent(spaceId))}">返回文档列表</a>`;
  const isEditing = !publishedOnly && doc.canEdit && !doc.archived;
  const contentMarkup = markdown(doc.markdown || '');
  const extraMarkup = await documentExtras(ctx, doc, space, publishedOnly);
  if (!active(ctx)) return;
  const versionLabel = publishedOnly || doc.status === 'published' ? `已发布版本 v${e(version)}` : version ? `待发布修改 · 最新发布 v${e(version)}` : '尚未发布';
  const meta = `<div class="inline">${statusChip(doc.status)}<span class="badge neutral">${versionLabel}</span>${doc.requiresAcknowledgement ? '<span class="badge info">需确认阅读</span>' : ''}</div>`;
  const editor = isEditing ? `<form id="edit-document-form"><div class="form-grid"><div class="field full"><label for="title">文档标题</label><input id="title" name="title" maxlength="200" value="${e(doc.title)}" required></div>${previewControls(doc.markdown || '')}<div class="field full"><label class="check-label"><input type="checkbox" name="requiresAcknowledgement" value="true" ${doc.requiresAcknowledgement ? 'checked' : ''}>要求员工确认阅读</label></div></div>${formError()}<div class="form-actions"><button class="btn" name="intent" value="save" type="submit">保存草稿</button>${doc.canSubmit ? '<button class="btn btn-primary" name="intent" value="submit" type="submit">保存并提交审核</button>' : ''}</div></form>` : '';
  const viewer = `<article class="markdown">${contentMarkup || '<p class="muted">文档正文为空。</p>'}</article>`;
  const previewActions = !publishedOnly && doc.canPublish && !doc.archived ? `<div class="form-actions"><p class="field-help" data-publish-hint aria-live="polite">发布将采用已保存并提交审核的内容。修改后请先保存并重新提交审核。</p><button class="btn btn-primary" type="button" data-action="publish-document" data-doc-id="${e(doc.id)}" data-space-id="${e(spaceId)}">审核并发布</button></div>` : '';
  ctx.show(`${heading(doc.title, space.name, actions, '知识文档')}<section class="card"><div class="card-header"><h2>文档内容</h2>${meta}</div><div class="card-body stack">${isEditing ? editor : viewer}${previewActions}</div></section>`);
  const form = ctx.page.querySelector('#edit-document-form');
  if (form) {
    bindPreview(form);
    form.addEventListener('input', () => {
      const publish = ctx.page.querySelector('[data-action=publish-document]');
      if (!publish) return;
      publish.disabled = true;
      ctx.page.querySelector('[data-publish-hint]').textContent = '内容已修改，请先保存草稿并重新提交审核。';
    });
    bindForm(form, async (data, event) => {
      await api(`/knowledge/documents/${encodeURIComponent(documentId)}`, { method: 'PATCH', body: { title: String(data.get('title') || '').trim(), markdown: String(data.get('markdown') || ''), requiresAcknowledgement: data.get('requiresAcknowledgement') === 'true', expectedRevision: doc.revision } });
      if (!active(ctx)) return;
      if (event.submitter?.value === 'submit') {
        await api(`/knowledge/documents/${encodeURIComponent(documentId)}/submit-review`, { method: 'POST', body: {} });
        if (!active(ctx)) return;
        toast('草稿已保存并提交审核');
      } else toast('草稿已保存');
      await ctx.refresh();
    });
  }
  ctx.page.insertAdjacentHTML('beforeend', extraMarkup);
  bindDocumentActions(ctx, spaceId);
  bindDocumentExtras(ctx, doc, space, publishedOnly);
}

function bindDocumentActions(ctx, spaceId) {
  ctx.page.querySelectorAll('[data-action=submit-document], [data-action=publish-document]').forEach(control => {
    control.addEventListener('click', async () => {
      const documentId = control.dataset.docId;
      const endpoint = control.dataset.action === 'publish-document' ? 'publish' : 'submit-review';
      control.disabled = true;
      try {
        await api(`/knowledge/documents/${encodeURIComponent(documentId)}/${endpoint}`, { method: 'POST', body: {} });
        if (!active(ctx)) return;
        toast(endpoint === 'publish' ? '文档版本已发布' : '文档已提交审核');
        await ctx.refresh();
      } catch (error) {
        if (!active(ctx)) return;
        toast(error.message);
        control.disabled = false;
      }
    });
  });
}

export async function renderKnowledge(ctx, parts) {
  if (parts?.[0] !== 'knowledge') return false;
  try {
    if (!active(ctx)) return true;
    if (parts.length === 1) await renderSpaceList(ctx);
    else if (parts[1] === 'search') await renderSearch(ctx);
    else if (parts[1] === 'new-space') await renderNewSpace(ctx);
    else if (parts[1] === 'new') await renderNewDocument(ctx);
    else if (parts.length >= 3) await renderDocument(ctx, parts);
    else await renderSpace(ctx, parts);
    return true;
  } catch (error) {
    if (!active(ctx)) return true;
    ctx.show(`${heading('暂时无法加载知识内容', '读取服务暂时不可用。', `<a class="btn" href="#knowledge">返回知识中心</a>`, '知识中心')}<div class="alert error" role="alert">${e(error.message || '请求失败，请稍后重试。')}</div>`);
    return true;
  }
}
