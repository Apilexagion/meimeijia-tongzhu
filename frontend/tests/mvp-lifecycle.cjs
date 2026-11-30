const assert = require('node:assert/strict');

module.exports = async function lifecycleQA(ctx) {
  const { qa, base, password, ok, open, login, visibleText, browserApi, capture, ids } = ctx;
  const adminPassword = 'Tongzhu-QA-Admin-2026';
  const today = await qa.eval(() => new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Shanghai', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date()));
  async function externalSession(username, pw) {
    const response = await fetch(base + '/api/v1/auth/sessions', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ username, password: pw }) });
    assert.equal(response.status, 201);
    const cookie = response.headers.getSetCookie().map(value => value.split(';')[0]).join('; ');
    return () => fetch(base + '/api/v1/auth/me', { headers: { Cookie: cookie } });
  }
  async function newPersonnel(type, extra = {}) {
    await open('personnel/new?employeeId=' + ids.employeeId + '&type=' + type, '新建人事申请');
    ok('人事申请预选员工与类型 ' + type, await qa.eval((employeeId, type) => document.querySelector('#employeeId').value === employeeId && document.querySelector('#type').value === type, ids.employeeId, type));
    await qa.form({ '#effectiveDate': today, '#comment': '纯虚构生命周期验收', ...extra });
    await qa.click('#personnel-form button[type=submit]');
    await qa.waitFor('location.hash.startsWith("#personnel/") && !location.hash.includes("new") && Boolean(document.querySelector("#page h1"))');
    await visibleText('待审批');
    return qa.eval(() => location.hash.split('/').at(-1));
  }
  async function approvePersonnel(id, title) {
    await login('qa_admin', adminPassword);
    await open('approvals/personnel/' + id, title + '申请详情');
    await qa.fill('#lifecycle-decision #comment', '他人审批，资料已核对');
    await qa.click('#lifecycle-decision button[value=approve]');
    await visibleText('已生效');
  }
  async function accountRow(action) {
    await qa.waitFor('Boolean(document.querySelector("#list-search"))');
    await qa.fill('#list-search', 'qa_employee');
    await qa.click('[data-action=' + action + ']');
    if (action !== 'revoke-account') await qa.waitFor('document.querySelector("#dialog").open');
  }
  async function saveAccount() {
    await qa.click('#account-setting-form button[type=submit]');
    await qa.waitFor('!document.querySelector("#dialog").open');
    await qa.waitFor('Boolean(document.querySelector("#list-search"))');
  }

  const probation = await newPersonnel('probation');
  ok('人事申请人无自批表单', await qa.eval(() => !document.querySelector('#lifecycle-decision')));
  const self = await browserApi('/personnel/requests/' + probation + '/decision', 'POST', { action: 'approve' });
  ok('人员变更服务端拒绝自批', self.status === 422);
  await capture('mvp-probation-submitted');
  await approvePersonnel(probation, '转正');
  await open('employees/' + ids.employeeId, '员工档案');
  await visibleText('已转正');
  ok('转正维持在职并追加历史', (await browserApi('/employees/' + ids.employeeId + '/employment-history')).data.items.some(item => item.type === 'probation' && item.after.probationStatus === 'regular'));
  await capture('mvp-probation-history');

  await open('organization', '部门与岗位');
  await qa.click('[data-action=add-department]'); await qa.fill('#organization-form #name', '生命周期目标部'); await qa.click('#organization-form button[type=submit]');
  await qa.waitFor('!document.querySelector("#dialog").open'); await visibleText('生命周期目标部');
  await qa.click('[data-action=add-position]'); await qa.fill('#organization-form #name', '生命周期目标岗');
  const newDepartment = (await browserApi('/departments')).data.items.find(item => item.name === '生命周期目标部').id;
  await qa.fill('#organization-form #departmentId', newDepartment); await qa.click('#organization-form button[type=submit]');
  await qa.waitFor('!document.querySelector("#dialog").open'); await visibleText('生命周期目标岗');
  const newPosition = (await browserApi('/positions')).data.items.find(item => item.name === '生命周期目标岗').id;
  const employeeSession = await externalSession('qa_employee', password);
  await login('qa_hr');
  const transfer = await newPersonnel('transfer', { '#departmentId': newDepartment, '#positionId': newPosition });
  await approvePersonnel(transfer, '部门岗位异动');
  ok('异动立即撤销员工旧会话', (await employeeSession()).status === 401);
  await open('employees/' + ids.employeeId, '员工档案'); await visibleText('生命周期目标部');
  const history = (await browserApi('/employees/' + ids.employeeId + '/employment-history')).data;
  ok('异动历史保留原岗与目标岗', history.items.some(item => item.type === 'transfer' && item.before.departmentName === '联调设计部' && item.after.departmentName === '生命周期目标部') && history.items[0].type === 'onboarding');
  await capture('mvp-transfer-history');

  await open('approvals', '统一审批待办');
  await visibleText('联调员工');
  ok('统一审批聚合入职转正异动', await qa.eval(() => { const text = document.querySelector('#page').innerText; return text.includes('入职') && text.includes('转正') && text.includes('部门岗位异动'); }));
  await qa.click('[data-action=apply-due]');
  await qa.waitFor('document.querySelector("#toast").textContent.includes("生效 0 项")');
  ok('显式到期执行幂等且显示日期', await qa.eval(() => document.querySelector('#toast').textContent.includes('生效 0 项')));

  await open('accounts', '账号与权限');
  const disabledSession = await externalSession('qa_employee', password);
  await accountRow('edit-account'); await qa.fill('#account-setting-form input[name=active]', false); await saveAccount();
  ok('账号停用撤销会话', (await disabledSession()).status === 401);
  await accountRow('edit-account'); await qa.fill('#account-setting-form input[name=active]', true); await saveAccount();
  await accountRow('edit-account'); await qa.fill('#account-setting-form #role', 'manager'); await saveAccount();
  ok('账号角色可更新', (await browserApi('/admin/users')).data.items.find(item => item.username === 'qa_employee').role === 'manager');
  await accountRow('edit-account'); await qa.fill('#account-setting-form #role', 'employee'); await saveAccount();
  const revokedSession = await externalSession('qa_employee', password);
  await accountRow('revoke-account');
  await qa.waitFor('document.querySelector("#toast").textContent.includes("已撤销")');
  ok('管理员可单独撤销会话', (await revokedSession()).status === 401);
  await qa.waitFor('Boolean(document.querySelector("#list-search"))');
  await capture('mvp-account-management');
  const resetPassword = password + '-reset';
  await accountRow('reset-account'); await qa.form({ '#account-setting-form #password': resetPassword, '#account-setting-form #confirmPassword': resetPassword }); await saveAccount();
  await login('qa_employee', resetPassword);
  await open('settings', '个人设置');
  const ownPassword = password + '-own';
  await qa.form({ '#currentPassword': resetPassword, '#newPassword': ownPassword, '#confirmPassword': ownPassword });
  await capture('mvp-password-settings');
  await qa.click('#change-password-form button[type=submit]'); await qa.waitFor('Boolean(document.querySelector("#login-form"))');
  ok('本人改密撤销会话并返回登录', await qa.eval(() => document.body.innerText.includes('密码已修改')));
  await login('qa_employee', ownPassword);
  const ownForbidden = await browserApi('/admin/users'); ok('普通员工不能读账号目录', ownForbidden.status === 403);

  const leavingSession = await externalSession('qa_employee', ownPassword);
  await login('qa_hr');
  const departure = await newPersonnel('departure');
  await approvePersonnel(departure, '离职');
  ok('离职撤销会话', (await leavingSession()).status === 401);
  const account = (await browserApi('/admin/users')).data.items.find(item => item.username === 'qa_employee');
  ok('离职原子停用员工档案与账号', !account.active && account.employmentStatus === 'departed');
  const reenable = await browserApi('/admin/users/' + account.id, 'PATCH', { active: true }); ok('离职账号不能重新启用', reenable.status === 409);
  await open('employees/' + ids.employeeId, '员工档案'); await visibleText('已离职');
  const records = (await browserApi('/employees/' + ids.employeeId + '/learning-records')).data.items;
  ok('离职后历史阅读证据仍保留', records.length === 2);
  const refused = await fetch(base + '/api/v1/auth/sessions', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ username: 'qa_employee', password: ownPassword }) });
  ok('离职账号登录被拒绝', refused.status === 401);
  await capture('mvp-departure-history');
  ok('生命周期页面无横向溢出', await qa.eval(() => document.documentElement.scrollWidth <= innerWidth + 1));
  return { probation, transfer, departure };
};
