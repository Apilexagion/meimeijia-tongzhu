// CSRF is held in memory; the browser sends the HttpOnly session cookie.
let csrfToken = '', sessionEpoch = 0;
export function setSession(user) { csrfToken = user?.csrfToken || ''; sessionEpoch++; }
export class ApiError extends Error {
  constructor(message, status, fields = []) { super(message); this.status = status; this.fields = fields; }
}
const fieldNames = { username: '用户名', password: '密码', title: '标题', markdown: '正文', name: '名称', startDate: '入职日期', employeeNumber: '工号', displayName: '姓名', departmentId: '部门', positionId: '岗位', comment: '审批意见' };
export async function api(path, { method = 'GET', body } = {}) {
  const requestEpoch = sessionEpoch;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 20000);
  try {
    const response = await fetch(`/api/v1${path}`, {
      method, credentials: 'same-origin', cache: 'no-store', signal: controller.signal,
      headers: { Accept: 'application/json', ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}), ...(method !== 'GET' && csrfToken ? { 'X-CSRF-Token': csrfToken } : {}) },
      ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
    });
    const data = response.status === 204 ? null : await response.json();
    if (!response.ok) {
      const fields = Array.isArray(data?.detail) ? data.detail.map(x => x.loc?.at(-1)).filter(Boolean) : [];
      const message = typeof data?.detail === 'string' ? data.detail : fields.length ? `请检查${[...new Set(fields.map(x => fieldNames[x] || x))].join('、')}的格式与长度。` : `请求失败（${response.status}），请稍后重试。`;
      if (path !== '/auth/sessions' && path !== '/auth/me' && requestEpoch === sessionEpoch && (response.status === 401 || (response.status === 403 && message.includes('CSRF')))) {
        setSession(null); window.dispatchEvent(new CustomEvent('session-expired', { detail: message }));
      }
      throw new ApiError(message, response.status, fields);
    }
    return data;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    throw new ApiError(error.name === 'AbortError' ? '请求超时，请检查网络后重试。' : '暂时无法连接服务，请检查网络后重试。', 0);
  } finally { clearTimeout(timer); }
}
