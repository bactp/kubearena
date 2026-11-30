// Admin Console: a left sidebar and one module per area, reached at #/admin/<module> (default: overview).
//   overview · users · sessions · exams · infra · content · settings
import { h, clear, icon } from '../dom.js';
import { errorBox } from './components.js';
import { t } from '../i18n.js';
import { hashPath, hashParams } from '../router.js';
import { overviewModule } from './admin/overview.js';
import { usersModule } from './admin/users.js';
import { sessionsModule } from './admin/sessions.js';
import { examsModule } from './admin/exams.js';
import { infraModule } from './admin/infra.js';
import { contentModule } from './admin/content.js';
import { settingsModule } from './admin/settings.js';

export { accountStatus, bulkNames, parseUserList } from './admin/users.js';

export const MODULES = ['overview', 'users', 'sessions', 'exams', 'infra', 'content', 'settings'];
const ICON = { overview: 'layers', users: 'terminal', sessions: 'play', exams: 'clock', infra: 'stop', content: 'book', settings: 'refresh' };
const LEGACY_TAB = { users: 'users', sessions: 'sessions', exams: 'exams', audit: 'settings', overview: 'overview' };   // #/admin?tab=...

/** The module named by the address: "#/admin/sessions" -> sessions; unknown or missing -> overview; legacy "?tab=" is honoured. */
export function moduleFromHash(hash) {
  const m = hashPath(hash)[1];
  if (MODULES.includes(m)) return m;
  const tab = hashParams(hash).get('tab');
  return LEGACY_TAB[tab] || 'overview';
}

export function createAdminView(ctx) {
  const { api } = ctx;
  const root = h('div', { class: 'page admin adm-page' });
  const nav = h('nav', { class: 'adm-nav', 'aria-label': t('adm.title') });
  const content = h('div', { class: 'adm-content' });
  root.append(h('div', { class: 'adm-layout' }, nav, content));
  let current = 'overview';
  let timer = null;
  let seq = 0;
  const env = { api, ctx, reload: () => load() };
  const modules = {
    overview: overviewModule(env), users: usersModule(env), sessions: sessionsModule(env), exams: examsModule(env),
    infra: infraModule(env), content: contentModule(env), settings: settingsModule(env),
  };

  function renderNav() {
    clear(nav).append(h('div', { class: 'adm-nav-title' }, t('adm.title')), ...MODULES.map((m) => h('a', { class: 'adm-nav-item', href: `#/admin/${m}`, 'aria-current': m === current ? 'page' : null }, icon(ICON[m]), h('span', {}, t(`adm.mod.${m}`)))));
  }

  async function load() {
    const my = ++seq;
    const mod = modules[current];
    try {
      const data = await mod.load();
      if (my !== seq) return;                       // the user moved to another module meanwhile
      clear(content);
      mod.render(data, content);
    } catch (e) { if (my === seq) clear(content).append(errorBox(e, load)); }
  }

  return {
    el: root,
    mount() {
      current = moduleFromHash();
      renderNav();
      clear(content).append(h('p', { class: 'muted pad' }, t('common.loading')));
      load();
      timer = setInterval(() => { if (!document.querySelector('dialog[open]') && !document.querySelector('.rowmenu[open]') && !document.activeElement.matches('input, select, textarea')) load(); }, 20000);
    },
    unmount() { clearInterval(timer); seq++; },
    onStore() {},
  };
}
