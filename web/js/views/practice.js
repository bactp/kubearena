import { attachSplitter } from '../split.js';
import { hashParams } from '../router.js';
import { h, clear, btn, icon, confirmDialog, toast } from '../dom.js';
import { filterScenarios, domainsOf, scenarioDomain, domainLabel, difficultyLabel, isBusy, canAct, HintState, friendlyError, formatCountdown, stateLabel } from '../state.js';
import { t } from '../i18n.js';
import { badge, statusBadge, difficulty, markdownBlock, errorBox, emptyState, StateBlock } from './components.js';

export function createPracticeView(ctx) {
  const { api, store, pane } = ctx;
  const ui = { tab: 'tasks', filters: { profile: '', domain: '', difficulty: '', status: '', sort: 'recommended', q: '' }, selected: null, picking: false,
    scenarios: null, loadError: null, check: null, checking: false, busy: false, hints: null, hintKey: '', hintErr: null };

  const tabs = { tasks: h('div', { class: 'tabpanel tasks-panel' }), task: h('div', { class: 'tabpanel' }), hints: h('div', { class: 'tabpanel' }) };
  const tabBar = h('div', { class: 'tabs', role: 'tablist', 'aria-label': t('practice.panels') });
  const left = h('section', { class: 'pane left-pane', 'aria-label': t('practice.tab.task') }, h('div', { class: 'pane-head' }, tabBar), h('div', { class: 'pane-body' }, tabs.tasks, tabs.task, tabs.hints));
  const root = h('div', { class: 'two-pane' }, left);
  const stateBlock = new StateBlock();

  const session = () => store.session;
  const practice = () => (store.session && store.session.type === 'practice' && !['ENDED', 'DESTROYED'].includes(store.session.state) ? store.session : null);

  function setTab(t) { ui.tab = t; renderTabs(); if (t === 'hints') syncHints(); }
  function renderTabs() {
    clear(tabBar);
    for (const [id, label] of [['tasks', t('practice.tab.tasks')], ['task', t('practice.tab.task')], ['hints', t('practice.tab.hints')]]) {
      const sel = ui.tab === id;
      tabBar.append(h('button', { class: 'tab-btn', type: 'button', role: 'tab', 'aria-selected': String(sel), onclick: () => setTab(id), onkeydown: tabKeys }, label));
      tabs[id].hidden = !sel;
    }
  }
  function tabKeys(e) {
    const order = ['tasks', 'task', 'hints'];
    const i = order.indexOf(ui.tab);
    if (e.key === 'ArrowRight') { setTab(order[(i + 1) % 3]); tabBar.children[(i + 1) % 3].focus(); }
    if (e.key === 'ArrowLeft') { setTab(order[(i + 2) % 3]); tabBar.children[(i + 2) % 3].focus(); }
  }

  // ---- Tasks tab ----
  const listBox = h('div', { class: 'task-list', role: 'list' });
  const detailBox = h('div', { class: 'task-detail' });
  const filterBox = h('form', { class: 'filters', onsubmit: (e) => e.preventDefault() });
  const searchInput = h('input', { type: 'search', placeholder: t('practice.search'), 'aria-label': t('practice.search'), oninput: (e) => { ui.filters.q = e.target.value; renderList(); } });
  const opt = (v, label, sel) => h('option', { value: v, selected: sel }, label);
  const profSel = h('select', { 'aria-label': t('practice.allProfiles'), onchange: (e) => { ui.filters.profile = e.target.value; ui.filters.domain = ''; renderFilters(); renderList(); } },
    opt('', t('practice.allProfiles')), opt('cka', 'CKA'), opt('ckad', 'CKAD'));
  const domSel = h('select', { 'aria-label': t('practice.allDomains'), onchange: (e) => { ui.filters.domain = e.target.value; renderList(); } });
  const diffSel = h('select', { 'aria-label': t('practice.anyDifficulty'), onchange: (e) => { ui.filters.difficulty = e.target.value; renderList(); } },
    opt('', t('practice.anyDifficulty')), opt('1', t('diff.1')), opt('2', t('diff.2')), opt('3', t('diff.3')));
  const statSel = h('select', { 'aria-label': t('practice.anyStatus'), onchange: (e) => { ui.filters.status = e.target.value; renderList(); } },
    opt('', t('practice.anyStatus')), opt('unsolved', t('practice.unsolved')), opt('solved', t('status.solved')));
  const sortSel = h('select', { 'aria-label': t('practice.sort.recommended'), onchange: (e) => { ui.filters.sort = e.target.value; renderList(); } },
    ['recommended', 'easiest', 'hardest', 'title'].map((k) => opt(k, t(`practice.sort.${k}`), k === ui.filters.sort)));
  const countEl = h('span', { class: 'muted small-text', role: 'status' });
  filterBox.append(searchInput, h('div', { class: 'row wrap' }, profSel, domSel, diffSel, statSel, sortSel, countEl));
  tabs.tasks.append(h('div', { class: 'pickbanner', hidden: true, id: 'pickbanner' }), filterBox, listBox, detailBox);

  function renderFilters() {
    clear(domSel).append(h('option', { value: '' }, t('practice.allDomains')));
    for (const d of domainsOf(ui.scenarios || [], ui.filters.profile)) domSel.append(h('option', { value: d, selected: d === ui.filters.domain }, domainLabel(d)));
  }
  async function loadScenarios() {
    ui.loadError = null;
    try { ui.scenarios = await api.scenarios(); renderFilters(); }
    catch (e) { ui.loadError = e; }
    renderList();
  }
  function renderList() {
    clear(listBox);
    tabs.tasks.querySelector('#pickbanner').hidden = !ui.picking;
    tabs.tasks.querySelector('#pickbanner').textContent = ui.picking ? t('practice.pick') : '';
    if (ui.loadError) { listBox.append(errorBox(ui.loadError, loadScenarios)); return renderDetail(); }
    if (!ui.scenarios) { listBox.append(h('p', { class: 'muted pad' }, t('practice.loading'))); return renderDetail(); }
    const rows = filterScenarios(ui.scenarios, ui.filters);
    countEl.textContent = t('practice.count', { n: rows.length });
    if (!rows.length) listBox.append(emptyState(t('practice.noMatch'), t('practice.noMatchHint')));
    for (const sc of rows) {
      const sel = ui.selected === sc.id;
      const dom = domainLabel(scenarioDomain(sc, ui.filters.profile));
      listBox.append(h('button', { class: `task-row ${sel ? 'sel' : ''} ${sc.available ? '' : 'unavailable'}`, type: 'button', role: 'listitem', 'aria-pressed': String(sel),
        'aria-disabled': sc.available ? null : 'true', title: sc.available ? sc.title : (sc.availability_note || t('practice.notAvailable')),
        onclick: () => { ui.selected = sc.id; renderList(); } },
        h('span', { class: 'tr-main' }, h('span', { class: 'tr-title' }, sc.title), h('span', { class: 'muted small-text' }, dom)),
        h('span', { class: 'tr-side' }, h('span', { class: 'diffline' }, difficulty(sc.difficulty), h('span', { class: 'small-text muted' }, difficultyLabel(sc.difficulty))), statusBadge(sc.status))));
    }
    renderDetail();
  }
  function renderDetail() {
    clear(detailBox);
    const sc = (ui.scenarios || []).find((x) => x.id === ui.selected);
    if (!sc) { detailBox.append(h('p', { class: 'muted pad' }, t('practice.selectHint'))); return; }
    const active = practice();
    const profs = Object.entries(sc.profiles || {}).map(([p, v]) => `${p.toUpperCase()} · ${domainLabel(v.domain)} · ${v.competency}`);
    detailBox.append(h('h3', {}, sc.title),
      h('div', { class: 'row wrap' }, difficulty(sc.difficulty), statusBadge(sc.status), ...(sc.tags || []).map((t) => badge(t, 'tag'))),
      h('ul', { class: 'plain muted' }, profs.map((p) => h('li', {}, p))),
      !sc.available ? h('div', { class: 'alert warn' }, icon('warn'), sc.availability_note || t('practice.notAvailableLong')) : '');
    if (active && canAct(active.state) && ui.picking && sc.id !== active.scenario_id) {
      detailBox.append(btn(t('practice.switch'), { iconName: 'skip', cls: 'primary', disabled: !sc.available || ui.busy, onclick: () => doNext(sc.id) }));
    } else if (active) {
      detailBox.append(h('p', { class: 'muted' }, t('practice.haveActive')));
    } else if (store.session && store.session.type === 'playground' && store.session.state !== 'INVALID') {
      detailBox.append(h('p', { class: 'muted' }, t('practice.havePlayground')));
    } else {
      detailBox.append(btn(t('practice.start'), { iconName: 'play', cls: 'primary', disabled: !sc.available || ui.busy, onclick: () => doStart(sc.id) }));
    }
  }

  async function guard(fn, okMsg) {
    ui.busy = true; renderAll();
    try { const r = await fn(); if (okMsg) toast(okMsg); return r; }
    catch (e) { toast(friendlyError(e), 'error'); }
    finally { ui.busy = false; renderAll(); }
  }
  async function doStart(id) {
    const s = await guard(() => api.createSession({ type: 'practice', scenario_id: id, seed: null }));
    if (s) { ui.check = null; ui.picking = false; store.adopt(s); setTab('task'); }
  }
  async function doNext(id) {
    const s = await guard(() => api.next(session().id, id));
    if (s) { ui.check = null; ui.picking = false; store.setSession(s); store.watch(s.id); setTab('task'); }
  }

  // ---- Task tab ----
  const taskHead = h('div', { class: 'task-head' });
  const taskText = h('div', { class: 'task-text' });
  const actions = h('div', { class: 'actions', role: 'group', 'aria-label': t('practice.taskActions') });
  const resultBox = h('div', { class: 'check-result', 'aria-live': 'polite' });
  tabs.task.append(taskHead, stateBlock.el, taskText, actions, resultBox);
  let textKey = '';

  function renderTask() {
    const s = practice() || (store.session && store.session.state === 'INVALID' ? store.session : null);
    const none = !s;
    stateBlock.el.hidden = none; taskHead.hidden = none; actions.hidden = none; resultBox.hidden = none;
    if (none) {
      taskText.textContent = '';
      textKey = '';
      taskText.append(emptyState(t('practice.noTask'), t('practice.noTaskHint'), btn(t('practice.browse'), { onclick: () => setTab('tasks') })));
      return;
    }
    if (taskText.querySelector('.empty')) { clear(taskText); textKey = ''; }
    stateBlock.update(store);
    clear(taskHead);
    if (s.task) taskHead.append(h('h2', {}, s.task.title), h('div', { class: 'row wrap muted' }, difficulty(s.task.difficulty), badge(domainLabel(s.task.domain), 'tag'), h('span', {}, t('practice.attempt', { n: s.attempt })), h('span', {}, t('practice.hintsUsed', { n: s.hints_used })), s.solution_viewed ? badge(t('practice.solutionViewed'), 'st-solved_assisted') : null));
    const key = `${s.id}|${s.attempt}|${s.task ? s.task.text_md : ''}`;
    if (key !== textKey) { textKey = key; clear(taskText); if (s.task) taskText.append(markdownBlock(s.task.text_md)); }
    const act = canAct(s.state) && !ui.busy && !ui.checking;
    clear(actions).append(
      btn(t('practice.check'), { iconName: 'check', cls: 'primary', disabled: !act, onclick: doCheck }),
      btn(t('practice.hint'), { iconName: 'bulb', disabled: !act && s.state !== 'CHECKING' ? true : false, onclick: () => { setTab('hints'); } }),
      btn(t('practice.solution'), { iconName: 'book', disabled: s.state === 'INVALID', onclick: () => { setTab('hints'); askSolution(); } }),
      btn(t('practice.next'), { iconName: 'skip', disabled: !act, onclick: () => { ui.picking = true; setTab('tasks'); renderList(); } }),
      btn(t('practice.restart'), { iconName: 'undo', disabled: !act, onclick: doRestart }),
      btn(t('practice.end'), { iconName: 'stop', cls: 'danger', disabled: ui.busy, onclick: doEnd }));
    renderResult(s);
  }
  async function doCheck() {
    const s = session();
    ui.checking = true; renderAll();
    try {
      ui.check = await api.check(s.id, true);
      toast(ui.check.outcome === 'PASS' ? t('practice.checkPass') : t('practice.checkOutcome', { o: ui.check.outcome }));
    } catch (e) { ui.check = { error: e }; }
    ui.checking = false;
    store.refresh().catch(() => {});
    renderAll();
  }
  async function doRestart() {
    if (!(await confirmDialog(t('practice.restart.title'), t('practice.restart.body'), t('practice.restart')))) return;
    const s = await guard(() => api.restart(session().id));
    if (s) { ui.check = null; store.setSession(s); store.watch(s.id); }
  }
  async function doEnd() {
    if (!(await confirmDialog(t('practice.end.title'), t('practice.end.body'), t('practice.end')))) return;
    await guard(() => api.remove(session().id), t('practice.end.done'));
    store.refresh().catch(() => {});
  }
  function renderResult(s) {
    clear(resultBox);
    if (ui.checking || s.state === 'CHECKING') { resultBox.append(h('p', { class: 'muted' }, h('span', { class: 'spinner' }), ' ', t('practice.running'))); return; }
    if (ui.check && ui.check.error) { resultBox.append(errorBox(ui.check.error, doCheck)); return; }
    const c = ui.check || s.last_check;
    if (!c) return;
    resultBox.append(h('div', { class: `outcome ${c.outcome}` }, h('strong', {}, c.outcome === 'PASS' ? 'PASS' : c.outcome === 'FAIL' ? 'FAIL' : 'INVALID'),
      h('span', {}, ' ', t('practice.criteriaPassed', { a: c.required_passed, b: c.required_total })), c.seconds != null ? h('span', { class: 'muted' }, ' ', t('practice.inSeconds', { s: c.seconds })) : null),
      h('ul', { class: 'criteria' }, (c.criteria || []).map((k) => h('li', { class: `crit ${k.status}` },
        h('span', { class: 'crit-icon', 'aria-label': k.status }, icon(k.status === 'pass' ? 'check' : k.status === 'fail' ? 'x' : 'warn')),
        h('div', {}, h('div', {}, h('code', {}, k.id), ' ', k.required ? badge(t('practice.required'), 'req') : badge(t('practice.optional'), 'tag'), ' ', h('span', { class: 'muted' }, k.status)),
          k.evidence ? h('div', { class: 'evidence muted' }, k.evidence) : null)))));
  }

  // ---- Hints tab ----
  const hintBox = h('div', { class: 'hints' });
  tabs.hints.append(hintBox);
  async function syncHints() {
    const s = practice();
    if (!s) { ui.hints = null; ui.hintKey = ''; return renderHints(); }
    const key = `${s.id}|${s.scenario_id}|${s.attempt}`;
    if (key === ui.hintKey && ui.hints) return renderHints();
    ui.hintKey = key;
    let count = 3;
    try { count = (await api.scenario(s.scenario_id)).hint_count || 3; } catch { /* keep default */ }
    const hs = new HintState(count);
    ui.hints = hs;
    for (let n = 1; n <= s.hints_used && n <= count; n++) { // re-read hints already revealed (idempotent)
      try { hs.addHint(n, (await api.hint(s.id, n)).text_md); } catch { break; }
    }
    renderHints();
  }
  async function revealHint() {
    const s = practice(), hs = ui.hints;
    const n = hs.nextHint;
    ui.hintErr = null; ui.busy = true; renderHints();
    try { hs.addHint(n, (await api.hint(s.id, n)).text_md); store.refresh().catch(() => {}); }
    catch (e) { if (e.status === 404) hs.hintsExhausted(); else ui.hintErr = e; }
    ui.busy = false; renderHints();
  }
  async function askSolution() {
    await syncHints();
    const hs = ui.hints, s = practice();
    if (!hs || !s || hs.solutionStatus !== 'hidden') return;
    hs.askSolution(); renderHints();
    if (!(await confirmDialog(t('practice.solution.confirmTitle'), t('practice.solution.confirmBody'), t('practice.solution')))) { hs.cancelSolution(); return renderHints(); }
    hs.confirmSolution(); renderHints();
    try { hs.solutionLoaded((await api.solution(s.id)).explanation_md); store.refresh().catch(() => {}); }
    catch (e) { hs.solutionFailed(); ui.hintErr = e; }
    renderHints();
  }
  function renderHints() {
    clear(hintBox);
    const s = practice(), hs = ui.hints;
    if (!s) { hintBox.append(emptyState(t('practice.noTask'), t('practice.noTaskHints'))); return; }
    if (!hs) { hintBox.append(h('p', { class: 'muted pad' }, t('common.loading'))); return; }
    if (ui.hintErr) hintBox.append(errorBox(ui.hintErr));
    hintBox.append(h('p', { class: 'muted' }, t('practice.hints.count', { a: hs.revealed, b: hs.hintCount })));
    hs.hints.forEach((t, i) => hintBox.append(h('details', { class: 'hint', open: true }, h('summary', {}, t('practice.hints.n', { n: i + 1 })), markdownBlock(t))));
    hintBox.append(btn(hs.canReveal() ? t('practice.hints.reveal', { n: hs.nextHint }) : t('practice.hints.none'), { iconName: 'bulb', disabled: !hs.canReveal() || ui.busy || !canAct(s.state) && s.state !== 'CHECKING', onclick: revealHint }));
    hintBox.append(h('hr'));
    if (hs.solutionStatus === 'shown') hintBox.append(h('h3', {}, t('practice.solution.title')), h('p', { class: 'muted' }, t('practice.solution.assisted')), markdownBlock(hs.solution));
    else hintBox.append(btn(hs.solutionStatus === 'loading' ? t('practice.solution.loading') : t('practice.solution'), { iconName: 'book', disabled: hs.solutionStatus !== 'hidden', onclick: askSolution }));
  }

  function renderAll() { renderTask(); renderDetail(); renderHints(); }
  function banner() {
    const s = store.session;
    if (s && s.type === 'playground' && !['ENDED', 'DESTROYED'].includes(s.state)) {
      root.prepend(h('div', { class: 'alert warn banner', id: 'pgbanner' }, t('practice.playgroundBanner'), h('a', { href: '#/playground' }, t('practice.goPlayground'))));
    } else { const old = root.querySelector('#pgbanner'); if (old) old.remove(); }
  }

  return {
    el: root,
    mount() {
      root.append(pane.el);
      attachSplitter(root, pane.el, 'practice');
      pane.setExtraTabs(ctx.config.features.editor ? ['Editor'] : []);      // the documentation has its own page (#/docs)
      const wanted = hashParams().get('task');            // from a Learning lesson: preselect that task
      if (wanted) { ui.selected = wanted; ui.tab = 'tasks'; ui.picking = !!practice(); history.replaceState(null, '', '#/practice'); }
      else if (practice() && ui.tab === 'tasks' && !ui.selected) ui.tab = 'task';
      renderTabs(); renderAll(); banner();
      if (!ui.scenarios) loadScenarios(); else renderList();
      pane.mounted();
    },
    onStore(kind) {
      if (kind === 'log' || kind === 'session' || kind === 'mode') { banner(); renderTask(); if (kind === 'session') { renderDetail(); const s = practice(); if (s && ui.hints && ui.hintKey !== `${s.id}|${s.scenario_id}|${s.attempt}`) syncHints(); } }
    },
    refreshScenarios: () => api.scenarios().then((l) => { ui.scenarios = l; renderList(); }).catch(() => {}),
  };
}
