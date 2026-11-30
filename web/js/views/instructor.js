// Instructor Studio: classes, students, assistance, class exams, export. Sections 4 of
// progress_tracking/platform-roles-and-admin-proposal.md. Sub-routes: #/instructor, #/instructor/activity,
// #/instructor/class/<id>[/students|exams|members|settings], .../student/<name>, .../exam/<xid>[/<attempt>].
import { h, clear } from '../dom.js';
import { t } from '../i18n.js';
import { hashPath } from '../router.js';
import { badge, errorBox } from './components.js';
import { parseRoute, classHref, classFlags, statusView, CLASS_TABS } from './instructor/helpers.js';
import { renderClasses, renderMembers, renderSettings, renderActivity } from './instructor/classes.js';
import { renderStudents, renderStudent } from './instructor/students.js';
import { renderExams, renderAttempts, renderReport } from './instructor/exams.js';
import { copyText } from './instructor/ui.js';

export function createInstructorView(ctx) {
  const { api, config } = ctx;
  const isAdmin = !!(ctx.roles && ctx.roles.has('admin'));
  const root = h('div', { class: 'page inst' });
  const statusEl = h('span', { class: 'inst-status', role: 'status' });
  const body = h('div', { class: 'inst-body' });
  let stop = null, gen = 0, statusTimer = null;

  async function loadStatus() {
    try {
      const v = statusView(await api.instStatus());
      clear(statusEl);
      if (!v) return;
      statusEl.className = `inst-status ${v.tone}`;
      statusEl.append(h('span', { class: 'dot', 'aria-hidden': 'true' }), t(v.key), v.extraKey ? h('span', { class: 'muted' }, ` · ${t(v.extraKey, v.vars)}`) : null);
    } catch (e) { clear(statusEl); }
  }

  function topTabs(active) {
    return h('div', { class: 'tabs inst-tabs', role: 'tablist' }, [['classes', '#/instructor'], ['activity', '#/instructor/activity']].map(([k, href]) =>
      h('a', { class: 'tab-btn', role: 'tab', href, 'aria-selected': String(k === active) }, t(`inst.tab.${k}`))));
  }

  async function route() {
    const my = ++gen;
    if (stop) { stop(); stop = null; }
    const r = parseRoute(hashPath());
    clear(body);
    if (r.view === 'classes' || r.view === 'activity') {
      const box = h('div', {});
      body.append(topTabs(r.view === 'classes' ? 'classes' : 'activity'), box);
      if (r.view === 'classes') await renderClasses(box, { api, isAdmin }); else await renderActivity(box, { api });
      return;
    }
    // everything else lives inside one class
    body.append(h('p', { class: 'muted pad' }, t('common.loading')));
    let cls;
    try { cls = await api.instClass(r.id); } catch (e) { if (my === gen) clear(body).append(errorBox(e, route), h('a', { class: 'btn', href: '#/instructor' }, t('inst.back'))); return; }
    if (my !== gen) return;
    const env = { api, cls, config, isAdmin, reload: route };
    clear(body);
    const head = h('div', { class: 'inst-classhead' }, h('div', { class: 'row inst-crumbs' }, h('a', { href: '#/instructor' }, `← ${t('inst.back')}`)),
      h('div', { class: 'row wrap' }, h('h2', {}, cls.name), classFlags(cls).map((f) => badge(t(`inst.class.${f}`), f === 'archived' ? 'tag' : 'st-attempted')),
        h('span', { class: 'muted small-text' }, `${t('inst.col.code')}: `), h('code', { class: 'inst-code', title: t('inst.se.copy'), onclick: () => copyText(cls.code) }, cls.code),
        h('span', { class: 'muted small-text' }, `${t('inst.col.members')}: ${cls.members}`), cls.owner && isAdmin ? h('span', { class: 'muted small-text' }, `${t('inst.col.owner')}: ${cls.owner}`) : null));
    const box = h('div', { class: 'inst-tabbody' });
    if (r.view === 'class') {
      body.append(head, h('div', { class: 'tabs inst-tabs', role: 'tablist' }, CLASS_TABS.map((k) => h('a', { class: 'tab-btn', role: 'tab', href: classHref(cls.id, k), 'aria-selected': String(k === r.tab) }, t(`inst.tab.${k}`)))), box);
      if (r.tab === 'students') await renderStudents(box, env);
      else if (r.tab === 'exams') await renderExams(box, env);
      else if (r.tab === 'members') await renderMembers(box, env);
      else renderSettings(box, env);
    } else {
      body.append(head, box);
      if (r.view === 'student') stop = renderStudent(box, env, r.name);
      else if (r.view === 'attempts') await renderAttempts(box, env, r.xid);
      else await renderReport(box, env, r.xid, r.eid);
    }
  }

  root.append(h('div', { class: 'row inst-head' }, h('h2', {}, t('nav.instructor')), h('div', { class: 'spacer' }), statusEl), body);
  return {
    el: root,
    mount() { loadStatus(); statusTimer = setInterval(loadStatus, 60000); route(); },
    unmount() { gen++; if (stop) { stop(); stop = null; } clearInterval(statusTimer); },
    onStore() {},
  };
}
