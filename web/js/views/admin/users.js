// Users and Access: accounts, roles (admin, instructor), cohorts, access dates, bulk creation, password requests, per-user detail.
import { h, clear, btn, icon, confirmDialog, toast } from '../../dom.js';
import { t } from '../../i18n.js';
import { badge, emptyState } from '../components.js';
import { day, when, csvCell, table, guard, form, label, openDialog, fmtDuration } from './common.js';

const genPassword = () => {
  const a = 'abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  return Array.from(crypto.getRandomValues(new Uint32Array(12)), (x) => a[x % a.length]).join('');
};

/** Account status as shown in the table: the first that applies. */
export function accountStatus(u, now = Date.now()) {
  if (u.in_idp === false) return 'notInIdp';
  if (u.blocked) return 'blocked';
  if (u.enabled === false) return 'disabled';
  if (u.access_until && Date.parse(u.access_until) < now) return 'expired';
  if (u.must_change_password) return 'mustChange';
  return 'active';
}

/** Rows for "prefix + count" bulk creation: prefix01 ... prefixNN. */
export function bulkNames(prefix, from, count) {
  const width = Math.max(2, String(from + count - 1).length);
  return Array.from({ length: count }, (_, i) => `${prefix}${String(from + i).padStart(width, '0')}`);
}

/** Rows from pasted text: "username[,email[,cohort]]" per line, blank lines and # comments skipped. */
export function parseUserList(text) {
  return String(text || '').split(/\r?\n/).map((l) => l.trim()).filter((l) => l && !l.startsWith('#')).map((l) => {
    const [username, email, cohort] = l.split(/[,;\t]/).map((x) => (x || '').trim());
    return { username: username.toLowerCase(), email: email || null, cohort: cohort || null };
  });
}

/** The roles an account holds, most powerful first: ['admin', 'instructor', 'learner']. */
export function rolesOf(u) {
  const r = new Set(u.roles || []);
  if (u.is_admin) r.add('admin');
  return ['admin', 'instructor'].filter((x) => r.has(x)).concat('learner');
}

const ROLE_TONE = { admin: 'st-solved', instructor: 'st-solved_assisted', learner: 'tag' };

