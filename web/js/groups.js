// Groups of the signed-in member: the one-line summary for the account menu and the card of the Learning home.
import { h, btn, icon } from './dom.js';
import { badge } from './views/components.js';
import { t } from './i18n.js';

const day = (iso) => (iso ? new Date(iso).toLocaleDateString() : '');
const stamp = (iso) => (iso ? new Date(iso).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' }) : '');

/** "Group: lab-a · Mentor: alice" for every group, joined with " | ". */
export function groupSummary(classes) {
  return (classes || []).map((c) => (c.owner ? t('grp.menu', { name: c.name, mentor: c.owner }) : t('grp.menuNoMentor', { name: c.name }))).join(' | ');
}

/** Card for the Learning home: each group with its mentor and end date, and the exams assigned to it. */
export function groupCard(classes, exams) {
  if (!classes || !classes.length) return null;
  const rows = classes.map((c) => h('div', { class: 'grp-row' }, h('strong', {}, c.name), ' ', c.owner ? h('span', { class: 'muted' }, t('grp.mentor', { name: c.owner })) : null,
    c.ends_at ? badge(t('grp.until', { d: day(c.ends_at) }), c.ended ? 'st-attempted' : 'tag') : null));
  const mine = (exams || []).filter((x) => x.status !== 'closed');
  const list = mine.length ? h('ul', { class: 'plain grp-exams' }, mine.map((x) => h('li', {}, h('strong', {}, x.title), ' ', h('span', { class: 'muted small-text' }, t('grp.window', { a: stamp(x.opens_at), b: stamp(x.closes_at) }))))) : h('p', { class: 'muted small-text' }, t('grp.noExams'));
  return h('section', { class: 'card grp-card' }, h('h3', {}, icon('layers'), t('grp.title')), ...rows, h('h4', {}, t('grp.exams')), list,
    h('a', { class: 'btn small', href: '#/exam' }, icon('clock'), t('grp.open')));
}
