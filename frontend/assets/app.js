import { api, setSession } from './api.js';
import { e, roles, badge, link, button, heading, empty, dateTime, formError, bindForm, toast, markdown } from './ui.js';
import { renderHR, createAccount } from './hr.js';
import { renderKnowledge } from './knowledge.js';
import { renderLifecycle } from './lifecycle.js';
import { renderOperations } from './operations.js';

const root = document.querySelector('#app');
const names = { home: '我的工作台', onboarding: '入职审批', employees: '员工档案', organization: '组织与岗位', knowledge: '知识中心', learning: '我的学习', personnel: '人事变更', approvals: '审批待办', accounts: '账号管理', settings: '个人设置', contracts: '合同台账', 'data-tools': '数据工具', audit: '审计记录' };
let user = null, generation = 0, routeContext = null;
const themeKey = 'tongzhu-theme';

function setTheme(value) {
  const theme = value === 'dark' ? 'dark' : 'light';
  document.body.dataset.theme = theme;
  localStorage.setItem(themeKey, theme);
  const button = document.querySelector('[data-theme-toggle]');
  if (button) { button.textContent = theme === 'dark' ? '浅色主题' : '深色主题'; button.setAttribute('aria-pressed', String(theme === 'dark')); }
}

function loginView(message = '') {
  generation++;
  document.querySelector('#dialog')?.close();
  setSession(null); user = null;
  root.innerHTML =
    '<main class="login-page"><section class="login-brand"><a class="brand" href="#login"><span class="brand-mark" aria-hidden="true">美</span><span>美美佳<span class="brand-sub">MEIMEIJIA</span></span></a><h1>美美佳·同筑</h1><p>人事管理与知识协作工作台</p></section><section class="login-panel"><div class="login-card"><div><p class="eyebrow">员工与管理人员入口</p><h2>登录同筑</h2><p class="muted">使用管理员或公司分配的账号登录。</p></div>' +
    (message ? '<div class="alert info" role="status">' + e(message) + '</div>' : '') +
    '<form id="login-form" novalidate>' + formError() + '<div class="field"><label for="username">用户名</label><input id="username" name="username" type="text" autocomplete="username" maxlength="80" required></div><div class="field"><label for="password">密码</label><input id="password" name="password" type="password" autocomplete="current-password" maxlength="256" required></div><button class="btn btn-brand" type="submit">登录</button></form><div class="login-footer"><span>美美佳装饰工程有限公司</span><button type="button" class="btn btn-text" data-theme-toggle>深色主题</button></div></div></section></main>';
  setTheme(document.body.dataset.theme || 'light');
  bindForm(root.querySelector('#login-form'), async data => {
    const result = await api('/auth/sessions', { method: 'POST', body: { username: data.get('username'), password: data.get('password') } });
    setSession(result); user = result; toast('登录成功'); location.hash = '#home'; render();
  });
}

function navItem(path, label, ico, current) {
  const active = path === current.split('/')[0];
  return '<a class="nav-link" href="#' + path + '" ' + (active ? 'aria-current="page"' : '') + '><span>' + e(label) + '</span></a>';
}

function shell(route) {
  const hr = ['admin', 'hr'].includes(user.role);
  const items = [navItem('home', names.home, 'home', route)];
  if (hr) {
    items.push('<span class="nav-group-label">人事中心</span>');
    items.push(navItem('onboarding', names.onboarding, 'inbox', route));
    items.push(navItem('approvals', names.approvals, 'inbox', route));
    items.push(navItem('personnel', names.personnel, 'people', route));
    items.push(navItem('employees', names.employees, 'people', route));
    items.push(navItem('organization', names.organization, 'org', route));
    items.push(navItem('contracts', names.contracts, 'file', route));
  }
  items.push('<span class="nav-group-label">知识与学习</span>');
  items.push(navItem('knowledge', names.knowledge, 'book', route));
  if (user.employeeId) items.push(navItem('learning', names.learning, 'learn', route));
  if (hr) {
    items.push('<span class="nav-group-label">管理工具</span>');
    items.push(navItem('accounts', names.accounts, 'people', route));
    items.push(navItem('data-tools', names['data-tools'], 'file', route));
    items.push(navItem('audit', names.audit, 'file', route));
  }
  items.push(navItem('settings', names.settings, 'settings', route));
  const routeRoot = route.split('/')[0], pageTitle = names[routeRoot] || (routeRoot === 'knowledge' ? names.knowledge : names.home);
  root.innerHTML = '<div class="app-shell"><button class="nav-backdrop" data-action="menu-close" tabindex="-1" aria-label="关闭导航"></button><aside class="sidebar" id="app-sidebar"><a class="brand" href="#home"><span class="brand-mark" aria-hidden="true">美</span><span>美美佳<span class="brand-sub">同筑 · 内部工作台</span></span></a><nav aria-label="主导航">' + items.join('') + '</nav><div class="sidebar-foot"><span>' + e(user.username) + '</span><span>' + e(roles[user.role] || user.role) + '</span></div></aside><div class="app-main"><header class="topbar"><div class="topbar-title"><button class="btn btn-small mobile-menu" data-action="menu-open" aria-label="打开导航" aria-expanded="false" aria-controls="app-sidebar">菜单</button><span>' + e(pageTitle) + '</span></div><div class="topbar-actions"><span class="muted">' + e(roles[user.role] || user.role) + '</span><button type="button" class="btn btn-small" data-theme-toggle>深色主题</button>' + (user.role === 'admin' || user.role === 'hr' ? '<button type="button" class="btn btn-small" data-action="new-account">创建账号</button>' : '') + '<button type="button" class="btn btn-small" data-action="logout">退出</button></div></header><main class="page" id="page" tabindex="-1"></main></div></div>';
  setTheme(document.body.dataset.theme || localStorage.getItem(themeKey) || 'light');
}

