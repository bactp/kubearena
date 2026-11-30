// API client. Pure: all I/O goes through an injected fetch so it can be unit-tested.

export class ApiError extends Error {
  constructor(status, code, detail) {
    super(detail || code || `HTTP ${status}`);
    this.name = 'ApiError';
    this.status = status;
    this.code = code || 'error';
    this.detail = detail || '';
  }
}

export function createApi({ fetchImpl, onUnauthenticated = () => {}, base = '' } = {}) {
  const doFetch = fetchImpl || ((...a) => globalThis.fetch(...a));

  async function request(method, path, body) {
    const init = { method, credentials: 'same-origin', headers: { Accept: 'application/json' } };
    if (body !== undefined) {
      init.headers['Content-Type'] = 'application/json';
      init.body = JSON.stringify(body);
    }
    let res;
    try {
      res = await doFetch(base + path, init);
    } catch (e) {
      throw new ApiError(0, 'network', e && e.message ? e.message : 'network error');
    }
    let text = '';
    try { text = await res.text(); } catch { /* ignore */ }
    let data = null;
    if (text) { try { data = JSON.parse(text); } catch { data = null; } }
    if (res.status === 401) {
      onUnauthenticated();
      throw new ApiError(401, 'unauthenticated', 'Please sign in');
    }
    if (!res.ok) {
      throw new ApiError(res.status, (data && data.error) || 'error', (data && data.detail) || res.statusText || `HTTP ${res.status}`);
    }
    return data;
  }

  const q = (params) => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries(params || {})) if (v !== undefined && v !== null && v !== '') p.set(k, String(v));
    const s = p.toString();
    return s ? `?${s}` : '';
  };
  const sid = (id) => `/api/sessions/${encodeURIComponent(id)}`;

  return {
    request,
    me: () => request('GET', '/api/me'),
    config: () => request('GET', '/api/config'),
    scenarios: (params) => request('GET', `/api/scenarios${q(params)}`),
    scenario: (id) => request('GET', `/api/scenarios/${encodeURIComponent(id)}`),
    listSessions: () => request('GET', '/api/sessions'),
    getSession: (id) => request('GET', sid(id)),
    createSession: (body) => request('POST', '/api/sessions', body),
    check: (id, wait = false) => request('POST', `${sid(id)}/check`, { wait }),
    hint: (id, n) => request('GET', `${sid(id)}/hints/${n}`),
    solution: (id) => request('POST', `${sid(id)}/solution`),
    next: (id, scenarioId) => request('POST', `${sid(id)}/next`, { scenario_id: scenarioId }),
    restart: (id) => request('POST', `${sid(id)}/restart`),
    extend: (id) => request('POST', `${sid(id)}/extend`),
    remove: (id) => request('DELETE', sid(id)),
    progress: () => request('GET', '/api/progress'),
    learning: (lang) => request('GET', `/api/learning${q({ lang })}`),
    lesson: (id, lang) => request('GET', `/api/learning/${encodeURIComponent(id)}${q({ lang })}`),
    lessonDone: (id, done) => request('PUT', `/api/learning/${encodeURIComponent(id)}/done`, { done }),
    adminSessions: () => request('GET', '/api/admin/sessions'),
    adminDeleteSession: (id) => request('DELETE', `/api/admin/sessions/${encodeURIComponent(id)}`),
    adminUsers: () => request('GET', '/api/admin/users'),
    adminOverview: () => request('GET', '/api/admin/overview'),
    adminAudit: (limit) => request('GET', `/api/admin/audit${q({ limit })}`),
    adminExams: () => request('GET', '/api/admin/exams'),
    adminPatchUser: (u, body) => request('PATCH', `/api/admin/users/${encodeURIComponent(u)}`, body),
    adminBulkUsers: (body) => request('POST', '/api/admin/users/bulk', body),
    adminSetEnabled: (u, enabled) => request('PUT', `/api/admin/users/${encodeURIComponent(u)}/enabled`, { enabled }),
    passwordStatus: () => request('GET', '/api/me/password'),
    changePassword: (newPassword) => request('POST', '/api/me/password', { new_password: newPassword }),
    forgotPassword: (username, note) => request('POST', '/api/public/forgot', { username, note: note || '' }),
    adminPasswordRequests: () => request('GET', '/api/admin/password-requests'),
    adminResolveRequest: (id, reset) => request('POST', `/api/admin/password-requests/${id}/resolve`, { reset }),
    adminCapacity: () => request('GET', '/api/admin/capacity'),
    examTemplates: () => request('GET', '/api/exam-templates'),
    exams: () => request('GET', '/api/exams'),
    exam: (id) => request('GET', `/api/exams/${encodeURIComponent(id)}`),
    createExam: (template, seed) => request('POST', '/api/exams', { template, seed: seed === undefined ? null : seed }),
    examAction: (id, action) => request('POST', `/api/exams/${encodeURIComponent(id)}/${action}`),
    examFlag: (id, idx, flagged) => request('PUT', `/api/exams/${encodeURIComponent(id)}/questions/${idx}/flag`, { flagged }),
    examEvent: (id, kind) => request('POST', `/api/exams/${encodeURIComponent(id)}/events`, { kind }),
    resetMyProgress: () => request('DELETE', '/api/progress'),
    adminCreateUser: (body) => request('POST', '/api/admin/users', body),
    adminDeleteUser: (u) => request('DELETE', `/api/admin/users/${encodeURIComponent(u)}`),
    adminResetPassword: (u, password) => request('POST', `/api/admin/users/${encodeURIComponent(u)}/password`, { password }),
    adminSetAdmin: (u, admin) => request('POST', `/api/admin/users/${encodeURIComponent(u)}/admin`, { admin }),
    adminResetProgress: (u) => request('POST', `/api/admin/users/${encodeURIComponent(u)}/reset-progress`),
    // ---- Instructor Studio and the learner side of classes ----
    instStatus: () => request('GET', '/api/instructor/status'),
    instAudit: () => request('GET', '/api/instructor/audit'),
    instTemplates: () => request('GET', '/api/instructor/exam-templates'),
    instClasses: () => request('GET', '/api/classes'),
    instClass: (id) => request('GET', `/api/classes/${id}`),
    instCreateClass: (body) => request('POST', '/api/classes', body),
    instPatchClass: (id, body) => request('PATCH', `/api/classes/${id}`, body),
    instMembers: (id) => request('GET', `/api/classes/${id}/members`),
    instAddMembers: (id, text) => request('POST', `/api/classes/${id}/members`, { text }),
    instRemoveMember: (id, u) => request('DELETE', `/api/classes/${id}/members/${encodeURIComponent(u)}`),
    instStudents: (id) => request('GET', `/api/classes/${id}/students`),
    instStudent: (id, u) => request('GET', `/api/classes/${id}/students/${encodeURIComponent(u)}`),
    instSession: (id, u) => request('GET', `/api/classes/${id}/students/${encodeURIComponent(u)}/session`),
    instTerminate: (id, u) => request('POST', `/api/classes/${id}/students/${encodeURIComponent(u)}/session/terminate`),
    instResetProgress: (id, u) => request('POST', `/api/classes/${id}/students/${encodeURIComponent(u)}/reset-progress`),
    instPassword: (id, u) => request('POST', `/api/classes/${id}/students/${encodeURIComponent(u)}/password`),
    instExams: (id) => request('GET', `/api/classes/${id}/exams`),
    instAssignExam: (id, body) => request('POST', `/api/classes/${id}/exams`, body),
    instEditExam: (id, xid, body) => request('PATCH', `/api/classes/${id}/exams/${xid}`, body),
    instDeleteExam: (id, xid) => request('DELETE', `/api/classes/${id}/exams/${xid}`),
    instAttempts: (id, xid) => request('GET', `/api/classes/${id}/exams/${xid}/attempts`),
    instReport: (id, xid, eid) => request('GET', `/api/classes/${id}/exams/${xid}/attempts/${encodeURIComponent(eid)}`),
    instExportUrl: (id) => `${base}/api/classes/${id}/export.csv`,
    joinClass: (code) => request('POST', '/api/classes/join', { code }),
    myClasses: () => request('GET', '/api/me/classes'),
    myClassExams: () => request('GET', '/api/me/class-exams'),
    startClassExam: (classExamId) => request('POST', '/api/exams', { class_exam_id: classExamId }),
    // Admin Console (see views/admin/*.js)
    admStatus: () => request('GET', '/api/admin/console/status'),
    admOverview: () => request('GET', '/api/admin/console/overview'),
    admUser: (u) => request('GET', `/api/admin/console/users/${encodeURIComponent(u)}`),
    admSetRole: (u, role, on) => request('POST', `/api/admin/users/${encodeURIComponent(u)}/role`, { role, on }),
    admSessions: (state) => request('GET', `/api/admin/console/sessions${q({ state })}`),
    admSession: (id) => request('GET', `/api/admin/console/sessions/${encodeURIComponent(id)}`),
    admSessionAction: (id, action) => request('POST', `/api/admin/console/sessions/${encodeURIComponent(id)}/${action}`),
    admCleanupOrphans: () => request('POST', '/api/admin/console/orphans/cleanup'),
    admExamTemplates: () => request('GET', '/api/admin/console/exam-templates'),
    admExamAttempts: () => request('GET', '/api/admin/console/exam-attempts'),
    admInfra: () => request('GET', '/api/admin/console/infrastructure'),
    admContent: () => request('GET', '/api/admin/console/content'),
    admContentSet: (id, body) => request('PUT', `/api/admin/console/content/${encodeURIComponent(id)}`, body),
    admSettings: () => request('GET', '/api/admin/console/settings'),
    admAudit: (params) => request('GET', `/api/admin/console/audit${q(params)}`),
  };
}
