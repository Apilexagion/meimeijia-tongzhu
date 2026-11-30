import { api } from './api.js';
import { e, roles, badge, link, button, heading, empty, dateTime, field, input, select, formError, bindForm, modal, toast, mountTable } from './ui.js';

const types = { onboarding: '入职', probation: '转正', transfer: '部门岗位异动', departure: '离职' };
const statuses = [['submitted', '待审批'], ['scheduled', '待生效'], ['applied', '已生效'], ['approved', '已通过'], ['rejected', '已驳回'], ['failed', '生效失败']];
const policy = '预置单节点：由申请人以外的人事或管理员审批；待公司制度确认。';
const active = ctx => !ctx.active || ctx.active();
const state = status => badge(({ applied: 'approved', failed: 'rejected', scheduled: 'pending' })[status] || status, statuses.find(item => item[0] === status)?.[1] || status);
const cells = values => values.map(value => '<td>' + value + '</td>').join('');
const details = values => '<dl class="description-list">' + values.map(([label, value]) => '<div><dt>' + e(label) + '</dt><dd>' + e(value ?? '—') + '</dd></div>').join('') + '</dl>';
const companyDate = () => new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Shanghai', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
const relogin = message => window.dispatchEvent(new CustomEvent('session-expired', { detail: message }));
const currentModal = (ctx, dialog, form) => active(ctx) && dialog.open && dialog.querySelector('form') === form;

function bindApplyDue(ctx) {
  ctx.page.querySelector('[data-action=apply-due]')?.addEventListener('click', async event => {
    const control = event.currentTarget; control.disabled = true;
    try {
      const result = await api('/personnel/apply-due', { method: 'POST', body: {} });
      if (!active(ctx)) return;
      toast(result.businessDate + '：生效 ' + result.applied + ' 项，失败 ' + result.failed + ' 项');
      await ctx.refresh();
    } catch (error) { if (active(ctx)) { toast(error.message); control.disabled = false; } }
  });
}

async function listRequests(ctx, approvals) {
  const result = await api(approvals ? '/approvals/tasks' : '/personnel/requests');
  if (!active(ctx)) return;
  const actions = link('personnel/new', '新建人事申请', 'btn btn-primary') + button('apply-due', '执行到期生效');
  ctx.show(heading(approvals ? '统一审批待办' : '人事变更', '入职、转正、异动和离职使用预置审批；未来生效须显式执行。', actions, '人事中心') + '<div class="alert info">' + e(result.approvalPolicy || policy) + ' 到期执行按 Asia/Shanghai 日期判断；失败记录保留，不计为已生效。</div><section class="card"><div id="list-region"></div></section>');
  mountTable({ title: approvals ? '统一审批' : '人事申请', columns: ['员工 / 申请', '申请人', '生效日期', '状态', '操作'], statuses,
    rows: result.items.map(item => ({ ...item, search: [item.displayName, item.employeeNumber, types[item.type], item.createdByName].join(' ') })), search: '姓名、工号或类型',
    row: item => cells(['<strong>' + e(item.displayName) + '</strong><div class="muted small">' + e(item.employeeNumber) + ' · ' + e(types[item.type]) + '</div>', e(item.createdByName), e(item.effectiveDate || item.startDate), state(item.status), link(item.detailPath || 'personnel/' + item.id, item.canDecide ? '处理审批' : '查看')]) });
  bindApplyDue(ctx);
}

