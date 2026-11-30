// Pure helpers of the Instructor Studio (unit-tested in web/tests/instructor.test.js).

const TABS = ['students', 'exams', 'members', 'settings'];
export const CLASS_TABS = TABS;

/** "#/instructor/class/3/exam/7/e_ab12" (as path segments) -> what to show. Anything unknown falls back to the class list. */
export function parseRoute(parts) {
  const p = Array.isArray(parts) ? parts.slice() : [];
  if (p[0] === 'instructor') p.shift();
  if (p[0] === 'activity') return { view: 'activity' };
  if (p[0] !== 'class' || !/^\d+$/.test(p[1] || '')) return { view: 'classes' };
  const id = Number(p[1]);
  const rest = p.slice(2).map((x) => { try { return decodeURIComponent(x); } catch (e) { return x; } });
  if (rest[0] === 'student' && rest[1]) return { view: 'student', id, name: rest[1] };
  if (rest[0] === 'exam' && /^\d+$/.test(rest[1] || '')) {
    return rest[2] ? { view: 'report', id, xid: Number(rest[1]), eid: rest[2] } : { view: 'attempts', id, xid: Number(rest[1]) };
  }
  return { view: 'class', id, tab: TABS.indexOf(rest[0]) >= 0 ? rest[0] : 'students' };
}

export const classHref = (id, tab) => `#/instructor/class/${id}${tab ? `/${tab}` : ''}`;
export const studentHref = (id, name) => `#/instructor/class/${id}/student/${encodeURIComponent(name)}`;
export const examHref = (id, xid, eid) => `#/instructor/class/${id}/exam/${xid}${eid ? `/${encodeURIComponent(eid)}` : ''}`;

const pad = (n) => String(n).padStart(2, '0');

/** ISO timestamp (UTC) -> value of an <input type="datetime-local"> in the browser's time zone. */
export function toLocalInput(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  if (isNaN(d.getTime())) return '';
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

/** Value of a datetime-local input (local time) -> ISO UTC string for the API; '' when empty or invalid. */
export function fromLocalInput(v) {
  if (!v) return '';
  const d = new Date(v);
  return isNaN(d.getTime()) ? '' : d.toISOString().replace(/\.\d{3}Z$/, 'Z');
}

/** A window that is usable as a default for a new assignment: starts at `now`, closes after `days`. */
export function defaultWindow(now = new Date(), days = 7) {
  const a = new Date(now.getTime()); a.setSeconds(0, 0);
  const b = new Date(a.getTime() + days * 86400000);
  return { opens: toLocalInput(a.toISOString()), closes: toLocalInput(b.toISOString()) };
}

/** Why a window cannot be saved (an i18n key), or null. Mirrors the server rules for a fast answer in the form. */
export function windowProblem(opensIso, closesIso, now = Date.now()) {
  if (!opensIso || !closesIso) return 'inst.ex.err.required';
  if (Date.parse(closesIso) <= Date.parse(opensIso)) return 'inst.ex.err.order';
  if (Date.parse(closesIso) <= now) return 'inst.ex.err.past';
  return null;
}

export const pctText = (n) => (n == null ? '–' : `${Math.round(n)} %`);

export function filterRows(rows, q) {
  const s = String(q || '').trim().toLowerCase();
  return s ? rows.filter((r) => r.username.toLowerCase().indexOf(s) >= 0) : rows;
}

/** A class can take part in new work (members, exams) only while it is not archived. */
export const isOpenClass = (c) => !!c && !c.archived;

/** Short label of a class state for the list. */
export function classFlags(c) {
  const out = [];
  if (c.archived) out.push('archived');
  else if (c.ended) out.push('ended');
  return out;
}

/** Label for the lab status badge: tone and the text parts (i18n keys and values). */
export function statusView(s) {
  if (!s) return null;
  if (!s.healthy) return { tone: 'bad', key: 'inst.status.down' };
  if (s.unlimited) return { tone: 'ok', key: 'inst.status.ok', extraKey: 'inst.status.unlimited' };
  return { tone: s.free_slots > 0 ? 'ok' : 'warn', key: 'inst.status.ok', extraKey: 'inst.status.slots', vars: { n: s.free_slots, m: s.max_sessions } };
}
