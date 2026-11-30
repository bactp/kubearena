// Instructor Studio: class exams (assign a template for a window, edit, delete), the attempts of one class exam and an attempt's report.
import { h, clear, btn, icon, confirmDialog, toast } from '../../dom.js';
import { t } from '../../i18n.js';
import { badge, errorBox, emptyState } from '../components.js';
import { examReportBody } from '../exam.js';
import { defaultWindow, fromLocalInput, toLocalInput, windowProblem, examHref, classHref, studentHref, pctText, isOpenClass } from './helpers.js';
import { when, guard, formDialog, table } from './ui.js';

const stBadge = (s) => badge(t(`inst.ex.status.${s}`), `inst-st-${s}`);

/** Exams tab of a class. */
export function renderExams(box, env) {
  const { api, cls } = env;
  const list = h('div', {});
  let templates = null;

  function windowFields(opens, closes) {
    const a = h('input', { type: 'datetime-local', required: true, value: opens });
    const b = h('input', { type: 'datetime-local', required: true, value: closes });
    return { a, b, nodes: [h('label', {}, t('inst.ex.opens'), a), h('label', {}, t('inst.ex.closes'), b), h('p', { class: 'muted small-text' }, t('inst.ex.tz'))] };
  }
  function checkWindow(a, b) {
    const key = windowProblem(fromLocalInput(a.value), fromLocalInput(b.value));
    if (key) throw new Error(t(key));
    return { opens_at: fromLocalInput(a.value), closes_at: fromLocalInput(b.value) };
  }
  async function assign() {
    if (!templates) { try { templates = await api.instTemplates(); } catch (e) { toast(e.message, 'error'); return; } }
    if (!templates.length) { toast(t('inst.ex.noTemplates'), 'error'); return; }
    const sel = h('select', {}, templates.map((x) => h('option', { value: x.id }, `${x.title} (${t('exam.minutes', { n: x.minutes })})`)));
    const w = windowFields(defaultWindow().opens, defaultWindow().closes);
    formDialog(t('inst.ex.assign'), [h('label', {}, t('inst.ex.template'), sel), ...w.nodes], t('inst.ex.assign'), async () => {
      await api.instAssignExam(cls.id, { template: sel.value, ...checkWindow(w.a, w.b) });
      toast(t('inst.ex.assigned')); load(); return true;
    });
  }
  function editWindow(x) {
    const w = windowFields(toLocalInput(x.opens_at), toLocalInput(x.closes_at));
    formDialog(t('inst.ex.edit'), [h('p', { class: 'muted' }, x.title), ...w.nodes], t('inst.ex.save'), async () => {
      await api.instEditExam(cls.id, x.id, checkWindow(w.a, w.b));
      toast(t('inst.ex.saved')); load(); return true;
    });
  }
  async function remove(x) {
    if (!(await confirmDialog(t('inst.ex.deleteTitle'), t('inst.ex.deleteBody'), t('inst.ex.delete')))) return;
    if (await guard(() => api.instDeleteExam(cls.id, x.id), t('inst.ex.deleted'))) load();
  }
  function draw(rows) {
    clear(list);
    if (!rows.length) { list.append(emptyState(t('inst.ex.empty'))); return; }
    for (const x of rows) {
      list.append(h('section', { class: 'card inst-exam' }, h('div', { class: 'inst-exam-main' },
        h('div', { class: 'row wrap' }, h('strong', {}, x.title), stBadge(x.status), h('span', { class: 'muted small-text' }, t('exam.minutes', { n: x.minutes || 0 }))),
        h('div', { class: 'small-text' }, t('inst.lobby.window', { a: when(x.opens_at), b: when(x.closes_at) })),
        h('div', { class: 'muted small-text' }, t('inst.ex.counts', { a: x.attempts, f: x.finished, m: x.members }), x.avg_score != null ? ` · ${t('inst.ex.avg', { n: x.avg_score })}` : '')),
      h('div', { class: 'row wrap inst-exam-actions' }, h('a', { class: 'btn small primary', href: examHref(cls.id, x.id) }, t('inst.ex.results')),
        btn(t('inst.ex.edit'), { cls: 'small', onclick: () => editWindow(x) }),
        btn(t('inst.ex.delete'), { cls: 'small danger', disabled: x.attempts > 0, title: x.attempts > 0 ? t('inst.ex.deleteBody') : undefined, onclick: () => remove(x) }))));
    }
  }
  async function load() {
    try { draw(await api.instExams(cls.id)); } catch (e) { clear(list).append(errorBox(e, load)); }
  }
  clear(box).append(h('div', { class: 'row inst-toolbar' }, h('p', { class: 'muted inst-intro' }, t('inst.ex.intro')), h('div', { class: 'spacer' }),
    btn(t('inst.ex.assign'), { cls: 'primary', iconName: 'plus', disabled: !isOpenClass(cls), onclick: assign })), list);
  return load();
}