async function newRequest(ctx) {
  const [employees, departments, positions] = await Promise.all([api('/employees'), api('/departments'), api('/positions')]);
  if (!active(ctx)) return;
  const params = new URLSearchParams(location.hash.split('?')[1] || '');
  const employeeId = params.get('employeeId') || '', kind = params.get('type') || 'probation';
  const people = employees.items.filter(item => item.employmentStatus === 'active');
  const transferTypes = ['probation', 'transfer', 'departure'].map(id => ({ id, name: types[id] }));
  const formHtml = '<form id="personnel-form"><div class="form-grid">' + select('employeeId', '员工', people.map(item => ({ id: item.id, name: item.displayName + ' · ' + item.employeeNumber })), employeeId) + select('type', '申请类型', transferTypes, kind) + field('effectiveDate', '生效日期（上海时区）', '<input id="effectiveDate" name="effectiveDate" type="date" value="' + companyDate() + '" required>', '未来日期审批通过后处于待生效；到期后由人事显式执行。') + '<div data-transfer>' + select('departmentId', '目标部门', departments.items.filter(item => item.active)) + '</div><div class="field" data-transfer><label for="positionId">目标岗位</label><select id="positionId" name="positionId"><option value="">请选择目标部门</option></select></div><div class="full">' + field('comment', '申请说明', '<textarea id="comment" name="comment" maxlength="1000"></textarea>') + '</div></div>' + formError() + '<div class="form-actions">' + link('personnel', '取消') + '<button class="btn btn-primary" type="submit">提交申请</button></div></form>';
  ctx.show(heading('新建人事申请', policy, link('personnel', '返回申请列表'), '人事中心') + '<section class="card"><div class="card-body">' + (people.length ? formHtml : empty('暂无可办理的在职员工', '先完成入职审批并建立员工档案。')) + '</div></section>');
  if (!people.length) return;
  const form = ctx.page.querySelector('#personnel-form');
  function updatePositions() {
    const items = positions.items.filter(item => item.departmentId === form.elements.departmentId.value);
    form.elements.positionId.innerHTML = '<option value="">请选择岗位</option>' + items.map(item => '<option value="' + e(item.id) + '">' + e(item.name) + '</option>').join('');
  }
  function updateType() {
    const transfer = form.elements.type.value === 'transfer';
    form.querySelectorAll('[data-transfer]').forEach(item => { item.hidden = !transfer; });
    form.elements.departmentId.required = transfer; form.elements.positionId.required = transfer;
  }
  function updateEmployee() {
    const employee = people.find(item => item.id === form.elements.employeeId.value);
    form.elements.effectiveDate.min = employee?.startDate || '';
  }
  form.elements.departmentId.addEventListener('change', updatePositions);
  form.elements.type.addEventListener('change', updateType);
  form.elements.employeeId.addEventListener('change', updateEmployee);
  updateType(); updateEmployee(); updatePositions();
  bindForm(form, async data => {
    const type = data.get('type');
    const item = await api('/personnel/requests', { method: 'POST', body: { type, employeeId: data.get('employeeId'), effectiveDate: data.get('effectiveDate'), comment: String(data.get('comment') || '').trim(), ...(type === 'transfer' ? { departmentId: data.get('departmentId'), positionId: data.get('positionId') } : {}) } });
    if (!active(ctx)) return;
    toast('人事申请已提交，需由其他人事或管理员审批'); ctx.go('personnel/' + item.id);
  });
}

async function requestDetail(ctx, kind, id) {
  const item = await api('/approvals/tasks/' + encodeURIComponent(kind) + '/' + encodeURIComponent(id));
  if (!active(ctx)) return;
  const values = [['员工', item.displayName + ' · ' + item.employeeNumber], ['申请类型', types[item.type]], ['生效日期', item.effectiveDate || item.startDate], ['申请人', item.createdByName], ['申请时间', dateTime(item.createdAt)], ['申请说明', item.kind === 'personnel' ? item.comment : null], ['审批人', item.decidedByName], ['审批时间', item.decidedAt ? dateTime(item.decidedAt) : null], ['审批意见', item.decisionComment ?? item.comment], ['实际生效', item.appliedAt ? dateTime(item.appliedAt) : null]];
  if (item.before) values.push(['原部门 / 岗位', item.before.departmentName + ' / ' + item.before.positionName]);
  if (item.type === 'transfer') values.push(['目标部门 / 岗位', item.departmentName + ' / ' + item.positionName]);
  if (item.type === 'onboarding') values.push(['部门 / 岗位', item.departmentName + ' / ' + item.positionName]);
  const form = item.canDecide ? '<form id="lifecycle-decision">' + field('comment', '审批意见', '<textarea id="comment" name="comment" maxlength="1000"></textarea>') + formError() + '<div class="form-actions"><button type="submit" name="action" value="reject" class="btn btn-danger">驳回</button><button type="submit" name="action" value="approve" class="btn btn-primary">同意' + (item.effectiveDate && item.effectiveDate > companyDate() ? '并排期待生效' : '并办理') + '</button></div></form>' : '<p class="muted">' + (item.status === 'submitted' ? '申请人不能审批自己的申请，请由其他人事或管理员处理。' : '此申请当前无待审批操作。') + '</p>';
  const error = item.failure ? '<div class="alert error" role="alert">生效失败：' + e(item.failure) + ' 员工信息未按本申请更改，请核对后重新提交。</div>' : '';
  ctx.show(heading(types[item.type] + '申请详情', item.employeeNumber + ' · ' + (statuses.find(value => value[0] === item.status)?.[1] || item.status), link('approvals', '返回统一审批') + (item.employeeId ? link('employees/' + item.employeeId, '员工档案') : ''), '人事中心') + '<div class="alert info">' + e(item.approvalPolicy || policy) + '</div>' + error + '<div class="detail-grid"><section class="card"><div class="card-header"><h2>申请信息</h2>' + state(item.status) + '</div><div class="card-body">' + details(values) + '</div></section><section class="card"><div class="card-header"><h2>审批处理</h2></div><div class="card-body">' + form + '</div></section></div>');
  const formElement = ctx.page.querySelector('#lifecycle-decision');
  if (formElement) bindForm(formElement, async (data, event) => {
    const action = event.submitter?.value;
    if (!['approve', 'reject'].includes(action)) throw new Error('请选择同意或驳回。');
    const comment = String(data.get('comment') || '').trim();
    if (kind === 'onboarding' && comment.length > 500) throw new Error('入职审批意见不能超过 500 字。');
    const endpoint = kind === 'onboarding' ? '/onboarding-requests/' : '/personnel/requests/';
    const result = await api(endpoint + encodeURIComponent(id) + '/decision', { method: 'POST', body: { action, comment } });
    if (!active(ctx)) return;
    toast(result.status === 'failed' ? '审批通过，但生效失败；请核对失败原因。' : '审批已处理'); await ctx.refresh();
  });
}

