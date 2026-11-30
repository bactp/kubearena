// Mock exam: lobby, preparation, rules, the timed run (tasks + terminal + docs), grading and the report.
import { h, clear, btn, icon, confirmDialog, toast } from '../dom.js';
import { friendlyError } from '../state.js';
import { hashParams } from '../router.js';
import { badge, errorBox, emptyState, markdownBlock } from './components.js';
import { createDocsView } from './docs.js';
import { t } from '../i18n.js';

const LIVE = new Set(['PROVISIONING', 'PREPARING', 'READY', 'RUNNING', 'INFRA_BLOCKED', 'GRADING']);
const clock = (s) => { const m = Math.floor(s / 60), sec = s % 60, hh = Math.floor(m / 60); return `${hh ? hh + ':' : ''}${String(hh ? m % 60 : m).padStart(2, '0')}:${String(sec).padStart(2, '0')}`; };

/** The report of a finished exam (verdict, per-task results, integrity events). Shared with the instructor's read-only view. */
export function examReportBody(ex) {
  const r = ex.result || {};
  const page = h('div', { class: 'exam-report-body' },
    h('div', { class: `verdict ${r.passed ? 'pass' : 'fail'}` }, h('strong', {}, r.passed ? t('exam.report.passed') : t('exam.report.failed')), ' ', t('exam.report.score', { score: r.score_pct, pass: r.pass_pct })),
    h('p', { class: 'muted' }, t('exam.report.tasks', { a: r.tasks_passed, b: r.tasks_total - r.tasks_invalid })),
    r.tasks_invalid ? h('div', { class: 'alert warn' }, icon('warn'), t('exam.report.invalid', { n: r.tasks_invalid })) : null,
    ex.submit_reason === 'time' ? h('div', { class: 'alert' }, icon('clock'), t('exam.report.timeUp')) : null);
  for (const q of ex.questions) {
    const res = q.result;
    const earned = res ? Math.round(q.weight * res.fraction * 10) / 10 : 0;
    page.append(h('details', { class: 'rq', open: res && res.outcome !== 'PASS' }, h('summary', {}, h('strong', {}, `${t('exam.question', { n: q.idx })}: ${q.title || ''}`), ' ',
      res ? badge(res.outcome, `outc-${res.outcome}`) : badge(t('exam.report.dropped'), 'tag'), ' ', h('span', { class: 'muted' }, `${earned} / ${q.weight} · ${q.domain || ''}`)),
      res && res.criteria && res.criteria.length ? h('div', {}, h('h4', {}, t('exam.report.criteria')), h('ul', { class: 'criteria' }, res.criteria.map((k) => h('li', { class: `crit ${k.status}` },
        h('span', { class: 'crit-icon' }, icon(k.status === 'pass' ? 'check' : k.status === 'fail' ? 'x' : 'warn')), h('div', {}, h('code', {}, k.id), k.evidence ? h('div', { class: 'evidence muted' }, k.evidence) : null))))) : null,
      q.drop_reason ? h('p', { class: 'muted' }, q.drop_reason) : null,
      q.explanation_md ? h('div', {}, h('h4', {}, t('exam.report.explanation')), markdownBlock(q.explanation_md)) : null));
  }
  const ev = ex.integrity || {};
  const counts = Object.entries(ev.counts || {});
  page.append(h('h3', {}, t('exam.report.integrity')), counts.length ? h('ul', { class: 'plain' }, counts.map(([k, n]) => h('li', {}, `${t(`exam.ev.${k}`)}: ${n}`))) : h('p', { class: 'muted' }, t('exam.report.integrity.none')));
  return page;
}