function pageContext(ticket, route) {
  const page = document.querySelector('#page');
  return {
    user, page,
    active: () => ticket === generation,
    show: html => { if (ticket !== generation) return; page.innerHTML = html; page.querySelector('h1')?.focus({ preventScroll: true }); },
    go: path => { if (ticket === generation) location.hash = '#' + path; },
    refresh: () => { if (ticket === generation) render(); },
  };
}

function rowTask(item) {
  const label = item.status === 'pending' ? '开始阅读' : item.status === 'superseded' ? '查看版本状态' : '查看确认记录';
  return '<div class="task-row"><div class="task-main"><strong>' + e(item.title) + '</strong><span class="muted">版本 ' + e(item.version) + (item.requiresRelearning ? ' · 后续已发布新版' : '') + '</span></div><div class="task-action">' + badge(item.status) + '<a class="btn btn-small" href="#learning/' + e(item.id) + '">' + label + '</a></div></div>';
}

async function home(ctx) {
  const isHr = ['admin', 'hr'].includes(user.role);
  let assignments = [], requests = [], failures = [];
  if (user.employeeId) { try { assignments = (await api('/me/learning-assignments')).items; } catch (error) { failures.push(error.message); } }
  if (isHr) { try { requests = (await api('/approvals/tasks?status=submitted')).items; } catch (error) { failures.push(error.message); } }
  if (!ctx.active()) return;
  const pending = assignments.filter(x => x.status === 'pending');
  const pendingRequests = requests.filter(x => x.canDecide);
  const shortcuts = [];
  if (isHr) shortcuts.push(link('onboarding/new', '新建入职申请', 'btn btn-primary'), link('approvals', '审批与生效待办', 'btn'), link('contracts', '合同到期提醒', 'btn'));
  shortcuts.push(link('knowledge', '浏览知识中心', 'btn'));
  ctx.show(heading('我的工作台', user.employee?.displayName ? user.employee.displayName + '，以下是当前需要处理的事项。' : '查看与你当前账号相关的审批和学习任务。', '', '工作台') +
    (failures.length ? '<div class="alert error" role="alert">' + failures.map(e).join(' ') + '</div>' : '') +
    '<div class="metric-grid"><section class="metric"><span>我的学习待办</span><strong>' + pending.length + '</strong></section>' + (isHr ? '<section class="metric"><span>待我处理的申请</span><strong>' + pendingRequests.length + '</strong></section>' : '') + '<section class="metric"><span>当前身份</span><strong class="metric-label">' + e(roles[user.role] || user.role) + '</strong></section></div>' +
    '<div class="split-layout"><section class="card"><div class="card-header"><h2>待办事项</h2></div><div class="card-body stack">' + (pendingRequests.slice(0, 5).map(x => '<div class="task-row"><div class="task-main"><strong>' + e(x.displayName) + ' · ' + e(x.employeeNumber) + '</strong><span class="muted">' + e(({onboarding:'入职',probation:'转正',transfer:'异动',departure:'离职'})[x.type] || '人事') + ' · ' + e(x.departmentName || '') + '</span></div><a class="btn btn-small" href="#approvals/' + e(x.kind) + '/' + e(x.id) + '">查看审批</a></div>').join('') + pending.slice(0, 5).map(rowTask).join('') + (!pendingRequests.length && !pending.length ? empty('目前没有待办', '新任务会显示在这里。') : '')) + '</div></section><section class="card"><div class="card-header"><h2>常用入口</h2></div><div class="card-body stack">' + shortcuts.join('') + '</div></section></div>' +
    '<section class="card"><div class="card-header"><h2>我的学习记录</h2><span class="muted">' + assignments.length + ' 条</span></div><div class="card-body stack">' + (assignments.length ? assignments.map(rowTask).join('') : empty('暂无学习任务', user.employeeId ? '收到必读任务后会显示在这里。' : '当前账号尚未关联员工档案。')) + '</div></section>');
}