export function usersModule(env) {
  const { api, ctx, reload } = env;
  const ui = { filter: { q: '', cohort: '', status: '' }, data: null };
  const manage = () => !!ctx.config.features.user_admin;

  function filteredUsers() {
    const { q, cohort, status } = ui.filter;
    const needle = q.trim().toLowerCase();
    return ui.data.users.filter((u) => (!needle || `${u.username} ${u.email || ''} ${u.note || ''}`.toLowerCase().includes(needle))
      && (!cohort || (cohort === '-' ? !u.cohort : u.cohort === cohort))
      && (!status || (status === 'admin' || status === 'instructor' ? rolesOf(u).includes(status) : accountStatus(u) === status)));
  }
  const cohortList = (id) => h('datalist', { id }, [...new Set(ui.data.users.map((u) => u.cohort).filter(Boolean))].map((c) => h('option', { value: c })));

  function render(root) {
    const users = ui.data.users;
    const cohorts = [...new Set(users.map((u) => u.cohort).filter(Boolean))].sort();
    const opt = (v, l, cur) => h('option', { value: v, selected: v === cur }, l);
    const search = h('input', { type: 'search', placeholder: t('admin.users.search'), 'aria-label': t('admin.users.search'), value: ui.filter.q, oninput: (e) => { ui.filter.q = e.target.value; renderRows(); } });
    const coh = h('select', { 'aria-label': t('admin.col.cohort'), onchange: (e) => { ui.filter.cohort = e.target.value; renderRows(); } }, opt('', t('admin.allCohorts'), ui.filter.cohort), opt('-', t('admin.noCohort'), ui.filter.cohort), cohorts.map((c) => opt(c, c, ui.filter.cohort)));
    const st = h('select', { 'aria-label': t('admin.col.status'), onchange: (e) => { ui.filter.status = e.target.value; renderRows(); } }, opt('', t('admin.anyStatus'), ui.filter.status),
      ['active', 'mustChange', 'blocked', 'disabled', 'expired'].map((k) => opt(k, t(`admin.status.${k}`), ui.filter.status)),
      ['admin', 'instructor'].map((k) => opt(k, t(`adm.role.${k}`), ui.filter.status)));
    const count = h('span', { class: 'muted small-text', role: 'status' });
    root.append(h('div', { class: 'row wrap adm-head' }, h('h2', {}, t('adm.mod.users'))),
      h('div', { class: 'row wrap admin-toolbar' }, search, coh, st, count, h('div', { class: 'spacer' }),
        manage() ? btn(t('admin.bulk'), { iconName: 'layers', onclick: bulkDialog }) : null, manage() ? btn(t('admin.newUser'), { iconName: 'plus', cls: 'primary', onclick: newUser }) : null),
      h('p', { class: 'muted small-text' }, manage() ? t('admin.users.idpNote') : t('admin.users.idpOff')));
    root.append(requestsBlock());
    const holder = h('div', { class: 'adm-users' });
    root.append(holder);
    function renderRows() {
      const rows = filteredUsers();
      count.textContent = t('admin.users.count', { n: rows.length, total: users.length });
      clear(holder).append(rows.length ? table([t('admin.col.user'), t('admin.col.cohort'), t('adm.col.roles'), t('admin.col.status'), t('admin.col.until'), t('admin.col.solved'), t('admin.col.sessions'), t('admin.col.seen'), ''],
        rows.map(userRow), 'users-table') : emptyState(t('admin.users.none')));
    }
    renderRows();
  }

  function requestsBlock() {
    const reqs = ui.data.requests || [];
    if (!reqs.length) return h('span');
    return h('section', { class: 'card pw-requests' }, h('h3', {}, icon('warn'), t('admin.pw.title')),
      table([t('admin.pw.col.typed'), t('admin.pw.col.account'), t('admin.pw.col.note'), t('admin.col.created'), ''], reqs.map((x) => h('tr', {}, h('td', {}, h('code', {}, x.typed)),
        h('td', {}, x.account || h('span', { class: 'muted' }, t('admin.pw.notfound'))), h('td', { class: 'muted' }, x.note || ''), h('td', {}, when(x.created_at)),
        h('td', { class: 'actions-cell' }, h('div', { class: 'row' }, btn(t('admin.pw.reset'), { cls: 'small primary', disabled: !x.account || !manage(), onclick: () => resolveRequest(x, true) }), btn(t('admin.pw.dismiss'), { cls: 'small', onclick: () => resolveRequest(x, false) })))))));
  }
  async function resolveRequest(x, reset) {
    if (reset && !(await confirmDialog(t('admin.password.title'), t('admin.password.body', { u: x.account }), t('admin.act.password')))) return;
    const r = await guard(() => api.adminResolveRequest(x.id, reset));
    if (r && r.reset) showSecret(t('admin.pw.done'), [{ username: r.username, password: r.password }]);
    if (r) reload();
  }

  function userRow(u) {
    const me = u.username === ctx.me.username;
    const stat = accountStatus(u);
    const tone = { active: 'tag', mustChange: 'st-attempted', blocked: 'state-INVALID', disabled: 'state-INVALID', expired: 'state-INVALID', notInIdp: 'st-attempted' }[stat];
    const roles = rolesOf(u);
    return h('tr', {}, h('td', {}, h('button', { type: 'button', class: 'adm-link', onclick: () => detail(u) }, u.username), me ? h('span', { class: 'muted' }, ` ${t('admin.you')}`) : '', h('div', { class: 'muted small-text' }, u.email || ''), u.note ? h('div', { class: 'muted small-text', title: u.note }, `✎ ${u.note.slice(0, 40)}`) : null),
      h('td', {}, u.cohort || h('span', { class: 'muted' }, '-')),
      h('td', {}, h('div', { class: 'adm-roles' }, roles.map((r) => badge(r === 'admin' && u.admin_by_config ? t('admin.role.adminConfig') : t(`adm.role.${r}`), ROLE_TONE[r])))),
      h('td', {}, badge(t(`admin.status.${stat}`), tone), u.active_session ? h('div', { class: 'muted small-text' }, t('admin.inSession'), ' ', h('code', {}, u.active_session)) : null),
      h('td', {}, u.access_until ? day(u.access_until) : h('span', { class: 'muted' }, '-')),
      h('td', {}, String(u.solved || 0)), h('td', {}, String(u.sessions_total || 0)), h('td', {}, when(u.last_seen_at)), h('td', { class: 'actions-cell' }, userMenu(u, me)));
  }
  function userMenu(u, me) {
    const items = [['adm.act.detail', () => detail(u), false], ['admin.act.edit', () => editUser(u), false]];
    if (manage() && u.in_idp !== false) {
      items.push(['admin.act.password', () => resetPassword(u), false]);
      items.push([u.enabled === false ? 'admin.act.enable' : 'admin.act.disable', () => setEnabled(u, u.enabled === false), false, me && u.enabled !== false]);
      if (!u.admin_by_config && !me) items.push([u.is_admin ? 'admin.act.unadmin' : 'admin.act.admin', () => setAdmin(u, !u.is_admin), false]);
      const inst = (u.roles || []).includes('instructor');
      items.push([inst ? 'adm.act.takeInstructor' : 'adm.act.giveInstructor', () => setInstructor(u, !inst), false]);
    }
    items.push(['admin.act.progress', () => resetProgress(u), false]);
    if (!me) items.push(['admin.act.delete', () => delUser(u), true]);
    const d = h('details', { class: 'rowmenu' }, h('summary', { class: 'btn small' }, t('admin.actions'), ' ▾'),
      h('div', { class: 'rowmenu-body' }, items.filter((i) => !i[3]).map(([k, fn, danger]) => h('button', { type: 'button', class: danger ? 'danger' : '', onclick: () => { d.open = false; fn(); } }, t(k)))));
    return d;
  }

  // ---- detail drawer ----
  async function detail(u) {
    const body = h('div', { class: 'adm-drawer-body' }, h('p', { class: 'muted' }, t('common.loading')));
    const dlg = h('dialog', { class: 'adm-drawer', 'aria-label': u.username },
      h('div', { class: 'row adm-drawer-head' }, h('h3', {}, u.username), h('div', { class: 'spacer' }), btn(t('adm.close'), { cls: 'small', onclick: () => dlg.close() })), body);
    dlg.addEventListener('click', (e) => { if (e.target === dlg) dlg.close(); });
    openDialog(dlg);
    try {
      const d = await api.admUser(u.username);
      clear(body).append(
        h('div', { class: 'adm-facts' }, [[t('adm.col.roles'), rolesOf(u).map((r) => t(`adm.role.${r}`)).join(', ')], [t('admin.col.cohort'), d.cohort || '-'], [t('admin.col.until'), d.access_until ? day(d.access_until) : '-'],
          [t('admin.col.seen'), when(d.last_seen_at)], [t('adm.detail.solved'), `${d.solved} / ${d.attempted}`], [t('admin.note'), d.note || '-']].map(([k, v]) => h('div', {}, h('div', { class: 'muted small-text' }, k), h('div', {}, v)))),
        h('h4', {}, t('adm.detail.sessions')), d.sessions.length ? table([t('admin.col.scenario'), t('admin.col.type'), t('admin.col.state'), t('admin.col.created'), t('adm.col.latency')],
          d.sessions.map((s) => h('tr', {}, h('td', {}, s.task || s.scenario_id || '-', h('div', { class: 'muted small-text' }, h('code', {}, s.id))), h('td', {}, s.type), h('td', {}, badge(s.state, `state-${s.state}`)), h('td', {}, when(s.created_at)), h('td', {}, fmtDuration(s.provisioning_seconds))))) : h('p', { class: 'muted' }, t('adm.detail.none')),
        h('h4', {}, t('adm.detail.exams')), d.exams.length ? table([t('admin.col.exam'), t('admin.col.state'), t('exam.score'), t('admin.col.created'), ''],
          d.exams.map((x) => h('tr', {}, h('td', {}, x.title), h('td', {}, badge(t(`exam.state.${x.state}`), `exstate-${x.state}`)), h('td', {}, x.score_pct == null ? '-' : `${x.score_pct} %`), h('td', {}, when(x.created_at)),
            h('td', {}, h('a', { href: `#/exam?id=${x.id}`, onclick: () => dlg.close() }, t('adm.report')))))) : h('p', { class: 'muted' }, t('adm.detail.none')),
        h('h4', {}, t('adm.detail.audit')), d.audit.length ? table([t('admin.col.when'), t('admin.col.actor'), t('admin.col.action'), t('admin.col.detail')],
          d.audit.map((a) => h('tr', {}, h('td', {}, when(a.ts)), h('td', {}, a.actor), h('td', {}, h('code', {}, a.action)), h('td', { class: 'muted' }, a.detail)))) : h('p', { class: 'muted' }, t('adm.detail.none')));
    } catch (e) { clear(body).append(h('p', { class: 'muted' }, e.status === 404 ? t('adm.detail.new') : e.message)); }
  }

  // ---- dialogs and actions ----
  function newUser() {
    const name = h('input', { name: 'username', required: true, autocomplete: 'off', pattern: '[a-z0-9][a-z0-9._\\-]{1,62}', placeholder: 'student01' });
    const email = h('input', { name: 'email', type: 'email', autocomplete: 'off', placeholder: t('admin.optional') });
    const pw = h('input', { name: 'password', required: true, minlength: '6', autocomplete: 'new-password', value: genPassword() });
    const adm = h('input', { type: 'checkbox', name: 'admin' });
    const cohort = h('input', { name: 'cohort', list: 'cohort-list', autocomplete: 'off', placeholder: t('admin.optional') });
    const until = h('input', { name: 'until', type: 'date' });
    form(t('admin.newUser'), [label(t('admin.col.user'), name), label('Email', email), label(t('admin.tempPassword'), h('div', { class: 'row' }, pw, btn(t('admin.generate'), { cls: 'small', onclick: () => { pw.value = genPassword(); } }))),
      label(t('admin.col.cohort'), cohort, cohortList('cohort-list')), label(t('admin.accessUntil'), until), h('label', { class: 'check' }, adm, ` ${t('admin.makeAdmin')}`)],
    async (dlg) => {
      const r = await api.adminCreateUser({ username: name.value, email: email.value || null, password: pw.value, admin: adm.checked });
      if (cohort.value || until.value) await api.adminPatchUser(r.username, { cohort: cohort.value, access_until: until.value });
      dlg.close(); showSecret(t('admin.created'), [{ username: r.username, password: pw.value }]); reload();
    }, t('admin.create'));
    name.focus();
  }
  function showSecret(title, rows) {
    const csv = () => ['username,password,email,cohort', ...rows.map((r) => [r.username, r.password, r.email || '', r.cohort || ''].map(csvCell).join(','))].join('\n');
    const dlg = h('dialog', { class: 'dlg wide' }, h('h3', {}, title), h('p', {}, t('admin.secret.note')),
      h('div', { class: 'secret scroll' }, table([t('admin.col.user'), t('admin.tempPassword')], rows.map((r) => h('tr', {}, h('td', {}, h('code', {}, r.username)), h('td', {}, h('code', {}, r.password)))))),
      h('div', { class: 'row end' }, btn(t('admin.copy'), { onclick: () => { if (navigator.clipboard) navigator.clipboard.writeText(csv()); toast(t('admin.copied')); } }),
        btn(t('admin.download'), { onclick: () => { const a = h('a', { href: URL.createObjectURL(new Blob([csv()], { type: 'text/csv' })), download: 'kubearena-accounts.csv' }); document.body.append(a); a.click(); a.remove(); } }),
        btn(t('admin.print'), { onclick: () => window.print() }), btn(t('admin.done'), { cls: 'primary', onclick: () => dlg.close() })));
    openDialog(dlg);
  }
  function bulkDialog() {
    const prefix = h('input', { value: 'student', pattern: '[a-z0-9][a-z0-9._\\-]{0,40}' });
    const from = h('input', { type: 'number', min: '0', value: '1' });
    const count = h('input', { type: 'number', min: '1', max: '200', value: '20' });
    const list = h('textarea', { rows: '6', placeholder: 'student01,student01@example.com,class-a\nstudent02' });
    const cohort = h('input', { list: 'cohort-list2', placeholder: 'class-a' });
    const until = h('input', { type: 'date' });
    const seg = (k) => h('button', { type: 'button', role: 'tab', 'aria-selected': String(mode === k), onclick: () => { mode = k; paint(); } }, t(`admin.bulk.${k}`));
    let mode = 'range';
    const modeBar = h('div', { class: 'seg', role: 'tablist' });
    const range = h('div', {}, label(t('admin.bulk.prefix'), prefix), h('div', { class: 'row' }, label(t('admin.bulk.from'), from), label(t('admin.bulk.count'), count)));
    const pasted = h('div', {}, label(t('admin.bulk.list'), list), h('p', { class: 'muted small-text' }, t('admin.bulk.listHint')));
    const preview = h('p', { class: 'muted small-text' });
    function names() { return mode === 'range' ? bulkNames(prefix.value.trim().toLowerCase(), Number(from.value) || 0, Math.min(200, Number(count.value) || 0)).map((username) => ({ username })) : parseUserList(list.value); }
    function paint() {
      clear(modeBar).append(seg('range'), seg('paste')); range.hidden = mode !== 'range'; pasted.hidden = mode !== 'paste';
      const us = names(); preview.textContent = us.length ? t('admin.bulk.preview', { n: us.length, first: us[0].username, last: us[us.length - 1].username }) : '';
    }
    for (const el of [prefix, from, count, list]) el.addEventListener('input', paint);
    form(t('admin.bulk'), [modeBar, range, pasted, preview, label(t('admin.col.cohort'), cohort, cohortList('cohort-list2')), label(t('admin.accessUntil'), until)], async (dlg) => {
      const us = names();
      if (!us.length) throw new Error(t('admin.bulk.empty'));
      const r = await api.adminBulkUsers({ users: us, cohort: cohort.value.trim(), access_until: until.value || null });
      dlg.close();
      if (r.created.length) showSecret(t('admin.bulk.done', { n: r.created.length }), r.created);
      if (r.failed.length) toast(t('admin.bulk.failed', { n: r.failed.length, who: r.failed.slice(0, 3).map((f) => f.username).join(', ') }), 'error');
      reload();
    }, t('admin.create'));
    paint();
  }
  function editUser(u) {
    const cohort = h('input', { value: u.cohort || '', list: 'cohort-list3', autocomplete: 'off' });
    const note = h('input', { value: u.note || '', maxlength: '500' });
    const until = h('input', { type: 'date', value: day(u.access_until) });
    const blocked = h('input', { type: 'checkbox', checked: !!u.blocked, disabled: u.username === ctx.me.username });
    form(`${t('admin.act.edit')}: ${u.username}`, [label(t('admin.col.cohort'), cohort, cohortList('cohort-list3')), label(t('admin.note'), note), label(t('admin.accessUntil'), until), h('p', { class: 'muted small-text' }, t('admin.accessUntilHint')),
      h('label', { class: 'check' }, blocked, ` ${t('admin.blocked')}`)], async (dlg) => {
      await api.adminPatchUser(u.username, { cohort: cohort.value, note: note.value, access_until: until.value, blocked: blocked.checked });
      dlg.close(); toast(t('admin.saved')); reload();
    }, t('admin.save'));
  }
  async function resetPassword(u) {
    if (!(await confirmDialog(t('admin.password.title'), t('admin.password.body', { u: u.username }), t('admin.act.password')))) return;
    const pw = genPassword();
    if (await guard(() => api.adminResetPassword(u.username, pw))) { showSecret(t('admin.password.done'), [{ username: u.username, password: pw }]); reload(); }
  }
  async function setEnabled(u, enabled) {
    if (!(await confirmDialog(t(enabled ? 'admin.enable.title' : 'admin.disable.title'), t(enabled ? 'admin.enable.body' : 'admin.disable.body', { u: u.username }), t(enabled ? 'admin.act.enable' : 'admin.act.disable')))) return;
    if (await guard(() => api.adminSetEnabled(u.username, enabled), t('admin.saved'))) reload();
  }
  async function setAdmin(u, admin) {
    if (!(await confirmDialog(t(admin ? 'admin.admin.titleOn' : 'admin.admin.titleOff'), t(admin ? 'admin.admin.bodyOn' : 'admin.admin.bodyOff', { u: u.username }), t(admin ? 'admin.act.admin' : 'admin.act.unadmin')))) return;
    if (await guard(() => api.adminSetAdmin(u.username, admin), t('admin.admin.saved'))) reload();
  }
  async function setInstructor(u, on) {
    if (!(await confirmDialog(t(on ? 'adm.role.giveTitle' : 'adm.role.takeTitle'), t(on ? 'adm.role.giveBody' : 'adm.role.takeBody', { u: u.username }), t(on ? 'adm.act.giveInstructor' : 'adm.act.takeInstructor')))) return;
    if (await guard(() => api.admSetRole(u.username, 'instructor', on), t('admin.admin.saved'))) reload();
  }
  async function resetProgress(u) {
    if (!(await confirmDialog(t('admin.progress.title'), t('admin.progress.body', { u: u.username }), t('admin.act.progress')))) return;
    const r = await guard(() => api.adminResetProgress(u.username));
    if (r) { toast(t('admin.progress.done', { u: u.username, a: r.progress_rows, b: r.checks })); reload(); }
  }
  async function delUser(u) {
    if (!(await confirmDialog(t('admin.delete.title'), t('admin.delete.body', { u: u.username }), t('admin.act.delete')))) return;
    if (await guard(() => api.adminDeleteUser(u.username), t('admin.delete.done', { u: u.username }))) reload();
  }

  return {
    async load() {
      const [users, requests] = await Promise.all([api.adminUsers(), api.adminPasswordRequests()]);
      ui.data = { users, requests };
      return ui.data;
    },
    render: (data, root) => render(root),
  };
}
