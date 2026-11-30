import { h, clear, btn, confirmDialog, toast } from '../dom.js';
import { friendlyError, summarizeProgress, formatDuration, domainLabel } from '../state.js';
import { t } from '../i18n.js';
import { statusBadge, errorBox, emptyState } from './components.js';
import { domainBars, activityColumns, legend, STATUS_SERIES } from '../charts.js';

export function createProgressView(ctx) {
  const { api } = ctx;
  const root = h('div', { class: 'page' });
  let titles = {};

  async function load() {
    clear(root).append(h('p', { class: 'muted pad' }, t('progress.loading')));
    try {
      const [p, sc] = await Promise.all([api.progress(), api.scenarios().catch(() => [])]);
      titles = Object.fromEntries(sc.map((s) => [s.id, s.title]));
      render(p, sc);
    } catch (e) { clear(root).append(errorBox(e, load)); }
  }

  function tile(value, label, sub, color) {
    return h('div', { class: 'kpi' }, h('div', { class: 'kpi-value' }, color ? h('span', { class: 'sw', style: `background:${color}` }) : null, String(value)),
      h('div', { class: 'kpi-label' }, label), sub ? h('div', { class: 'muted small-text' }, sub) : null);
  }

  function render(p, scenarios) {
    clear(root);
    root.append(h('div', { class: 'row' }, h('h2', {}, t('progress.title')), h('div', { class: 'spacer' }),
      btn(t('progress.reset'), { cls: 'small', iconName: 'undo', onclick: resetMine,
        disabled: !((p.scenarios || []).length || (p.activity || []).some((d) => d.checks)),
        title: t('progress.reset.title') })));
    const { rows } = summarizeProgress(p);
    if (!rows.length && !(p.scenarios || []).length) {
      root.append(emptyState(t('progress.empty'), t('progress.emptyHint'), h('a', { class: 'btn primary', href: '#/practice' }, t('progress.startPractising'))));
      return;
    }
    // headline numbers over unique tasks (a dual-profile task counts once)
    const open = scenarios.filter((s) => s.available !== false);   // tasks users can start
    const count = (st) => open.filter((s) => s.status === st).length;
    const total = open.length || 0, solved = count('solved'), assisted = count('solved_assisted'), attempted = count('attempted');
    const act = p.activity || [];
    const checks = act.reduce((a, d) => a + d.checks, 0), passes = act.reduce((a, d) => a + d.passes, 0);
    const timeSpent = (p.scenarios || []).reduce((a, s) => a + (s.seconds_spent || 0), 0);
    root.append(h('div', { class: 'kpis' },
      tile(solved, t('progress.solved'), t('progress.ofTasks', { n: total }), 'var(--st-solved)'),
      tile(assisted, t('progress.assisted'), null, 'var(--st-assisted)'),
      tile(attempted, t('progress.attempted'), null, 'var(--st-attempted)'),
      tile(checks ? `${Math.round((passes / checks) * 100)}%` : '–', t('progress.passRate'), t('progress.passRateSub', { a: passes, b: checks })),
      tile(formatDuration(timeSpent), t('progress.time'), null)));

    // by domain, one card per profile
    const byProfile = {};
    for (const r of rows) (byProfile[r.profile] = byProfile[r.profile] || []).push({ ...r, label: domainLabel(r.domain) });
    const cards = h('div', { class: 'chart-grid' });
    for (const prof of Object.keys(byProfile).sort()) {
      const rs = byProfile[prof];
      const done = rs.reduce((a, r) => a + r.solved + r.assisted, 0), tot = rs.reduce((a, r) => a + r.total, 0);
      cards.append(h('section', { class: 'card chart-card' },
        h('div', { class: 'chart-head' }, h('h3', {}, t('progress.byDomain', { p: prof.toUpperCase() })), h('span', { class: 'muted small-text' }, t('progress.doneOf', { a: done, b: tot }))),
        domainBars(rs)));
    }
    root.append(legend([...STATUS_SERIES.map((x) => ({ ...x, label: t(`progress.${x.key}`) })), { label: t('progress.notStarted'), color: 'var(--st-track)' }]), cards);

    root.append(h('section', { class: 'card chart-card' },
      h('div', { class: 'chart-head' }, h('h3', {}, t('progress.activity')), h('span', { class: 'muted small-text' }, t('progress.checksPerDay'))),
      legend([{ label: t('progress.passed'), color: 'var(--st-solved)' }, { label: t('progress.notPassed'), color: 'var(--st-attempted)' }]),
      activityColumns(act)));

    root.append(h('h3', {}, t('progress.tasks')));
    const tbl = h('table', {}, h('thead', {}, h('tr', {}, ['task', 'status', 'attempts', 'best', 'last', 'time'].map((c) => h('th', { scope: 'col' }, t(`progress.col.${c}`))))),
      h('tbody', {}, (p.scenarios || []).map((s) => h('tr', {}, h('td', {}, titles[s.scenario_id] || s.scenario_id), h('td', {}, statusBadge(s.status)), h('td', {}, String(s.attempts)),
        h('td', {}, s.best_outcome || '-'), h('td', {}, s.last_checked_at ? new Date(s.last_checked_at).toLocaleString() : '-'), h('td', {}, formatDuration(s.seconds_spent))))));
    root.append(h('div', { class: 'table-wrap' }, tbl));
  }
  async function resetMine() {
    if (!(await confirmDialog(t('progress.reset.title2'), t('progress.reset.body'), t('progress.reset')))) return;
    try { await api.resetMyProgress(); toast(t('progress.reset.done')); load(); } catch (e) { toast(friendlyError(e), 'error'); }
  }
  return { el: root, mount: load, onStore() {} };
}
