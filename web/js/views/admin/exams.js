// Exams: templates (from catalog/exams.yaml) and attempts of every learner.
import { h, clear, btn, confirmDialog } from '../../dom.js';
import { t } from '../../i18n.js';
import { domainLabel } from '../../state.js';
import { badge, emptyState } from '../components.js';
import { when, table, guard, fmtDuration, segmented } from './common.js';

export function examsModule(env) {
  const { api, reload } = env;
  const ui = { view: 'templates' };

  async function abort(x) {
    if (!(await confirmDialog(t('exam.abort.confirmTitle'), t('exam.abort.confirmBody'), t('exam.abort')))) return;
    if (await guard(() => api.examAction(x.id, 'abort'))) reload();
  }

  function templates(list) {
    if (!list.length) return emptyState(t('admin.none'));
    return h('div', { class: 'adm-cards' }, list.map((x) => h('div', { class: 'card adm-tpl' },
      h('div', { class: 'row' }, h('h4', {}, x.title), h('div', { class: 'spacer' }), badge(x.profile.toUpperCase(), 'tag'), badge(t(`exam.kind.${x.kind}`), 'tag')),
      h('div', { class: 'adm-facts' }, [[t('exam.minutes', { n: x.minutes }), t('adm.tpl.length')], [String(x.max_tasks), t('adm.tpl.tasks')], [String(x.own_clusters), t('adm.tpl.own')], [`${x.pass_pct} %`, t('adm.tpl.pass')]]
        .map(([v, k]) => h('div', {}, h('div', { class: 'adm-big' }, v), h('div', { class: 'muted small-text' }, k)))),
      h('p', { class: 'small-text' }, t('adm.tpl.eligible', { n: x.eligible_tasks, own: x.eligible_own_cluster })),
      x.domains.length ? table([t('adm.col.domain'), t('adm.tpl.pool'), t('adm.tpl.draw')], x.domains.map((d) => h('tr', {}, h('td', {}, domainLabel(d.domain)), h('td', {}, String(d.eligible)), h('td', {}, String(d.draw))))) : h('p', { class: 'muted small-text' }, t('adm.tpl.nodraw')),
      h('p', { class: 'muted small-text' }, t('adm.tpl.est', { a: x.est_minutes['1'], b: x.est_minutes['2'], c: x.est_minutes['3'] })))));
  }

  function attempts(list) {
    if (!list.length) return emptyState(t('admin.none'));
    return table(['ID', t('admin.col.owner'), t('admin.col.exam'), t('admin.col.state'), t('admin.col.left'), t('exam.score'), t('adm.col.dropped'), t('adm.col.error'), ''],
      list.map((x) => h('tr', {}, h('td', {}, h('a', { href: `#/exam?id=${x.id}` }, h('code', {}, x.id))), h('td', {}, x.owner),
        h('td', {}, x.title, h('div', { class: 'muted small-text' }, when(x.created_at))),
        h('td', {}, badge(t(`exam.state.${x.state}`), `exstate-${x.state}`)),
        h('td', {}, ['RUNNING', 'INFRA_BLOCKED', 'READY'].includes(x.state) ? fmtDuration(x.remaining_seconds) : '-'),
        h('td', {}, x.score_pct == null ? '-' : h('span', {}, `${x.score_pct} %`, ' ', badge(x.passed ? t('adm.pass') : t('adm.fail'), x.passed ? 'outc-PASS' : 'outc-FAIL'))),
        h('td', { title: x.dropped.map((d) => `${d.scenario_id}: ${d.reason || ''}`).join('\n') }, x.dropped.length ? badge(String(x.dropped.length), 'st-attempted') : '-'),
        h('td', { class: 'muted small-text adm-msg', title: x.error || '' }, x.error ? x.error.slice(0, 80) : ''),
        h('td', { class: 'actions-cell' }, h('div', { class: 'adm-actions' }, h('a', { class: 'btn small', href: `#/exam?id=${x.id}` }, t('adm.report')),
          x.abortable ? btn(t('exam.abort'), { cls: 'small danger', onclick: () => abort(x) }) : null)))), 'adm-attempts');
  }

  return {
    async load() { const [tpl, att] = await Promise.all([api.admExamTemplates(), api.admExamAttempts()]); return { tpl, att }; },
    render(data, root) {
      const holder = h('div', {});
      const seg = h('div', {});
      const paint = () => {
        clear(seg).append(segmented([['templates', `${t('adm.exams.templates')} (${data.tpl.length})`], ['attempts', `${t('adm.exams.attempts')} (${data.att.length})`]], ui.view, (v) => { ui.view = v; paint(); }));
        clear(holder).append(ui.view === 'templates' ? templates(data.tpl) : attempts(data.att));
      };
      root.append(h('div', { class: 'row wrap adm-head' }, h('h2', {}, t('adm.mod.exams')), h('div', { class: 'spacer' }), btn(t('admin.refresh'), { iconName: 'refresh', onclick: reload })), seg, holder);
      paint();
    },
  };
}
