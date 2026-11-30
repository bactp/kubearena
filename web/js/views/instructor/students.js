// Instructor Studio: the students of a class, one student's detail, and Assist (read-only live session, terminate, reset, password).
import { h, clear, btn, icon, confirmDialog, toast } from '../../dom.js';
import { formatDuration, domainLabel, summarizeProgress } from '../../state.js';
import { t } from '../../i18n.js';
import { badge, errorBox, emptyState, markdownBlock } from '../components.js';
import { domainBars, activityColumns, legend, STATUS_SERIES } from '../../charts.js';
import { filterRows, pctText, studentHref, classHref, examHref } from './helpers.js';
import { when, guard, openDialog, copyText, table } from './ui.js';

/** Students tab: the table of the class. */
export function renderStudents(box, env) {
  const { api, cls } = env;
  const ui = { rows: null, q: '' };
  const list = h('div', {});
  const draw = () => {
    clear(list);
    const rows = filterRows(ui.rows || [], ui.q);
    if (!(ui.rows || []).length) { list.append(emptyState(t('inst.st.empty'))); return; }
    list.append(table([t('inst.st.user'), t('inst.st.lastSeen'), t('inst.st.solved'), t('inst.st.passRate'), t('inst.st.time'), t('inst.st.examBest'), t('inst.st.examLatest'), t('inst.st.live')],
      rows.map((r) => h('tr', {}, h('td', {}, h('a', { href: studentHref(cls.id, r.username) }, r.username)), h('td', {}, r.last_seen_at ? when(r.last_seen_at) : t('inst.never')), h('td', { class: 'num' }, String(r.solved)),
        h('td', { class: 'num' }, r.pass_rate == null ? '–' : `${r.pass_rate} %`, r.checks_30d ? h('span', { class: 'muted small-text' }, ` (${r.checks_30d})`) : null), h('td', { class: 'num' }, formatDuration(r.seconds_spent)),
        h('td', { class: 'num' }, pctText(r.exam_best)), h('td', { class: 'num' }, pctText(r.exam_latest)), h('td', {}, r.live_session ? badge(t('inst.yes'), 'state-ACTIVE') : h('span', { class: 'muted' }, t('inst.no')))))));
  };
  const filter = h('input', { type: 'search', class: 'inst-filter', placeholder: t('inst.st.filter'), 'aria-label': t('inst.st.filter'), oninput: (e) => { ui.q = e.target.value; draw(); } });
  async function load() {
    try { ui.rows = await api.instStudents(cls.id); draw(); } catch (e) { clear(list).append(errorBox(e, load)); }
  }
  clear(box).append(h('div', { class: 'row inst-toolbar' }, filter, h('div', { class: 'spacer' }), btn(t('inst.as.refresh'), { cls: 'small', iconName: 'refresh', onclick: load }),
    h('a', { class: 'btn small', href: api.instExportUrl(cls.id), download: '' }, icon('arrow'), t('inst.se.export'))), list);
  return load();
}