async function learning(ctx, parts) {
  if (!user.employeeId) { ctx.show(heading('我的学习', '当前账号尚未关联员工档案。', '', '知识中心') + '<section class="card">' + empty('暂无员工档案', '请联系人事管理员完成账号关联。') + '</section>'); return; }
  if (!parts[1]) {
    const assignments = (await api('/me/learning-assignments')).items;
    if (!ctx.active()) return;
    const groups = [['待学习', assignments.filter(x => x.status === 'pending')], ['已确认', assignments.filter(x => x.status === 'completed')], ['历史版本', assignments.filter(x => x.status === 'superseded')], ['已取消', assignments.filter(x => x.status === 'cancelled')]];
    ctx.show(heading('我的学习', '阅读并确认当前要求的知识版本；新版会产生独立任务，历史确认仍保留。', '', '知识中心') + groups.map(([title, items]) => '<section class="card"><div class="card-header"><h2>' + title + '</h2><span class="muted">' + items.length + ' 条</span></div><div class="card-body stack">' + (items.length ? items.map(rowTask).join('') : '<p class="muted">暂无记录</p>') + '</div></section>').join(''));
    return;
  }
  const assignments = (await api('/me/learning-assignments')).items; if (!ctx.active()) return;
  const item = assignments.find(x => x.id === parts[1]);
  if (!item) { ctx.show(heading('学习任务不可用', '任务不存在或不属于当前员工。', link('learning', '返回我的学习')) + '<section class="card">' + empty('无法打开任务', '请返回学习列表后重试。') + '</section>'); return; }
  const doc = await api('/knowledge/documents/' + encodeURIComponent(item.documentId) + '?published=true'); if (!ctx.active()) return;
  const canAcknowledge = item.status === 'pending' && item.versionId === doc.versionId && item.version === doc.contentVersion;
  const latestTask = assignments.find(x => x.documentId === item.documentId && x.versionId === doc.versionId && x.status === 'pending');
  const warning = item.status === 'superseded' ? '<div class="alert info">此任务对应的旧版本已被替代。下方展示当前发布正文。' + (latestTask ? link('learning/' + latestTask.id, '打开新版任务', 'btn btn-small') : link('learning', '查看学习记录', 'btn btn-small')) + '</div>' : item.version !== doc.contentVersion ? '<div class="alert warning">当前任务版本与文档发布版本不一致，请刷新任务列表并联系管理员。</div>' : '';
  if (item.status === 'completed' && item.version !== doc.contentVersion) {
    ctx.show(heading(item.title, '历史阅读确认 · 版本 ' + item.version, link('learning', '返回我的学习'), '知识阅读') + '<div class="alert info">历史版本 ' + e(item.version) + ' 已确认；当前已发布版本 ' + e(doc.contentVersion) + '。历史确认不会完成新版学习任务。</div>' + (latestTask ? link('learning/' + latestTask.id, '打开新版任务', 'btn btn-primary') : ''));
    return;
  }
  ctx.show(heading(doc.title, '发布版本 ' + doc.contentVersion + (doc.requiresAcknowledgement ? ' · 本版本要求阅读确认' : ''), link('learning', '返回我的学习'), '知识阅读') + warning + '<section class="card"><div class="card-header"><h2>版本 ' + e(doc.contentVersion) + '</h2>' + badge(doc.status) + '</div><div class="card-body"><article class="markdown">' + markdown(doc.markdown) + '</article></div>' + (canAcknowledge ? '<div class="card-footer"><span class="muted">确认仅表示已阅读此版本。</span><button class="btn btn-primary" data-action="ack" data-assignment="' + e(item.id) + '">确认已阅读</button></div>' : item.status === 'completed' ? '<div class="card-footer"><span class="muted">已确认 · 版本 ' + e(item.version) + '</span></div>' : '') + '</section>');
}

