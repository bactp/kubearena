// Content: the catalogue with switches (hide, archive, exclude from exams) and Test as Admin. Tasks stay code in git; nothing is edited here.
import { h, clear, confirmDialog, icon } from '../../dom.js';
import { t } from '../../i18n.js';
import { domainLabel } from '../../state.js';
import { badge, difficulty, emptyState } from '../components.js';
import { table, guard } from './common.js';

/** Filter rows: q (id, title, domain), track, level, state (visible|hidden|archived|unavailable|flaky|noexam). */
export function filterContent(rows, f) {
  const needle = (f.q || '').trim().toLowerCase();
  return rows.filter((r) => (!needle || `${r.id} ${r.title} ${r.domains.join(' ')}`.toLowerCase().includes(needle))
    && (!f.track || r.tracks.includes(f.track)) && (!f.level || r.difficulty === Number(f.level))
    && (!f.state || ({ visible: !r.hidden && !r.archived, hidden: r.hidden, archived: r.archived, unavailable: !r.available,
      flaky: !!r.flaky && r.flaky.passes < r.flaky.runs, noexam: !r.exam })[f.state]));
}

const SWITCHES = ['hidden', 'archived', 'exam_excluded'];
const SW_KEY = { hidden: 'hide', archived: 'archive', exam_excluded: 'exam' };

export function contentModule(env) {
  const { api, reload } = env;
  const ui = { f: { q: '', track: '', level: '', state: '' } };

  async function toggle(r, key) {
    const on = !r[key];
    const k = SW_KEY[key];
    if (!(await confirmDialog(t(`adm.cnt.${k}.${on ? 'onTitle' : 'offTitle'}`), t(`adm.cnt.${k}.${on ? 'onBody' : 'offBody'}`, { id: r.id }), t(`adm.cnt.${k}.${on ? 'on' : 'off'}`)))) return;
    if (await guard(() => api.admContentSet(r.id, { [key]: on }), t('admin.saved'))) reload();
  }

  function row(r) {
    const flaky = r.flaky ? badge(t('adm.cnt.flaky', { a: r.flaky.passes, b: r.flaky.runs }), r.flaky.passes < r.flaky.runs ? 'st-attempted' : 'tag') : h('span', { class: 'muted' }, t('adm.cnt.noflaky'));
    return h('tr', { class: r.hidden || r.archived ? 'adm-off' : '' },
      h('td', {}, h('strong', {}, r.title), h('div', { class: 'muted small-text' }, h('code', {}, r.id)),
        h('div', { class: 'adm-roles' }, r.hidden ? badge(t('adm.cnt.hidden'), 'state-INVALID') : null, r.archived ? badge(t('adm.cnt.archived'), 'state-INVALID') : null, r.exam_excluded ? badge(t('adm.cnt.noexam'), 'st-attempted') : null)),
      h('td', {}, r.tracks.map((x) => badge(x.toUpperCase(), 'tag')), h('div', { class: 'muted small-text' }, r.domains.map(domainLabel).join(', '))),
      h('td', {}, difficulty(r.difficulty)),
      h('td', {}, r.available ? badge(t('adm.cnt.available'), 'st-solved') : badge(t('adm.cnt.unvalidated'), 'st-attempted')),
      h('td', {}, badge(t(`adm.cnt.reset.${r.reset}`), 'tag'), h('div', { class: 'small-text' }, flaky)),
      h('td', {}, String(r.attempts), h('div', { class: 'muted small-text' }, t('adm.cnt.learners', { n: r.learners }))),
      h('td', {}, r.pass_rate == null ? '-' : `${r.pass_rate} %`, r.checks ? h('div', { class: 'muted small-text' }, t('adm.cnt.checks', { n: r.checks })) : null),
      h('td', {}, h('div', { class: 'adm-switches' }, SWITCHES.map((k) => h('button', { type: 'button', class: 'adm-switch', 'aria-pressed': String(!!r[k]), title: t(`adm.cnt.${SW_KEY[k]}.hint`), onclick: () => toggle(r, k) }, t(`adm.cnt.${SW_KEY[k]}.label`))))),
      h('td', { class: 'actions-cell' }, h('a', { class: 'btn small adm-test', href: `#/practice?task=${encodeURIComponent(r.id)}`, title: t('adm.cnt.test.hint') }, icon('play'), t('adm.cnt.test'))));
  }

  return {
    load: () => api.admContent(),
    render(rows, root) {
      const f = ui.f;
      const holder = h('div', {});
      const count = h('span', { class: 'muted small-text', role: 'status' });
      const opt = (v, l, cur) => h('option', { value: v, selected: String(v) === String(cur) }, l);
      const paint = () => {
        const list = filterContent(rows, f);
        count.textContent = t('adm.cnt.count', { n: list.length, total: rows.length });
        clear(holder).append(list.length ? table([t('admin.col.scenario'), t('adm.col.track'), t('adm.col.level'), t('adm.col.availability'), t('adm.col.selftest'), t('adm.col.attempts'), t('adm.col.passrate'), t('adm.col.switches'), ''], list.map(row), 'adm-content') : emptyState(t('adm.cnt.none')));
      };
      root.append(h('div', { class: 'row wrap adm-head' }, h('h2', {}, t('adm.mod.content'))),
        h('div', { class: 'alert adm-info' }, icon('book'), h('span', {}, t('adm.cnt.intro'))),
        h('div', { class: 'row wrap admin-toolbar' },
          h('input', { type: 'search', placeholder: t('adm.cnt.search'), 'aria-label': t('adm.cnt.search'), value: f.q, oninput: (e) => { f.q = e.target.value; paint(); } }),
          h('select', { 'aria-label': t('adm.col.track'), onchange: (e) => { f.track = e.target.value; paint(); } }, opt('', t('adm.cnt.anyTrack'), f.track), opt('cka', 'CKA', f.track), opt('ckad', 'CKAD', f.track)),
          h('select', { 'aria-label': t('adm.col.level'), onchange: (e) => { f.level = e.target.value; paint(); } }, opt('', t('adm.cnt.anyLevel'), f.level), [1, 2, 3].map((n) => opt(n, t('diff.title', { n }), f.level))),
          h('select', { 'aria-label': t('adm.col.availability'), onchange: (e) => { f.state = e.target.value; paint(); } }, opt('', t('adm.cnt.anyState'), f.state),
            ['visible', 'hidden', 'archived', 'unavailable', 'flaky', 'noexam'].map((k) => opt(k, t(`adm.cnt.state.${k}`), f.state))), count), holder);
      paint();
    },
  };
}