/** The attempts of one class exam. */
export function renderAttempts(box, env, xid) {
  const { api, cls } = env;
  async function load() {
    clear(box).append(h('p', { class: 'muted pad' }, t('common.loading')));
    try {
      const d = await api.instAttempts(cls.id, xid);
      clear(box).append(h('div', { class: 'row inst-crumbs' }, h('a', { href: classHref(cls.id, 'exams') }, `← ${t('inst.ex.back')}`)),
        h('div', { class: 'row wrap' }, h('h2', {}, d.exam.title), stBadge(d.exam.status)), h('p', { class: 'muted' }, t('inst.lobby.window', { a: when(d.exam.opens_at), b: when(d.exam.closes_at) })));
      if (!d.attempts.length) box.append(h('p', { class: 'muted' }, t('inst.ex.noAttempts')));
      else box.append(table([t('inst.ex.col.user'), t('inst.ex.col.state'), t('inst.ex.col.score'), t('inst.ex.col.tasks'), t('inst.ex.col.started'), ''],
        d.attempts.map((a) => h('tr', {}, h('td', {}, h('a', { href: studentHref(cls.id, a.username) }, a.username)), h('td', {}, badge(t(`exam.state.${a.state}`), `exstate-${a.state}`),
          a.passed == null ? null : h('span', { class: 'muted small-text' }, ` ${t(a.passed ? 'inst.ex.passed' : 'inst.ex.failed')}`)),
        h('td', { class: 'num' }, pctText(a.score_pct)), h('td', { class: 'num' }, a.tasks_total == null ? '–' : `${a.tasks_passed} / ${a.tasks_total}`), h('td', {}, a.started_at ? when(a.started_at) : '–'),
        h('td', {}, a.state === 'FINISHED' ? h('a', { class: 'btn small', href: examHref(cls.id, xid, a.id) }, t('inst.sd.report')) : null)))));
      if (d.not_started.length) box.append(h('p', { class: 'muted small-text inst-notstarted' }, t('inst.ex.notStarted', { list: d.not_started.join(', ') })));
    } catch (e) { clear(box).append(errorBox(e, load)); }
  }
  return load();
}

/** One attempt's report, read-only, the same report the learner gets. */
export function renderReport(box, env, xid, eid) {
  const { api, cls } = env;
  async function load() {
    clear(box).append(h('p', { class: 'muted pad' }, t('common.loading')));
    try {
      const ex = await api.instReport(cls.id, xid, eid);
      clear(box).append(h('div', { class: 'row inst-crumbs' }, h('a', { href: examHref(cls.id, xid) }, `← ${t('inst.ex.back')}`)),
        h('h2', {}, t('inst.ex.report', { name: ex.owner })), h('p', { class: 'muted' }, ex.title),
        ex.state === 'FINISHED' ? examReportBody(ex) : h('div', { class: 'alert' }, icon('clock'), t(`exam.state.${ex.state}`)));
    } catch (e) { clear(box).append(errorBox(e, load)); }
  }
  return load();
}
