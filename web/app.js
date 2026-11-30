// KubeArena dashboard entry point.
import { createApi } from './js/api.js';
import { SessionStore } from './js/session.js';
import { createRouter } from './js/router.js';
import { TerminalPane } from './js/terminal.js';
import { h, clear, icon, btn, toast } from './js/dom.js';
import { formatCountdown, stateLabel, isGone, friendlyError, canAct, domainLabel } from './js/state.js';
import { badge, errorBox } from './js/views/components.js';
import { createPracticeView } from './js/views/practice.js';
import { createPlaygroundView } from './js/views/playground.js';
import { createProgressView } from './js/views/progress.js';
import { createAdminView } from './js/views/admin.js';
import { createLearningView } from './js/views/learning.js';
import { createDocsView } from './js/views/docs.js';
import { createExamView } from './js/views/exam.js';
import { createProfileView } from './js/views/profile.js';
import { createInstructorView } from './js/views/instructor.js';
import { t, LOCALES, getLang, setLang } from './js/i18n.js';
import { createTutor } from './js/tutor.js';
import { groupSummary } from './js/groups.js';

const app = document.getElementById('app');
const api = createApi({ onUnauthenticated: () => { location.href = '/welcome.html'; } });

async function boot() {
  let me, config;
  try { [me, config] = await Promise.all([api.me(), api.config()]); }
  catch (e) {
    if (e.status === 401) return;
    clear(app).append(h('main', { class: 'page' }, errorBox(e, boot), h('p', { class: 'muted' }, t('shell.startFail'))));
    return;
  }
  config.features = config.features || {};
  const store = new SessionStore(api);
  const pane = new TerminalPane();
  const ctx = { api, me, config, store, pane };

  const routes = ['learning', 'practice', 'playground', 'progress', 'docs'];
  const views = { learning: createLearningView(ctx), practice: createPracticeView(ctx), progress: createProgressView(ctx), docs: createDocsView(ctx) };
  if (config.features.playground) views.playground = createPlaygroundView(ctx); else routes.splice(routes.indexOf('playground'), 1);
  if (config.features.mock_exam) { views.exam = createExamView(ctx); routes.splice(routes.indexOf('progress'), 0, 'exam'); }
  const roles = new Set(me.roles || (me.is_admin ? ['admin'] : []));
  ctx.roles = roles;
  if (roles.has('instructor') || roles.has('admin')) { views.instructor = createInstructorView(ctx); routes.push('instructor'); }
  if (roles.has('admin')) { views.admin = createAdminView(ctx); routes.push('admin'); }
  views.profile = createProfileView(ctx); routes.push('profile');
  const menuOnly = new Set(['progress', 'profile']);     // reached from the account menu, not from the top bar
  const labels = Object.fromEntries(['exam', 'learning', 'practice', 'playground', 'progress', 'docs', 'instructor', 'admin', 'profile'].map((k) => [k, t(`nav.${k}`)]));

  // ---- shell ----
  const langSel = h('select', { class: 'lang-sel', 'aria-label': t('common.language'), onchange: (e) => setLang(e.target.value) },
    Object.entries(LOCALES).map(([k, v]) => h('option', { value: k, selected: k === getLang() }, v)));
  const groupLine = h('div', { class: 'menu-group small-text', hidden: true });
  const menuLink = (href, label, ic) => h('a', { class: 'menu-item', href, onclick: () => { userMenu.open = false; } }, icon(ic), label);
  const userMenu = h('details', { class: 'usermenu' }, h('summary', { 'aria-label': t('shell.account') }, h('span', { class: 'avatar', 'aria-hidden': 'true' }, me.username.slice(0, 1).toUpperCase()), h('span', { class: 'uname' }, me.username), me.is_admin ? badge(t('shell.admin'), 'tag') : null),
    h('div', { class: 'usermenu-body' },
      h('div', { class: 'menu-head' }, h('span', { class: 'avatar big', 'aria-hidden': 'true' }, me.username.slice(0, 1).toUpperCase()), h('div', {}, h('strong', {}, me.username), h('div', { class: 'muted small-text' }, me.email || ''), groupLine)),
      menuLink('#/profile', t('menu.profile'), 'terminal'), menuLink('#/progress', t('nav.progress'), 'layers'),
      config.features.mock_exam ? menuLink('#/exam', t('menu.exams'), 'clock') : null,
      h('label', { class: 'menu-lang' }, h('span', { class: 'small-text muted' }, t('common.language')), langSel),
      h('a', { class: 'menu-item danger', href: '/auth/logout' }, icon('logout'), t('shell.logout'))));
  api.myClasses().then((list) => { if (list && list.length) { groupLine.textContent = groupSummary(list); groupLine.title = groupLine.textContent; groupLine.hidden = false; } }).catch(() => {});
  document.addEventListener('click', (e) => { if (userMenu.open && !userMenu.contains(e.target)) userMenu.open = false; });
  const nav = h('nav', { class: 'nav', 'aria-label': 'Main' });
  const sessionBar = h('div', { class: 'sessionbar', 'aria-live': 'polite' });
  const connEl = h('span', { class: 'muted small-text', role: 'status' });
  const view = h('main', { id: 'view', tabindex: '-1' });
  const header = h('header', { class: 'topbar' }, h('a', { class: 'brand', href: '#/learning', 'aria-label': 'CNLab KubeArena, home' },
    h('img', { class: 'brand-logo', src: 'kubearena-icon.svg', alt: '' }),
    h('span', { class: 'brand-text' }, h('span', { class: 'brand-name' }, 'Kube', h('span', { class: 'brand-accent' }, 'Arena')),
      h('span', { class: 'brand-lab' }, 'CNLab'))), nav, h('div', { class: 'spacer' }), sessionBar, connEl, userMenu);
  const footer = h('footer', { class: 'footer' },
    h('span', null, t('shell.designed'), ' ', h('strong', null, 'CNLab'), ' · KubeArena v', config.version || ''),
    h('span', { class: 'muted' }, t('shell.tagline')));
  clear(app).append(h('a', { class: 'skip', href: '#view' }, t('shell.skip')), header, view, footer);
  const tutor = createTutor({ api, store, config });
  document.body.append(tutor.el);

  let current = null;
  const router = createRouter({ routes, fallback: 'learning', onRoute(name) {
    if (current && views[current] && views[current].unmount) views[current].unmount();
    current = name;
    clear(view);
    view.append(views[name].el);
    views[name].mount();
    renderNav(); document.title = `${labels[name]} · CNLab KubeArena`;
  } });

  function renderNav() {
    clear(nav);
    for (const r of routes.filter((x) => !menuOnly.has(x))) nav.append(h('a', { href: `#/${r}`, 'aria-current': current === r ? 'page' : null }, labels[r]));
  }

  async function extend() {
    try { store.setSession(await api.extend(store.session.id)); toast(t('shell.extended')); } catch (e) { toast(friendlyError(e), 'error'); }
  }
  function renderSessionBar() {
    const s = store.session;
    clear(sessionBar);
    if (!s || isGone(s.state)) return;
    const title = s.type === 'practice' && s.task ? s.task.title : t('shell.playgroundCrumb');
    sessionBar.append(h('span', { class: 'crumb', title: s.task ? `${domainLabel(s.task.domain)} ▸ ${title}` : null }, s.type === 'practice' ? t('shell.practiceCrumb') : t('shell.playgroundCrumb'), s.task ? ` ▸ ${title}` : ''),
      badge(stateLabel(s.state), `state-${s.state}`),
      s.state === 'INVALID' ? '' : h('span', { class: 'timer', title: t('shell.timeLeft') }, icon('clock'), h('span', { dataset: { countdown: s.expires_at } }, formatCountdown(s.expires_at))),
      s.state === 'INVALID' ? btn(t('shell.dismiss'), { cls: 'small', onclick: () => store.dismiss() }) : btn(t('shell.extend'), { cls: 'small', onclick: extend }));
  }
  setInterval(() => {
    for (const el of document.querySelectorAll('[data-countdown]')) el.textContent = formatCountdown(el.dataset.countdown);
  }, 1000);

  store.subscribe((kind) => {
    if (kind === 'session') { pane.bind(store.session && !isGone(store.session.state) ? store.session : null); renderSessionBar(); }
    if (kind === 'mode') connEl.textContent = store.mode === 'poll' ? (store.error ? t('shell.offline') : t('shell.polling')) : '';
    if (current && views[current]) views[current].onStore(kind);
  });

  router.start();
  try { await store.resume(); }
  catch (e) { if (e.status !== 401) { toast(friendlyError(e), 'error'); } }
  // refresh scenario statuses after a session ends
  let wasLive = false;
  store.subscribe((kind) => {
    if (kind !== 'session') return;
    const live = !!store.session && !isGone(store.session.state);
    if (wasLive && !live && views.practice.refreshScenarios) views.practice.refreshScenarios();
    wasLive = live;
  });
}

boot();