async function render() {
  const hash = location.hash.slice(1).replace(/^\/+/, '') || 'home';
  if (!user) { if (!document.querySelector('#login-form')) loginView(); return; }
  const ticket = ++generation, route = hash.split('?')[0];
  shell(route);
  const ctx = pageContext(ticket, route); routeContext = ctx;
  ctx.page.innerHTML = '<div class="stack" role="status" aria-live="polite"><span>正在载入…</span><div class="skeleton" style="height:80px"></div><div class="skeleton" style="height:240px"></div></div>';
  try {
    const parts = route.split('/').map(decodeURIComponent);
    if (parts[0] === 'home' || !parts[0]) await home(ctx);
    else if (parts[0] === 'learning') await learning(ctx, parts);
    else if (['personnel','approvals','accounts','settings'].includes(parts[0])) await renderLifecycle(ctx, parts);
    else if (['contracts','data-tools','audit'].includes(parts[0])) await renderOperations(ctx, parts);
    else if (['admin', 'hr'].includes(user.role) && ['onboarding', 'employees', 'organization'].includes(parts[0])) {
      const handled = await renderHR(ctx, parts); if (!handled && ctx.active()) ctx.show(heading('页面不存在', '请使用左侧导航进入业务页面。', link('home', '返回工作台')));
    } else if (parts[0] === 'knowledge') {
      const handled = await renderKnowledge(ctx, parts); if (!handled && ctx.active()) ctx.show(heading('页面不存在', '请使用左侧导航进入业务页面。', link('home', '返回工作台')));
    } else ctx.show(heading('页面不存在', '请使用左侧导航进入业务页面。', link('home', '返回工作台')));
  } catch (error) {
    if (!ctx.active()) return;
    ctx.show(heading('暂时无法载入', '请求未能完成。', button('retry', '重新加载')) + '<section class="card"><div class="card-body"><div class="alert error" role="alert">' + e(error.message) + '</div></div></section>');
  }
}

root.addEventListener('click', async event => {
  const target = event.target.closest('[data-action], [data-theme-toggle]'); if (!target) return;
  if (target.hasAttribute('data-theme-toggle')) { setTheme(document.body.dataset.theme === 'dark' ? 'light' : 'dark'); return; }
  switch (target.dataset.action) {
    case 'menu-open': document.querySelector('.app-shell')?.classList.add('menu-open'); target.setAttribute('aria-expanded', 'true'); document.querySelector('.sidebar .nav-link')?.focus(); break;
    case 'menu-close': case 'nav-dismiss': document.querySelector('.app-shell')?.classList.remove('menu-open'); document.querySelector('[data-action="menu-open"]')?.setAttribute('aria-expanded', 'false'); document.querySelector('[data-action="menu-open"]')?.focus(); break;
    case 'logout': target.disabled = true; try { await api('/auth/session', { method: 'DELETE' }); setSession(null); loginView('你已退出登录。'); location.hash = '#login'; } catch (error) { toast(error.message); target.disabled = false; } break;
    case 'new-account': createAccount(routeContext); break;
    case 'employee-account': break;
    case 'ack': { const ctx = routeContext; target.disabled = true; try { await api('/me/learning-assignments/' + encodeURIComponent(target.dataset.assignment) + '/acknowledgements', { method: 'POST', body: {} }); if (!ctx?.active()) return; toast('已确认阅读此版本'); location.hash = '#learning'; render(); } catch (error) { if (!ctx?.active()) return; toast(error.message); target.disabled = false; } break; }
    case 'retry': render(); break;
    case 'preview-toggle': { const editor = document.querySelector('#markdown-editor'), preview = document.querySelector('#md-preview'); if (editor && preview) { const showing = !preview.hidden; preview.hidden = showing; editor.hidden = !showing; target.textContent = showing ? '预览正文' : '返回编辑'; if (!showing) editor.focus(); } break; }
    case 'knowledge-refresh': render(); break;
  }
});
document.addEventListener('click', event => { if (event.target.closest('.nav-link')) { document.querySelector('.app-shell')?.classList.remove('menu-open'); document.querySelector('[data-action="menu-open"]')?.setAttribute('aria-expanded', 'false'); } });
document.addEventListener('keydown', event => { if (event.key === 'Escape' && document.querySelector('.app-shell.menu-open')) { document.querySelector('.app-shell')?.classList.remove('menu-open'); const toggle = document.querySelector('[data-action="menu-open"]'); toggle?.setAttribute('aria-expanded', 'false'); toggle?.focus(); } });
window.addEventListener('hashchange', render);
window.addEventListener('session-expired', event => { const note = event.detail || '登录已失效，请重新登录。'; loginView(note); location.hash = '#login'; });

async function boot() {
  setTheme(localStorage.getItem(themeKey) || 'light');
  try { user = await api('/auth/me'); setSession(user); location.hash ||= '#home'; render(); }
  catch { setSession(null); loginView(); }
}
boot();