export function createExamView(ctx) {
  const { api, pane } = ctx;
  const ui = { templates: null, history: null, assigned: [], exam: null, err: null, busy: false, q: 1, rightTab: 'terminal', honor: false, openReport: null };
  const root = h('div', { class: 'exam-root' });
  const docs = createDocsView(ctx);
  let timer = null, poll = null, tick = null, remainAt = 0, remaining = 0, mounted = false;

  // ---- data ----
  async function loadLobby() {
    ui.err = null;
    try { [ui.templates, ui.history, ui.assigned, ui.groups] = await Promise.all([api.examTemplates(), api.exams(), api.myClassExams().catch(() => []), api.myClasses().catch(() => [])]); }
    catch (e) { ui.err = e; }
    const live = (ui.history || []).find((x) => LIVE.has(x.state));
    if (live && !ui.openReport) return open(live.id);
    render();
  }
  async function open(id) {
    try { ui.exam = await api.exam(id); ui.err = null; ui.q = Math.min(ui.q, (ui.exam.questions || []).length) || 1; }
    catch (e) { ui.err = e; ui.exam = null; }
    sync();
  }
  function sync(quiet = false) {
    clearTimeout(poll);
    const ex = ui.exam;
    if (ex) {
      remaining = ex.remaining_seconds; remainAt = Date.now();
      if (LIVE.has(ex.state)) poll = setTimeout(() => ex && refresh(), ex.state === 'RUNNING' ? 5000 : 2000);
    }
    if (!quiet) render();
  }
  async function refresh() {
    if (!mounted || !ui.exam) return;
    const before = ui.exam;
    try { ui.exam = await api.exam(before.id); ui.err = null; } catch (e) { ui.err = e; }
    // while the exam runs unchanged do not rebuild the page: the terminal and the question text keep their place
    sync(ui.exam && before.state === 'RUNNING' && ui.exam.state === 'RUNNING' && ui.exam.rev === before.rev);
  }
  async function act(fn, ok) {
    ui.busy = true; render();
    try { const r = await fn(); if (ok) toast(ok); return r; }
    catch (e) { toast(e.status === 409 ? t('exam.error.busy') : friendlyError(e), 'error'); }
    finally { ui.busy = false; }
    return null;
  }

  // ---- integrity events (informational) ----
  let lastEvent = {};
  function note(kind) {
    const ex = ui.exam;
    if (!mounted || !ex || ex.state !== 'RUNNING') return;
    const now = Date.now();
    if (now - (lastEvent[kind] || 0) < 1500) return;
    lastEvent[kind] = now;
    api.examEvent(ex.id, kind).catch(() => {});
  }
  // clicking into the docs iframe also blurs the window: that is the allowed reference, not leaving the exam
  const onBlur = () => { if (!(document.activeElement && document.activeElement.tagName === 'IFRAME')) note('blur'); };
  const onVis = () => { if (document.hidden) note('hidden'); };
  const onPaste = (e) => { if (!e.target.closest || !e.target.closest('.xterm')) note('paste'); };
  const onOffline = () => note('offline');

  // ---- render ----
  function render() {
    if (!mounted) return;
    clear(root);
    document.body.classList.toggle('exam-running', !!ui.exam && ['RUNNING', 'INFRA_BLOCKED'].includes(ui.exam.state));
    const ex = ui.exam;
    if (ui.err && !ex) { root.append(h('div', { class: 'page' }, errorBox(ui.err, ui.exam ? refresh : loadLobby))); return; }
    if (!ex) return renderLobby();
    if (['PROVISIONING', 'PREPARING'].includes(ex.state)) return renderPrep(ex);
    if (ex.state === 'READY') return renderRules(ex);
    if (['RUNNING', 'INFRA_BLOCKED'].includes(ex.state)) return renderRun(ex);
    if (ex.state === 'GRADING') return root.append(h('div', { class: 'page' }, emptyState(t('exam.grading'), null, h('span', { class: 'spinner' }))));
    if (ex.state === 'FINISHED') return renderReport(ex);
    root.append(h('div', { class: 'page' }, h('div', { class: 'alert error' }, icon('warn'), h('div', {}, h('strong', {}, ex.state === 'INVALID' ? t('exam.invalid.title') : t(`exam.state.${ex.state}`)), ex.message ? h('div', {}, ex.message) : null)),
      btn(t('exam.report.back'), { onclick: backToLobby })));
  }
  function backToLobby() { ui.exam = null; ui.openReport = true; loadLobby(); }

  /** Exams the instructor assigned to the learner's classes. Starting is possible only inside the window (the server enforces it too). */
  function assignedCard() {
    const stamp = (iso) => new Date(iso).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' });
    const rows = ui.assigned.map((x) => {
      const a = x.attempt;
      let action;
      if (x.can_start) action = btn(t('exam.start'), { iconName: 'play', cls: 'primary', disabled: ui.busy, onclick: async () => { const e = await act(() => api.startClassExam(x.id)); if (e) { ui.exam = e; ui.openReport = false; sync(); } } });
      else if (a) action = btn(t('inst.lobby.open'), { cls: 'small', onclick: () => { ui.openReport = false; open(a.id); } });
      else action = h('span', { class: 'muted' }, x.status === 'upcoming' ? t('inst.lobby.notYet') : t('inst.lobby.closed'));
      return h('div', { class: 'inst-assigned-row' }, h('div', { class: 'inst-assigned-main' }, h('strong', {}, x.title), h('div', { class: 'muted small-text' }, t('inst.lobby.class', { name: x.class }), x.minutes ? ` · ${t('exam.minutes', { n: x.minutes })}` : ''),
        h('div', { class: 'small-text' }, t('inst.lobby.window', { a: stamp(x.opens_at), b: stamp(x.closes_at) }))),
      badge(t(`inst.ex.status.${x.status}`), `inst-st-${x.status}`), a ? badge(a.score_pct != null ? `${Math.round(a.score_pct)} %` : t(`exam.state.${a.state}`), a.state === 'FINISHED' ? 'exstate-FINISHED' : 'tag') : null, action);
    });
    return h('section', { class: 'card inst-assigned' }, h('h3', {}, t('inst.lobby.title')), h('p', { class: 'muted small-text' }, t('inst.lobby.intro')), rows);
  }

  function renderLobby() {
    const page = h('div', { class: 'page exam-lobby' }, h('h2', {}, t('exam.title')), h('p', { class: 'muted' }, t('exam.intro')), h('h3', {}, t('exam.templates')));
    if ((ui.assigned || []).length) page.insertBefore(assignedCard(), page.querySelector('h3'));
    else if ((ui.groups || []).length) page.insertBefore(h('section', { class: 'card grp-card' }, ...ui.groups.map((g) => h('p', {}, icon('layers'), t('grp.lobbyNone', { name: g.name })))), page.querySelector('h3'));
    const cards = h('div', { class: 'exam-cards' });
    for (const tp of ui.templates || []) {
      cards.append(h('div', { class: 'excard' }, h('div', { class: 'row' }, badge(t(`exam.kind.${tp.kind}`), 'tag'), badge(tp.profile.toUpperCase(), 'tag')),
        h('h3', {}, tp.title),
        h('ul', { class: 'plain muted' }, h('li', {}, t('exam.minutes', { n: tp.minutes })), h('li', {}, t('exam.upto', { n: tp.max_tasks })), h('li', {}, t('exam.pass', { n: tp.pass_pct })),
          tp.own_clusters ? h('li', {}, t('exam.ownClusters', { n: tp.own_clusters })) : null),
        btn(t('exam.start'), { iconName: 'play', cls: 'primary', disabled: ui.busy, onclick: async () => { const e = await act(() => api.createExam(tp.id)); if (e) { ui.exam = e; ui.openReport = false; sync(); } } })));
    }
    page.append(cards, h('h3', {}, t('exam.history')));
    const hist = ui.history || [];
    if (!hist.length) page.append(h('p', { class: 'muted' }, t('exam.noHistory')));
    else page.append(h('table', { class: 'tbl' }, h('thead', {}, h('tr', {}, h('th', {}, t('exam.title')), h('th', {}, t('exam.created')), h('th', {}, ''), h('th', {}, t('exam.score')), h('th', {}, ''))),
      h('tbody', {}, hist.map((x) => h('tr', {}, h('td', {}, x.title), h('td', {}, (x.created_at || '').replace('T', ' ').slice(0, 16)), h('td', {}, badge(t(`exam.state.${x.state}`), `exstate-${x.state}`)),
        h('td', {}, x.result ? `${x.result.score_pct} %` : ''), h('td', {}, btn(t('exam.open'), { cls: 'small', onclick: () => { ui.openReport = false; open(x.id); } })))))));
    root.append(page);
  }

  function renderPrep(ex) {
    const p = ex.provision || {};
    root.append(h('div', { class: 'page exam-prep' }, h('h2', {}, ex.title), h('div', { class: 'row' }, badge(t(`exam.state.${ex.state}`), `exstate-${ex.state}`), h('span', { class: 'spinner' })),
      h('p', {}, t('exam.prep.clusters', { a: p.clusters_ready || 0, b: p.clusters_total || 0 })), h('p', {}, t('exam.prep.tasks', { a: p.tasks_ready || 0, b: p.tasks_total || 0 })),
      h('p', { class: 'muted' }, t('exam.prep.note')), btn(t('exam.abort'), { cls: 'danger', onclick: doAbort })));
  }
  async function doAbort() {
    if (!(await confirmDialog(t('exam.abort.confirmTitle'), t('exam.abort.confirmBody'), t('exam.abort')))) return;
    const r = await act(() => api.examAction(ui.exam.id, 'abort'));
    if (r) { ui.exam = r; sync(); }
  }

  function renderRules(ex) {
    const ok = h('input', { type: 'checkbox', id: 'honor', checked: ui.honor, onchange: (e) => { ui.honor = e.target.checked; startBtn.disabled = !ui.honor || ui.busy; } });
    const startBtn = btn(t('exam.begin', { minutes: ex.minutes }), { iconName: 'play', cls: 'primary', disabled: !ui.honor || ui.busy, onclick: doStart });
    root.append(h('div', { class: 'page exam-rules' }, h('h2', {}, ex.title), h('div', { class: 'row' }, badge(t('exam.state.READY'), 'exstate-READY')),
      h('h3', {}, t('exam.rules.title')),
      h('ol', { class: 'rules' }, [1, 2, 3, 4, 5, 6].map((n) => h('li', {}, t(`exam.rules.${n}`, { minutes: ex.minutes, tasks: ex.tasks })))),
      h('label', { class: 'honor', for: 'honor' }, ok, ' ', t('exam.rules.honor')), h('div', { class: 'row' }, startBtn, btn(t('exam.abort'), { cls: 'danger', onclick: doAbort }))));
  }
  async function doStart() {
    const r = await act(() => api.examAction(ui.exam.id, 'start'));
    if (r) { ui.exam = r; ui.q = 1; sync(); }
  }

  // ---- running ----
  const qBox = h('div', { class: 'exam-q' });
  function renderRun(ex) {
    const paused = ex.state === 'INFRA_BLOCKED';
    const qs = ex.questions;
    const cur = qs.find((q) => q.idx === ui.q) || qs[0];
    const clockEl = h('span', { class: `exam-clock ${paused ? 'paused' : ''}`, 'aria-label': t('exam.left') }, clock(remaining));
    clockEl.id = 'exam-clock';
    const bar = h('div', { class: 'exam-bar' }, h('strong', {}, ex.title), h('span', { class: 'muted small-text' }, t('exam.left')), clockEl,
      paused ? badge(t('exam.state.INFRA_BLOCKED'), 'exstate-INFRA_BLOCKED') : null, h('div', { class: 'spacer' }),
      paused ? btn(t('exam.resume'), { iconName: 'play', cls: 'primary', disabled: ui.busy, onclick: doResume })
        : btn(t('exam.problem'), { iconName: 'warn', disabled: ui.busy || ex.pause_left_seconds <= 0, onclick: doProblem }),
      btn(t('exam.submit'), { iconName: 'check', cls: 'primary', disabled: ui.busy, onclick: doSubmit }));
    const nav = h('div', { class: 'exam-nav', role: 'tablist', 'aria-label': t('exam.title') }, qs.map((q) => h('button', { class: `qbtn ${q.idx === cur.idx ? 'sel' : ''} ${q.flagged ? 'flagged' : ''}`, type: 'button', role: 'tab',
      'aria-selected': String(q.idx === cur.idx), title: `${t('exam.question', { n: q.idx })} · ${t('exam.weight', { n: q.weight })}`, onclick: () => selectQ(q.idx) }, String(q.idx), q.flagged ? '⚑' : '')));
    const unitNo = ex.units.findIndex((u) => u.id === cur.unit) + 1;
    const left = h('section', { class: 'pane left-pane', 'aria-label': t('exam.question', { n: cur.idx }) }, h('div', { class: 'pane-head' }, nav),
      h('div', { class: 'pane-body' }, h('div', { class: 'row wrap' }, h('h2', { class: 'qtitle' }, t('exam.question', { n: cur.idx })), badge(t('exam.weight', { n: cur.weight }), 'tag'), badge(t('exam.cluster', { n: unitNo }), 'tag'),
        btn(cur.flagged ? t('exam.unflag') : t('exam.flag'), { cls: 'small', onclick: () => doFlag(cur) })), paused ? h('div', { class: 'alert warn' }, icon('warn'), t('exam.paused')) : null,
        cur.text_md ? markdownBlock(cur.text_md) : null));
    const term = h('div', { class: 'exam-term' }, pane.el);
    const docEl = h('div', { class: 'exam-docs', hidden: ui.rightTab !== 'docs' }, docs.el);
    term.hidden = ui.rightTab !== 'terminal';
    const rtabs = h('div', { class: 'tabs exam-rtabs', role: 'tablist' }, ['terminal', 'docs'].map((k) => h('button', { class: 'tab-btn', type: 'button', role: 'tab', 'aria-selected': String(ui.rightTab === k),
      onclick: () => { ui.rightTab = k; if (k === 'docs') docs.mount(); render(); pane.mounted(); } }, t(`exam.${k}`))));
    const right = h('div', { class: 'exam-right' }, rtabs, term, docEl);
    root.append(bar, h('div', { class: 'two-pane exam-split' }, left, right));
    const unit = ex.units.find((u) => u.id === cur.unit);
    if (unit) pane.bind({ id: unit.id, type: 'exam', state: paused ? 'PAUSED' : unit.state, targets: unit.targets, message: null });
    pane.mounted();
  }
  function selectQ(i) { ui.q = i; render(); }
  async function doFlag(q) {
    q.flagged = !q.flagged; render();
    api.examFlag(ui.exam.id, q.idx, q.flagged).catch((e) => { q.flagged = !q.flagged; render(); toast(friendlyError(e), 'error'); });
  }
  async function doSubmit() {
    const flagged = ui.exam.questions.filter((q) => q.flagged).length;
    if (!(await confirmDialog(t('exam.submit.confirmTitle'), t('exam.submit.confirmBody') + (flagged ? t('exam.submit.unflagged', { n: flagged }) : ''), t('exam.submit')))) return;
    const r = await act(() => api.examAction(ui.exam.id, 'submit'));
    if (r) { pane.bind(null); ui.exam = r; sync(); }
  }
  async function doProblem() {
    if (!(await confirmDialog(t('exam.problem.confirmTitle'), t('exam.problem.confirmBody', { s: ui.exam.pause_left_seconds }), t('exam.problem')))) return;
    const r = await act(() => api.examAction(ui.exam.id, 'problem'));
    if (r) { ui.exam = r; sync(); }
  }
  async function doResume() {
    const r = await act(() => api.examAction(ui.exam.id, 'resume'));
    if (r) { ui.exam = r; sync(); }
  }

  // ---- report ----
  function renderReport(ex) {
    root.append(h('div', { class: 'page exam-report' }, h('h2', {}, `${t('exam.report.title')}: ${ex.title}`), examReportBody(ex), btn(t('exam.report.back'), { onclick: backToLobby })));
  }

  return {
    el: root,
    mount() {
      mounted = true;
      window.addEventListener('blur', onBlur); document.addEventListener('visibilitychange', onVis); document.addEventListener('paste', onPaste, true); window.addEventListener('offline', onOffline);
      tick = setInterval(() => {
        const ex = ui.exam;
        if (!ex || ex.state !== 'RUNNING') return;
        const left = Math.max(0, ex.remaining_seconds - Math.floor((Date.now() - remainAt) / 1000));
        remaining = left;
        const el = document.getElementById('exam-clock');
        if (el) { el.textContent = clock(left); el.classList.toggle('low', left <= 300); }
        if (left === 0) { clearInterval(tick); tick = null; setTimeout(refresh, 1500); }
      }, 1000);
      const want = hashParams().get('id');                 // deep link to one exam (for example its report)
      if (want) { ui.openReport = false; open(want); }
      else if (ui.exam && LIVE.has(ui.exam.state)) refresh(); else loadLobby();
    },
    unmount() {
      mounted = false;
      clearTimeout(poll); clearInterval(tick);
      window.removeEventListener('blur', onBlur); document.removeEventListener('visibilitychange', onVis); document.removeEventListener('paste', onPaste, true); window.removeEventListener('offline', onOffline);
      document.body.classList.remove('exam-running');
    },
    onStore() {},
  };
}