function accountModal(ctx, account, password) {
  if (!active(ctx)) return;
  const options = (ctx.user.role === 'admin' ? Object.keys(roles) : ['manager', 'knowledge_editor', 'employee']).map(id => ({ id, name: roles[id] }));
  const content = '<form id="account-setting-form"><p class="field-help">' + e(account.username) + (account.displayName ? ' · ' + e(account.displayName) : '') + '</p>' + (password ? input('password', '新密码', { type: 'password', min: 12, max: 256, autocomplete: 'new-password', help: '至少 12 位；保存后撤销该账号所有会话。' }) + input('confirmPassword', '再次输入新密码', { type: 'password', min: 12, max: 256, autocomplete: 'new-password' }) : select('role', '账号角色', options, account.role) + '<div class="field"><label class="check-label"><input type="checkbox" name="active" value="true" ' + (account.active ? 'checked' : '') + ' ' + (account.isCurrent ? 'disabled' : '') + '>启用账号</label><p class="field-help">角色或状态变更会立即撤销所有会话。离职账号不能重新启用；不能停用自己或移除最后一个管理员。</p></div>') + formError() + '<div class="dialog-actions"><button type="button" class="btn" data-cancel>取消</button><button type="submit" class="btn btn-primary">保存变更</button></div></form>';
  modal(password ? '管理员重置密码' : '账号状态与角色', content, (dialog, close) => {
    const form = dialog.querySelector('#account-setting-form'); form.querySelector('[data-cancel]').onclick = close;
    bindForm(form, async data => {
      if (password && data.get('password') !== data.get('confirmPassword')) throw new Error('两次输入的新密码不一致。');
      await api('/admin/users/' + encodeURIComponent(account.id) + (password ? '/reset-password' : ''), { method: password ? 'POST' : 'PATCH', body: password ? { password: data.get('password') } : { role: data.get('role'), active: account.isCurrent ? account.active : data.get('active') === 'true' } });
      if (!currentModal(ctx, dialog, form)) return;
      close();
      if (account.isCurrent && (password || data.get('role') !== account.role)) { relogin('账号信息已更新，请重新登录。'); return; }
      toast('账号变更已保存'); await ctx.refresh();
    });
  });
}

