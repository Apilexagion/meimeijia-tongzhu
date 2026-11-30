export const e = value => String(value ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
export const roles = { admin: '管理员', hr: '人事专员', manager: '部门负责人', knowledge_editor: '知识编辑', knowledge_reviewer: '知识审核', employee: '员工' };
const states = { submitted: ['待审批', 'warning'], approved: ['已通过', 'success'], rejected: ['已驳回', 'danger'], scheduled: ['待生效', 'info'], applied: ['已生效', 'success'], failed: ['生效失败', 'danger'], draft: ['草稿', 'neutral'], in_review: ['待审核', 'warning'], published: ['已发布', 'success'], pending: ['待阅读', 'warning'], completed: ['已确认', 'success'], superseded: ['已被新版替代', 'neutral'], cancelled: ['已取消', 'neutral'], active: ['在职', 'success'], departed: ['已离职', 'neutral'] };
export function badge(state, label) { const s = states[state] || [state, 'neutral']; return `<span class="badge ${s[1]}">${e(label || s[0])}</span>`; }
export function link(href, label, cls = 'btn') { return `<a class="${cls}" href="#${e(href)}">${e(label)}</a>`; }
export function button(action, label, cls = 'btn', extra = '') { return `<button type="button" class="${cls}" data-action="${action}" ${extra}>${e(label)}</button>`; }
export function heading(title, description = '', actions = '', eyebrow = '') { return `<div class="page-heading"><div>${eyebrow ? `<p class="eyebrow">${e(eyebrow)}</p>` : ''}<h1 tabindex="-1">${e(title)}</h1><p class="page-description">${e(description)}</p></div><div class="page-actions">${actions}</div></div>`; }
export function empty(title, detail = '', action = '') { return `<div class="empty-state"><h3>${e(title)}</h3><p>${e(detail)}</p>${action}</div>`; }
export function dateTime(value) { if (!value) return '未记录'; const d = new Date(value); return Number.isNaN(d.valueOf()) ? e(value) : d.toLocaleString('zh-CN', { hour12: false }); }
export function localDate() { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; }
export function field(name, label, control, help = '') { return `<div class="field"><label for="${name}">${e(label)}</label>${control}${help ? `<p class="field-help" id="${name}-help">${e(help)}</p>` : ''}</div>`; }
export function input(name, label, { type = 'text', value = '', required = true, max = 100, min, autocomplete, pattern, help = '' } = {}) {
  return field(name, label, `<input id="${name}" name="${name}" type="${type}" value="${e(value)}" ${required ? 'required' : ''} maxlength="${max}" ${min ? `minlength="${min}"` : ''} ${autocomplete ? `autocomplete="${autocomplete}"` : ''} ${pattern ? `pattern="${pattern}"` : ''} ${help ? `aria-describedby="${name}-help"` : ''}>`, help);
}
export function select(name, label, items, value = '', help = '', required = true) { return field(name, label, `<select id="${name}" name="${name}" ${required ? 'required' : ''} ${help ? `aria-describedby="${name}-help"` : ''}><option value="">请选择</option>${items.map(x => `<option value="${e(x.id)}" ${x.id === value ? 'selected' : ''}>${e(x.name)}</option>`).join('')}</select>`, help); }
export function formError() { return '<div class="alert error" role="alert" tabindex="-1" data-form-error hidden></div>'; }
export function errorIn(form, error) { const box = form.querySelector('[data-form-error]'); if (!box) return; box.textContent = error.message; box.hidden = false; form.querySelectorAll('[aria-invalid]').forEach(x => x.removeAttribute('aria-invalid')); for (const name of error.fields || []) form.elements.namedItem(name)?.setAttribute?.('aria-invalid', 'true'); box.focus(); }
export function bindForm(form, handler) {
  form.addEventListener('submit', async event => {
    event.preventDefault(); if (form.dataset.busy) return;
    const data = new FormData(form); const submitter = event.submitter;
    form.dataset.busy = 'true'; form.setAttribute('aria-busy', 'true');
    const buttons = [...form.querySelectorAll('button[type=submit]')]; buttons.forEach(x => x.disabled = true);
    const label = submitter?.textContent; if (submitter) submitter.textContent = '处理中…';
    form.querySelector('[data-form-error]')?.setAttribute('hidden', '');
    try { await handler(data, event); } catch (error) { errorIn(form, error); }
    finally { delete form.dataset.busy; form.removeAttribute('aria-busy'); buttons.forEach(x => x.disabled = false); if (submitter) submitter.textContent = label; }
  });
}
let toastTimer;
export function toast(message) { const el = document.querySelector('#toast'); el.textContent = message; el.classList.add('toast-visible'); clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove('toast-visible'), 5000); }
export function modal(title, content, onReady) {
  const el = document.querySelector('#dialog'); if (el.open) el.close();
  el.innerHTML = `<div class="dialog-heading"><h2 id="dialog-title">${e(title)}</h2><button type="button" class="btn btn-text" data-close aria-label="关闭弹窗">关闭</button></div>${content}`;
  el.setAttribute('aria-labelledby', 'dialog-title'); el.querySelector('[data-close]').onclick = () => el.close();
  el.showModal(); onReady?.(el, () => el.close());
}
// Limited Markdown: raw HTML stays text; only http(s) links become anchors.
function inline(text) {
  const re = /`([^`]+)`|\*\*([^*]+)\*\*|\[([^\]]+)\]\(([^\s)]+)\)/g; let out = '', start = 0;
  for (const match of text.matchAll(re)) {
    out += e(text.slice(start, match.index));
    if (match[1]) out += `<code>${e(match[1])}</code>`;
    else if (match[2]) out += `<strong>${e(match[2])}</strong>`;
    else out += /^https?:\/\//i.test(match[4]) ? `<a href="${e(match[4])}" target="_blank" rel="noopener noreferrer">${e(match[3])}</a>` : e(match[0]);
    start = match.index + match[0].length;
  }
  return out + e(text.slice(start));
}
export function markdown(source) {
  let out = '', code = null, list = '';
  const closeList = () => { if (list) { out += `</${list}>`; list = ''; } };
  for (const line of String(source).replace(/\r/g, '').split('\n')) {
    if (line.startsWith('```')) { closeList(); if (code !== null) { out += `<pre><code>${e(code.join('\n'))}</code></pre>`; code = null; } else code = []; continue; }
    if (code !== null) { code.push(line); continue; }
    const title = line.match(/^(#{1,4})\s+(.+)/), item = line.match(/^\s*(?:([-*])|\d+\.)\s+(.+)/);
    if (item) { const tag = item[1] ? 'ul' : 'ol'; if (tag !== list) { closeList(); out += `<${tag}>`; list = tag; } out += `<li>${inline(item[2])}</li>`; continue; }
    closeList();
    if (title) { const n = Math.min(title[1].length + 1, 5); out += `<h${n}>${inline(title[2])}</h${n}>`; }
    else if (line.startsWith('> ')) out += `<blockquote>${inline(line.slice(2))}</blockquote>`;
    else if (line.trim()) out += `<p>${inline(line)}</p>`;
  }
  closeList(); if (code !== null) out += `<pre><code>${e(code.join('\n'))}</code></pre>`; return out;
}
export function mountTable({ title, columns, rows, row, search, statuses = [] }) {
  const region = document.querySelector('#list-region'); let page = 1; const size = 10;
  region.innerHTML = `<div class="toolbar"><label class="filter-input">筛选 <input type="search" id="list-search" placeholder="${e(search || '输入关键词')}"></label>${statuses.length ? `<label class="inline">状态 <select id="list-status"><option value="">全部状态</option>${statuses.map(s => `<option value="${s[0]}">${s[1]}</option>`).join('')}</select></label>` : ''}</div><div class="table-wrap" tabindex="0" aria-label="${e(title)}，小屏可左右滚动"><table><caption class="sr-only">${e(title)}</caption><thead><tr>${columns.map(c => `<th scope="col">${e(c)}</th>`).join('')}</tr></thead><tbody></tbody></table></div><div class="pagination"><span data-count aria-live="polite"></span><div class="inline"><button class="btn btn-small" type="button" data-prev>上一页</button><span data-page></span><button class="btn btn-small" type="button" data-next>下一页</button></div></div>`;
  function draw() {
    const term = region.querySelector('#list-search').value.toLocaleLowerCase().trim(); const status = region.querySelector('#list-status')?.value;
    const filtered = rows.filter(x => (!term || String(x.search || '').toLocaleLowerCase().includes(term)) && (!status || x.status === status));
    const pages = Math.max(1, Math.ceil(filtered.length / size)); page = Math.min(page, pages);
    region.querySelector('tbody').innerHTML = filtered.length ? filtered.slice((page-1)*size, page*size).map(x => `<tr>${row(x)}</tr>`).join('') : `<tr><td colspan="${columns.length}">${empty(rows.length ? '没有匹配的结果' : '暂无记录', rows.length ? '请调整筛选条件。' : '完成上方操作后，记录将显示在这里。')}</td></tr>`;
    region.querySelector('[data-count]').textContent = `共 ${filtered.length} 条`; region.querySelector('[data-page]').textContent = `${page} / ${pages}`;
    region.querySelector('[data-prev]').disabled = page === 1; region.querySelector('[data-next]').disabled = page === pages;
  }
  region.querySelector('#list-search').oninput = () => { page = 1; draw(); };
  if (statuses.length) region.querySelector('#list-status').onchange = () => { page = 1; draw(); };
  region.querySelector('[data-prev]').onclick = () => { page--; draw(); }; region.querySelector('[data-next]').onclick = () => { page++; draw(); }; draw();
}