/** One student: numbers, Assist, progress by domain, exam attempts, recent CHECKs. Returns a stop() for its timer. */
export function renderStudent(box, env, name) {
  const { api, cls } = env;
  let timer = null, stopped = false;
  const assistBox = h('section', { class: 'card inst-assist' });
  const tile = (value, label, text) => h('div', { class: 'kpi' }, h('div', { class: `kpi-value${text ? ' inst-kpi-text' : ''}` }, String(value)), h('div', { class: 'kpi-label' }, label));

  async function loadAssist() {
    if (stopped) return;
    try { drawAssist(await api.instSession(cls.id, name)); } catch (e) { clear(assistBox).append(errorBox(e, loadAssist)); }
  }
  function drawAssist(res) {
    clear(assistBox);
    const s = res.session;
    const actions = h('div', { class: 'row wrap inst-actions' },
      s ? btn(t('inst.as.terminate'), { cls: 'danger small', iconName: 'stop', onclick: () => terminate() }) : null,
      btn(t('inst.as.reset'), { cls: 'small', iconName: 'undo', onclick: resetProgress }),
      btn(t('inst.as.pw'), { cls: 'small', iconName: 'terminal', onclick: tempPassword }));
    assistBox.append(h('div', { class: 'row' }, h('h3', {}, t('inst.as.title')), h('div', { class: 'spacer' }), btn(t('inst.as.refresh'), { cls: 'small', iconName: 'refresh', onclick: loadAssist })), h('p', { class: 'muted small-text' }, t('inst.as.readonly')));
    if (!s) { assistBox.append(h('p', {}, t('inst.as.none')), actions); return; }
    const lc = s.last_check;
    assistBox.append(
      h('div', { class: 'row wrap' }, badge(s.state, `state-${s.state}`), s.type === 'practice' ? null : badge('playground', 'tag'), h('strong', {}, s.title || s.scenario_id || s.type),
        s.expires_at ? h('span', { class: 'muted small-text' }, when(s.expires_at)) : null),
      h('div', { class: 'inst-assist-grid' },
        h('div', {}, h('h4', {}, t('inst.as.task')), s.text_md ? markdownBlock(s.text_md, 'md inst-task') : h('p', { class: 'muted' }, '–')),
        h('div', {}, h('h4', {}, t('inst.as.lastCheck')), lc ? checkSummary(lc) : h('p', { class: 'muted' }, t('inst.as.noCheck')),
          h('p', {}, t('inst.as.hints', { n: s.hints_used })), s.solution_viewed ? h('div', { class: 'alert warn' }, icon('warn'), t('inst.as.solutionViewed')) : null,
          h('h4', {}, t('inst.as.log')), h('pre', { class: 'log inst-log', tabindex: '0', 'aria-label': t('inst.as.log') }, (s.log || []).length ? s.log.join('\n') : '–'))),
      actions);
  }
  function checkSummary(lc) {
    const crit = Array.isArray(lc.criteria) ? lc.criteria : [];
    return h('div', {}, h('div', { class: 'row' }, badge(lc.outcome || '?', `outc-${lc.outcome}`), lc.required_total ? h('span', { class: 'muted small-text' }, `${lc.required_passed}/${lc.required_total}`) : null),
      crit.length ? h('ul', { class: 'criteria inst-criteria' }, crit.map((k) => h('li', { class: `crit ${k.status || ''}` }, h('span', { class: 'crit-icon' }, icon(k.status === 'pass' ? 'check' : k.status === 'fail' ? 'x' : 'warn')), h('div', {}, h('code', {}, k.id || ''))))) : null);
  }
  async function terminate() {
    if (!(await confirmDialog(t('inst.as.terminateTitle'), t('inst.as.terminateBody'), t('inst.as.terminate')))) return;
    if (await guard(() => api.instTerminate(cls.id, name), t('inst.as.terminated'))) loadAssist();
  }
  async function resetProgress() {
    if (!(await confirmDialog(t('inst.as.resetTitle', { name }), t('inst.as.resetBody'), t('inst.as.reset')))) return;
    if (await guard(() => api.instResetProgress(cls.id, name), t('inst.as.resetDone'))) load();
  }
  async function tempPassword() {
    if (!(await confirmDialog(t('inst.as.pwTitle', { name }), t('inst.as.pwBody'), t('inst.as.pw')))) return;
    let r;
    try { r = await api.instPassword(cls.id, name); } catch (e) { toast(e.status === 409 ? t('inst.as.pwOff') : e.message, 'error'); return; }
    const dlg = openDialog(h('div', { class: 'form' }, h('h3', {}, t('inst.as.pwShow', { name })), h('code', { class: 'inst-pw' }, r.password), h('p', { class: 'muted small-text' }, t('inst.as.pwOnce')),
      h('div', { class: 'row end' }, btn(t('inst.as.pwCopy'), { onclick: async () => { if (await copyText(r.password)) toast(t('inst.as.pwCopied')); } }), btn(t('inst.as.close'), { cls: 'primary', onclick: () => dlg.close('ok') }))));
  }

  const body = h('div', {});
  async function load() {
    try {
      const d = await api.instStudent(cls.id, name);
      clear(body);
      const st = d.stats;
      body.append(h('div', { class: 'kpis' }, tile(st.solved, t('inst.st.solved')), tile(st.pass_rate == null ? '–' : `${st.pass_rate} %`, t('inst.st.passRate')), tile(formatDuration(st.seconds_spent), t('inst.st.time')),
        tile(st.last_seen_at ? when(st.last_seen_at) : t('inst.never'), t('inst.st.lastSeen'), true)));
      body.append(assistBox);
      loadAssist();
      const { rows } = summarizeProgress(d);
      const byProfile = {};
      for (const r of rows) (byProfile[r.profile] = byProfile[r.profile] || []).push({ ...r, label: domainLabel(r.domain) });
      const cards = h('div', { class: 'chart-grid' });
      for (const prof of Object.keys(byProfile).sort()) {
        const rs = byProfile[prof];
        cards.append(h('section', { class: 'card chart-card' }, h('div', { class: 'chart-head' }, h('h3', {}, t('progress.byDomain', { p: prof.toUpperCase() })),
          h('span', { class: 'muted small-text' }, t('progress.doneOf', { a: rs.reduce((a, r) => a + r.solved + r.assisted, 0), b: rs.reduce((a, r) => a + r.total, 0) }))), domainBars(rs)));
      }
      body.append(h('h3', {}, t('inst.sd.progress')), legend([...STATUS_SERIES.map((x) => ({ ...x, label: t(`progress.${x.key}`) })), { label: t('progress.notStarted'), color: 'var(--st-track)' }]), cards,
        h('section', { class: 'card chart-card' }, h('div', { class: 'chart-head' }, h('h3', {}, t('progress.activity')), h('span', { class: 'muted small-text' }, t('progress.checksPerDay'))), activityColumns(d.activity)));
      body.append(h('h3', {}, t('inst.sd.exams')), d.exams.length ? table([t('exam.title'), t('exam.created'), t('inst.ex.col.state'), t('inst.ex.col.score'), ''],
        d.exams.map((x) => h('tr', {}, h('td', {}, x.title, x.class_exam_id ? h('span', { class: 'muted small-text' }, ` · ${t('inst.sd.classExam')}`) : null), h('td', {}, when(x.created_at)), h('td', {}, badge(t(`exam.state.${x.state}`), `exstate-${x.state}`)),
          h('td', {}, x.score_pct == null ? '–' : `${Math.round(x.score_pct)} %`),
          h('td', {}, x.class_exam_id && x.state === 'FINISHED' ? h('a', { class: 'btn small', href: examHref(cls.id, x.class_exam_id, x.id) }, t('inst.sd.report')) : null)))) : h('p', { class: 'muted' }, t('inst.sd.noExams')));
      body.append(h('h3', {}, t('inst.sd.checks')), d.checks.length ? table([t('inst.as.task'), t('inst.ex.col.state'), '', t('inst.st.lastSeen')],
        d.checks.map((c) => h('tr', {}, h('td', {}, c.title), h('td', {}, badge(c.outcome, `outc-${c.outcome}`), ` ${c.required_passed}/${c.required_total}`),
          h('td', { class: 'muted small-text' }, t('inst.sd.hints', { n: c.hints_used }), c.solution_viewed ? ` · ${t('inst.sd.solution')}` : ''), h('td', {}, when(c.checked_at))))) : h('p', { class: 'muted' }, t('inst.sd.noChecks')));
    } catch (e) { clear(body).append(errorBox(e, load)); }
  }
  clear(box).append(h('div', { class: 'row inst-crumbs' }, h('a', { href: classHref(cls.id, 'students') }, `← ${t('inst.sd.back')}`)), h('h2', {}, name), body);
  timer = setInterval(() => { if (!stopped && document.visibilityState !== 'hidden') loadAssist(); }, 15000);
  load();
  return () => { stopped = true; clearInterval(timer); };
}
