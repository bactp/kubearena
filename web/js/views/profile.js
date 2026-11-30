// Profile: who you are, your preferences (language), a snapshot of your progress and exams, and the account actions.
import { h, clear, btn, icon, confirmDialog, toast } from '../dom.js';
import { friendlyError, formatDuration } from '../state.js';
import { badge, errorBox } from './components.js';
import { t, LOCALES, getLang, setLang } from '../i18n.js';
import { hashParams } from '../router.js';

const day = (iso) => (iso ? new Date(iso).toLocaleDateString() : '-');
const when = (iso) => (iso ? new Date(iso).toLocaleString() : '-');

/** Headline numbers of the progress report (unique tasks, so a dual-profile task counts once). */
export function snapshot(progress, scenarios) {
  const open = scenarios.filter((s) => s.available !== false);
  const count = (st) => open.filter((s) => s.status === st).length;
  const act = progress.activity || [];
  const checks = act.reduce((a, d) => a + d.checks, 0), passes = act.reduce((a, d) => a + d.passes, 0);
  return { solved: count('solved') + count('solved_assisted'), total: open.length, passRate: checks ? Math.round((passes / checks) * 100) : null,
    seconds: (progress.scenarios || []).reduce((a, s) => a + (s.seconds_spent || 0), 0), activeDays: act.filter((d) => d.checks > 0).length };
}