async function accounts(ctx) {
  const result = await api('/admin/users');
  if (!active(ctx)) return;
  ctx.show(heading('账号与权限', '按角色维护账号状态、密码与会话；账号和员工档案分别管理。', '', '系统管理') + '<section class="card"><div id="list-region"></div></section>');
  mountTable({ title: '账号列表', columns: ['账号 / 员工', '角色', '状态', '有效会话', '操作'], rows: result.items.map(item => ({ ...item, status: item.active ? 'active' : 'disabled', search: [item.username, item.displayName, item.employeeNumber, roles[item.role]].join(' ') })), statuses: [['active', '启用'], ['disabled', '停用']], search: '账号、员工或角色', row: item => cells(['<strong>' + e(item.username) + '</strong><div class="muted small">' + e(item.displayName || '未关联员工') + ' ' + e(item.employeeNumber || '') + '</div>', e(roles[item.role] || item.role), badge(item.active ? 'approved' : 'rejected', item.active ? '启用' : '停用'), e(item.sessionCount), '<div class="inline">' + (item.canManage ? button('edit-account', '状态 / 角色', 'btn btn-small', 'data-user-id="' + e(item.id) + '"') + button('revoke-account', '撤销会话', 'btn btn-small', 'data-user-id="' + e(item.id) + '"') : '<span class="muted">无管理权限</span>') + (item.canResetPassword ? button('reset-account', '重置密码', 'btn btn-small', 'data-user-id="' + e(item.id) + '"') : '') + '</div>']) });
  ctx.page.addEventListener('click', async event => {
    const control = event.target.closest('[data-user-id]'); if (!control || !active(ctx)) return;
    const account = result.items.find(item => item.id === control.dataset.userId); if (!account) return;
    if (control.dataset.action === 'edit-account') accountModal(ctx, account, false);
    else if (control.dataset.action === 'reset-account') accountModal(ctx, account, true);
    else if (control.dataset.action === 'revoke-account') {
      control.disabled = true;
      try {
        const response = await api('/admin/users/' + encodeURIComponent(account.id) + '/revoke-sessions', { method: 'POST', body: {} });
        if (!active(ctx)) return;
        if (account.isCurrent) { relogin('当前账号的会话已撤销，请重新登录。'); return; }
        toast('已撤销 ' + response.revoked + ' 个会话'); await ctx.refresh();
      } catch (error) { if (active(ctx)) { toast(error.message); control.disabled = false; } }
    }
  });
}

async function settings(ctx) {
  if (!active(ctx)) return;
  ctx.show(heading('个人设置', '修改密码后，所有设备上的会话立即失效。', '', '账号安全') + '<section class="card"><div class="card-header"><h2>修改密码</h2></div><div class="card-body"><form id="change-password-form">' + input('currentPassword', '当前密码', { type: 'password', max: 256, autocomplete: 'current-password' }) + input('newPassword', '新密码', { type: 'password', min: 12, max: 256, autocomplete: 'new-password', help: '至少 12 位，须与当前密码不同。' }) + input('confirmPassword', '再次输入新密码', { type: 'password', min: 12, max: 256, autocomplete: 'new-password' }) + formError() + '<div class="form-actions"><button class="btn btn-primary" type="submit">修改密码并重新登录</button></div></form></div></section>');
  bindForm(ctx.page.querySelector('#change-password-form'), async data => {
    if (data.get('newPassword') !== data.get('confirmPassword')) throw new Error('两次输入的新密码不一致。');
    await api('/auth/change-password', { method: 'POST', body: { currentPassword: data.get('currentPassword'), newPassword: data.get('newPassword') } });
    if (!active(ctx)) return;
    relogin('密码已修改，请使用新密码重新登录。');
  });
}

export async function renderLifecycle(ctx, parts) {
  const route = parts[0];
  if (!['personnel', 'approvals', 'accounts', 'settings'].includes(route)) return false;
  if (!active(ctx)) return true;
  if (route !== 'settings' && !['admin', 'hr'].includes(ctx.user.role)) { ctx.show(heading('无访问权限', '此页面需要人事或管理员权限。', link('home', '返回工作台'))); return true; }
  try {
    if (route === 'settings') await settings(ctx);
    else if (route === 'accounts') await accounts(ctx);
    else if (route === 'personnel' && parts[1] === 'new') await newRequest(ctx);
    else if (route === 'personnel' && parts[1]) await requestDetail(ctx, 'personnel', parts[1]);
    else if (route === 'approvals' && parts.length >= 3) await requestDetail(ctx, parts[1], parts[2]);
    else if (route === 'approvals' && parts[1]) await requestDetail(ctx, 'personnel', parts[1]);
    else await listRequests(ctx, route === 'approvals');
  } catch (error) { if (active(ctx)) ctx.show(heading('暂时无法加载', '请检查请求后重试。', link('home', '返回工作台')) + '<div class="alert error" role="alert">' + e(error.message) + '</div>'); }
  return true;
}
