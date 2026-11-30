// Learning: tracks for beginners and for the CKAD / CKA exams, and the same lessons by topic (modelled on
// kubernetes.io/docs/tasks). Each lesson has key ideas, free exercises for the Playground and graded practice tasks.
import { h, clear, icon, btn, toast } from '../dom.js';
import { hashParams } from '../router.js';
import { friendlyError } from '../state.js';
import { badge, statusBadge, difficulty, markdownBlock, errorBox } from './components.js';
import { docsHref } from './docs.js';
import { t, getLang } from '../i18n.js';
import { groupCard } from '../groups.js';

export function lessonState(l) {
  if (l.done) return 'done';
  return l.practice_done > 0 ? 'partial' : 'none';
}

export function createLearningView(ctx) {
  const { api } = ctx;
  const nav = h('nav', { class: 'learn-nav', 'aria-label': t('learn.title') });
  const body = h('article', { class: 'learn-body', tabindex: '-1' });
  const root = h('div', { class: 'learn' }, nav, body);
  let overview = null, current = null, trackId = null, mode = 'tracks', myGroups = [], myGroupExams = [];

  const lessons = () => (overview ? overview.sections.flatMap((s) => s.lessons.map((l) => ({ ...l, section: s }))) : []);
  const track = () => (overview && overview.tracks.find((x) => x.id === trackId)) || null;
  const trackLessons = (tr) => tr.stages.flatMap((s) => s.lessons);
  const setHash = (lesson) => history.replaceState(null, '', `#/learning?${new URLSearchParams({ ...(trackId ? { track: trackId } : {}), ...(lesson ? { lesson } : {}) })}`);

  async function load() {
    try { overview = await api.learning(getLang()); } catch (e) { clear(nav).append(errorBox(e, load)); return; }
    [myGroups, myGroupExams] = await Promise.all([api.myClasses().catch(() => []), api.myClassExams().catch(() => [])]);
    const p = hashParams();
    trackId = p.get('track') || trackId;
    if (trackId && !track()) trackId = null;
    const want = p.get('lesson');
    if (want) openLesson(want); else { renderNav(); renderHome(); }
  }

  // ---- left navigation ----
  function lessonLink(l, i) {
    return h('li', {}, h('a', { href: `#/learning?lesson=${encodeURIComponent(l.id)}`, class: `lesson-link ${lessonState(l)}`, 'aria-current': l.id === current ? 'page' : null,
      onclick: (e) => { e.preventDefault(); openLesson(l.id); } }, h('span', { class: `ls-dot ${lessonState(l)}`, 'aria-hidden': 'true' }),
      h('span', {}, i ? `${i}. ${l.title}` : l.title), h('span', { class: 'muted small-text' }, l.practice_total ? `${l.practice_done}/${l.practice_total}` : '')));
  }
  function renderNav() {
    clear(nav);
    const tr = mode === 'tracks' ? track() : null;
    const all = tr ? trackLessons(tr) : lessons();
    const done = all.filter((l) => l.done).length;
    const pct = all.length ? Math.round((done / all.length) * 100) : 0;
    nav.append(h('div', { class: 'learn-head' }, h('h2', {}, t('learn.title')),
      h('div', { class: 'seg', role: 'tablist' }, ['tracks', 'topics'].map((m) => h('button', { type: 'button', role: 'tab', 'aria-selected': String(mode === m),
        onclick: () => { mode = m; renderNav(); } }, t(`learn.mode.${m}`)))),
      tr ? h('div', { class: 'learn-trackname' }, h('strong', {}, tr.title), h('a', { href: '#/learning', onclick: (e) => { e.preventDefault(); trackId = null; current = null; setHash(null); renderNav(); renderHome(); } }, t('learn.allTracks'))) : null,
      h('div', { class: 'meter', role: 'progressbar', 'aria-valuemin': '0', 'aria-valuemax': String(all.length), 'aria-valuenow': String(done), 'aria-label': t('learn.completed') }, h('span', { style: `width:${pct}%` })),
      h('div', { class: 'muted small-text' }, t('learn.progress', { a: done, b: all.length }))));
    if (mode === 'tracks') {
      if (!tr) { nav.append(h('p', { class: 'muted small-text pad' }, t('learn.pickTrack'))); return; }
      let n = 0;
      for (const st of tr.stages) {
        const sdone = st.lessons.filter((l) => l.done).length;
        nav.append(h('details', { class: 'learn-sec', open: st.lessons.some((l) => l.id === current) || sdone < st.lessons.length || null },
          h('summary', {}, h('span', {}, st.title), h('span', { class: 'muted small-text' }, `${sdone}/${st.lessons.length}`)),
          h('ul', {}, st.lessons.map((l) => lessonLink(l, ++n)))));
      }
      return;
    }
    for (const s of overview.sections) {
      const sdone = s.lessons.filter((l) => l.done).length;
      nav.append(h('details', { class: 'learn-sec', open: s.lessons.some((l) => l.id === current) || null },
        h('summary', {}, h('span', {}, s.title), h('span', { class: 'muted small-text' }, `${sdone}/${s.lessons.length}`)),
        h('ul', {}, s.lessons.map((l) => lessonLink(l)))));
    }
  }

  // ---- landing page: choose a track ----
  function renderHome() {
    current = null;
    const cards = overview.tracks.map((tr) => {
      const pct = tr.lessons_total ? Math.round((tr.lessons_done / tr.lessons_total) * 100) : 0;
      const nxt = tr.next ? lessons().find((l) => l.id === tr.next) : null;
      return h('div', { class: `trackcard ${tr.level}` }, h('div', { class: 'row wrap' }, badge(t(`learn.level.${tr.level}`), tr.level === 'beginner' ? 'st-solved' : 'tag'),
        h('span', { class: 'muted small-text' }, t('learn.hours', { n: Math.max(1, Math.round(tr.minutes / 60)) }))),
        h('h3', {}, tr.title), h('p', { class: 'muted' }, tr.summary),
        h('div', { class: 'meter', role: 'progressbar', 'aria-valuenow': String(tr.lessons_done), 'aria-valuemax': String(tr.lessons_total), 'aria-label': t('learn.completed') }, h('span', { style: `width:${pct}%` })),
        h('div', { class: 'muted small-text' }, t('learn.progress', { a: tr.lessons_done, b: tr.lessons_total })),
        nxt ? btn(tr.lessons_done ? t('learn.continue', { title: nxt.title }) : t(tr.level === 'beginner' ? 'learn.begin' : 'learn.start'), { iconName: 'play', cls: tr.level === 'beginner' ? 'primary' : '',
          onclick: () => { trackId = tr.id; mode = 'tracks'; openLesson(nxt.id); } }) : h('span', { class: 'muted' }, t('learn.trackDone')),
        h('a', { class: 'small-text', href: '#/learning', onclick: (e) => { e.preventDefault(); trackId = tr.id; mode = 'tracks'; setHash(null); renderNav(); } }, t('learn.seeOutline')));
    });
    clear(body).append(groupCard(myGroups, myGroupExams) || '', h('h1', {}, t('learn.home.title')), h('p', { class: 'lead' }, t('learn.home.lead')), h('div', { class: 'trackcards' }, cards),
      h('p', { class: 'muted' }, t('learn.home.exam')), h('a', { class: 'btn', href: '#/exam' }, icon('clock'), t('nav.exam')));
  }

  // ---- a lesson ----
  async function openLesson(id) {
    current = id;
    if (trackId && track() && !trackLessons(track()).some((l) => l.id === id)) trackId = null;   // a lesson outside the chosen track
    setHash(id); renderNav();
    clear(body).append(h('p', { class: 'muted pad' }, t('common.loading')));
    let d;
    try { d = await api.lesson(id, getLang()); } catch (e) { clear(body).append(errorBox(e, () => openLesson(id))); return; }
    if (current !== id) return;
    const tr = track();
    const seq = tr ? trackLessons(tr) : lessons();
    const i = seq.findIndex((l) => l.id === id);
    const prev = seq[i - 1], next = seq[i + 1];
    const go = (l) => (e) => { e.preventDefault(); openLesson(l.id); };
    const doneBtn = btn(d.completed ? t('learn.unmark') : t('learn.mark'), { iconName: 'check', cls: d.completed ? '' : 'small',
      onclick: async () => { try { await api.lessonDone(id, !d.completed); await refresh(); } catch (e) { toast(friendlyError(e), 'error'); } } });
    clear(body).append(
      h('div', { class: 'muted small-text crumb' }, tr ? `${tr.title} · ` : '', d.section.title, d.level === 'beginner' ? ' · ' : '', d.level === 'beginner' ? t('learn.level.beginner') : '', d.minutes ? ` · ${t('exam.minutes', { n: d.minutes })}` : ''),
      h('h1', {}, d.title), d.summary ? h('p', { class: 'lead' }, d.summary) : '',
      h('section', { class: 'learn-docs' }, h('h3', {}, icon('book'), t('learn.docs')),
        h('ul', { class: 'plain' }, d.docs.map((doc) => h('li', {}, h('a', { href: docsHref(doc.url) }, doc.title))))),
      h('section', { class: 'learn-theory' }, h('h3', {}, icon('layers'), t('learn.ideas')), markdownBlock(d.theory_md)),
      d.exercises && d.exercises.length ? h('section', { class: 'learn-exercises' }, h('h3', {}, icon('terminal'), t('learn.exercises')), h('p', { class: 'muted small-text' }, t('learn.exercises.note')),
        h('ol', {}, d.exercises.map((x) => h('li', {}, markdownBlock(x, 'md inline')))), h('a', { class: 'btn small', href: '#/playground' }, icon('play'), t('learn.openPlayground'))) : '',
      d.practice.length ? h('section', { class: 'learn-practice' }, h('h3', {}, icon('play'), t('learn.practice')), h('p', { class: 'muted small-text' }, t('learn.practice.note')),
        h('div', { class: 'practice-cards' }, d.practice.map((sc) => h('div', { class: 'pcard' }, h('div', { class: 'pcard-title' }, sc.title),
          h('div', { class: 'row wrap' }, difficulty(sc.difficulty), statusBadge(sc.status), !sc.available ? badge(t('learn.unavailable'), 'tag') : null),
          h('a', { class: `btn small ${sc.status === 'solved' ? '' : 'primary'}`, href: `#/practice?task=${encodeURIComponent(sc.id)}`, 'aria-disabled': sc.available ? null : 'true' }, icon('play'),
            sc.status === 'solved' ? t('learn.again') : t('learn.practise')))))) : '',
      h('div', { class: 'row' }, doneBtn),
      h('div', { class: 'learn-pager' }, prev ? h('a', { class: 'btn small', href: `#/learning?lesson=${prev.id}`, onclick: go(prev) }, '← ', prev.title) : h('span'),
        next ? h('a', { class: 'btn small primary', href: `#/learning?lesson=${next.id}`, onclick: go(next) }, next.title, ' →') : h('span')));
    body.scrollTop = 0;
    body.focus({ preventScroll: true });
  }
  async function refresh() {
    try { overview = await api.learning(getLang()); } catch { /* keep the old numbers */ }
    if (current) openLesson(current); else { renderNav(); renderHome(); }
  }

  return {
    el: root,
    mount() { overview = null; load(); },   // reload so practice results show up
    onStore() {},
  };
}