export function createProfileView(ctx) {
  const { api, me, config } = ctx;
  const root = h('div', { class: 'page profile' });

  async function load() {
    clear(root).append(h('p', { class: 'muted pad' }, t('common.loading')));
    try {
      const [p, sc, exams, fresh, pw, myClasses] = await Promise.all([api.progress(), api.scenarios().catch(() => []), config.features.mock_exam ? api.exams().catch(() => []) : [], api.me(), api.passwordStatus().catch(() => ({ available: false })), api.myClasses().catch(() => [])]);
      render(fresh, snapshot(p, sc), exams, pw, myClasses);
      if (hashParams().get('pw')) { const el = root.querySelector('#pwbox'); if (el) { el.scrollIntoView(); const i = el.querySelector('input'); if (i) i.focus(); } }
    } catch (e) { clear(root).append(errorBox(e, load)); }
  }
  const tile = (value, label) => h('div', { class: 'kpi' }, h('div', { class: 'kpi-value' }, String(value)), h('div', { class: 'kpi-label' }, label));

  function render(u, snap, exams, pw, myClasses) {
    clear(root);
    const left = u.access_until ? t('profile.until', { d: day(u.access_until) }) : null;
    root.append(h('section', { class: 'card profile-head' }, h('span', { class: 'avatar big', 'aria-hidden': 'true' }, u.username.slice(0, 1).toUpperCase()),
      h('div', {}, h('h2', {}, u.username), h('div', { class: 'muted' }, u.email || t('profile.noEmail')),
        h('div', { class: 'row wrap' }, u.is_admin ? badge(t('shell.admin'), 'st-solved') : badge(t('admin.role.user'), 'tag'), u.cohort ? badge(u.cohort, 'tag') : null, left ? badge(left, 'st-attempted') : null)),
      h('div', { class: 'spacer' }), h('div', { class: 'muted small-text profile-dates' }, h('div', {}, t('profile.since', { d: day(u.created_at) })), h('div', {}, t('profile.seen', { d: when(u.last_seen_at) })))));

    root.append(h('h3', {}, t('profile.progress')), h('div', { class: 'kpis' }, tile(`${snap.solved} / ${snap.total}`, t('profile.solved')), tile(snap.passRate == null ? '-' : `${snap.passRate}%`, t('progress.passRate')),
      tile(formatDuration(snap.seconds), t('progress.time')), tile(snap.activeDays, t('profile.activeDays'))),
    h('div', { class: 'row' }, h('a', { class: 'btn', href: '#/progress' }, icon('layers'), t('profile.fullProgress')), h('a', { class: 'btn', href: '#/learning' }, icon('book'), t('profile.continue'))));

    const langs = h('div', { class: 'langlist', role: 'radiogroup', 'aria-label': t('common.language') }, Object.entries(LOCALES).map(([k, v]) => h('button', { type: 'button', role: 'radio', 'aria-checked': String(k === getLang()), class: `langbtn ${k === getLang() ? 'sel' : ''}`, onclick: () => setLang(k) }, v)));
    root.append(h('h3', {}, t('profile.preferences')), h('section', { class: 'card' }, h('div', { class: 'row wrap' }, h('strong', {}, t('common.language')), langs), h('p', { class: 'muted small-text' }, t('profile.langNote'))));

    if (config.features.mock_exam) {
      root.append(h('h3', {}, t('profile.exams')), exams.length ? h('div', { class: 'table-wrap' }, h('table', {}, h('tbody', {}, exams.slice(0, 5).map((x) => h('tr', {}, h('td', {}, x.title), h('td', {}, when(x.created_at)),
        h('td', {}, badge(t(`exam.state.${x.state}`), `exstate-${x.state}`)), h('td', {}, x.result ? `${x.result.score_pct} %` : ''), h('td', {}, h('a', { class: 'btn small', href: `#/exam?id=${x.id}` }, t('exam.open')))))))) : h('p', { class: 'muted' }, t('exam.noHistory')));
    }

    root.append(h('h3', {}, t('inst.me.title')), classesBlock(myClasses || []));

    root.append(h('h3', {}, t('profile.account')), h('section', { class: 'card', id: 'pwbox' }, passwordBlock(pw), h('div', { class: 'row wrap' }, h('a', { class: 'btn', href: '/auth/logout' }, icon('logout'), t('shell.logout')))),
      h('h3', {}, t('profile.resetTitle')), h('section', { class: 'card danger-zone' }, h('p', { class: 'muted small-text' }, t('profile.resetNote')),
        btn(t('progress.reset'), { cls: 'danger', iconName: 'undo', onclick: resetMine })));
  }

  /** The classes the learner belongs to, and a box to join one with the code from the instructor. */
  function classesBlock(list) {
    const code = h('input', { type: 'text', maxlength: '16', autocomplete: 'off', spellcheck: 'false', placeholder: 'ABCD2345', 'aria-label': t('inst.me.code'), class: 'inst-code-input' });
    const msg = h('div', { class: 'small-text', role: 'status', 'aria-live': 'polite' });
    const join = async () => {
      msg.className = 'small-text'; msg.textContent = '';
      if (!code.value.trim()) return;
      try {
        const r = await api.joinClass(code.value.trim());
        toast(t(r.joined ? 'grp.joined' : 'inst.me.already', { name: r.name }));
        if (r.joined) location.hash = '#/learning'; else load();
      } catch (e) { msg.className = 'small-text inst-err'; msg.textContent = e.status === 403 ? t('inst.me.off') : e.status === 404 ? t('inst.me.bad') : friendlyError(e); }
    };
    const rows = list.length ? h('ul', { class: 'inst-myclasses' }, list.map((c) => h('li', {}, h('strong', {}, c.name), ' ', c.owner ? h('span', { class: 'muted small-text' }, t('inst.me.owner', { name: c.owner })) : null,
      c.ends_at ? badge(t('inst.me.until', { d: day(c.ends_at) }), c.ended ? 'st-attempted' : 'tag') : null))) : h('p', { class: 'muted' }, t('inst.me.none'));
    const joinBox = config.features.class_self_join === false ? h('p', { class: 'muted small-text' }, t('inst.me.off'))
      : h('form', { class: 'inst-join', onsubmit: (e) => { e.preventDefault(); join(); } }, h('label', {}, h('strong', {}, t('inst.me.join')), code),
        btn(t('inst.me.joinBtn'), { cls: 'primary', type: 'submit' }), h('div', { class: 'muted small-text inst-join-hint' }, t('inst.me.hint')), msg);
    return h('section', { class: 'card' }, rows, joinBox);
  }

  /** Change the password here. After a fresh sign-in (the identity provider asks for it) the new password is set from the dashboard. */
  function passwordBlock(pw) {
    if (!pw || !pw.available) return h('p', { class: 'muted small-text' }, t('profile.pw.off'));
    const head = h('strong', {}, t('profile.pw.title'));
    if (pw.needs_reauth) {
      return h('div', {}, head, h('p', { class: 'muted small-text' }, t('profile.pw.reauthNote')),
        h('a', { class: 'btn', href: '/auth/reauth' }, icon('terminal'), t('profile.pw.confirm')));
    }
    const a = h('input', { type: 'password', autocomplete: 'new-password', minlength: '8', required: true });
    const b = h('input', { type: 'password', autocomplete: 'new-password', minlength: '8', required: true });
    const err = h('div', { class: 'alert error', hidden: true });
    const f = h('form', { class: 'form', onsubmit: async (e) => {
      e.preventDefault(); err.hidden = true;
      if (a.value !== b.value) { err.hidden = false; err.textContent = t('profile.pw.mismatch'); return; }
      try { await api.changePassword(a.value); a.value = b.value = ''; toast(t('profile.pw.done')); load(); }
      catch (ex) { err.hidden = false; err.textContent = friendlyError(ex); }
    } }, h('label', {}, t('profile.pw.new'), a), h('label', {}, t('profile.pw.again'), b), err, h('div', { class: 'row' }, btn(t('profile.pw.save'), { cls: 'primary', type: 'submit' })));
    return h('div', {}, head, h('p', { class: 'muted small-text' }, t('profile.pw.hint', { m: Math.max(1, Math.round((pw.fresh_seconds || 300) / 60)) })), f);
  }
  async function resetMine() {
    if (!(await confirmDialog(t('progress.reset.title2'), t('progress.reset.body'), t('progress.reset')))) return;
    try { await api.resetMyProgress(); toast(t('progress.reset.done')); load(); } catch (e) { toast(friendlyError(e), 'error'); }
  }
  return { el: root, mount: load, onStore() {} };
}
