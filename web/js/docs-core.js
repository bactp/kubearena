// Documentation reader: the logic that needs no DOM (URL mapping, search ranking, navigation helpers).
// Kept free of `?.` / `??` so the Node tests run on old Node (web/tests/docs.test.js).

export const MIRROR = '/docs-mirror';
export const ORIGIN = 'https://kubernetes.io';
export const HOME = '/docs/home/';

const KNOWN_HOSTS = /^https?:\/\/(?:www\.)?(?:v1-\d+\.docs\.)?kubernetes\.io(?=[/?#]|$)/i;
const ALLOWED = ['/docs/', '/releases/'];

/**
 * Anything a link, a lesson or a stored deep link may contain -> the page path inside the mirror, with its fragment:
 * "https://kubernetes.io/docs/tasks/x#step" -> "/docs/tasks/x/#step". Pages outside the documentation fall back to the home page.
 */
export function toMirrorPath(u) {
  let s = String(u === undefined || u === null ? '' : u).trim();
  if (!s) return HOME;
  s = s.replace(KNOWN_HOSTS, '');
  if (/^[a-z][a-z0-9+.-]*:/i.test(s) || s.indexOf('//') === 0) return HOME;
  const hi = s.indexOf('#');
  let frag = hi >= 0 ? s.slice(hi) : '';
  if (frag === '#') frag = '';
  if (hi >= 0) s = s.slice(0, hi);
  let query = '';
  const qi = s.indexOf('?');
  if (qi >= 0) { query = s.slice(qi); s = s.slice(0, qi); }
  if (s.indexOf(MIRROR + '/') === 0) s = s.slice(MIRROR.length);
  if (s.charAt(0) !== '/') s = '/' + s;
  s = s.replace(/\/{2,}/g, '/').replace(/\/index\.html$/, '/');
  if (s === '/' || s === '/docs' || s === '/docs/') return HOME + frag;
  if (s === '/not-in-mirror.html') return s + query + frag;
  if (!ALLOWED.some((p) => s.indexOf(p) === 0) || /\/\.\.(\/|$)/.test(s)) return HOME;
  if (!/\.[a-z0-9]+$/i.test(s) && s.charAt(s.length - 1) !== '/') s += '/';
  return s + frag;
}

export const mirrorUrl = (path) => MIRROR + toMirrorPath(path);
export const externalUrl = (path) => ORIGIN + toMirrorPath(path);
export const docsHref = (u) => `#/docs?u=${encodeURIComponent(u === undefined || u === null || u === '' ? HOME : u)}`;
export const pageOf = (path) => String(path).split('#')[0];

/** Heading text -> the id the build gives it (same rule as scripts/build_docs_mirror.py: letters and digits, runs of the rest -> "-"). */
export function anchorOf(text) {
  let out = '', dash = false;
  for (const ch of String(text)) {
    if (/[\p{L}\p{N}]/u.test(ch)) { if (dash && out) out += '-'; dash = false; out += ch.toLowerCase(); } else dash = true;
  }
  return out;
}

// ---- search ----------------------------------------------------------------------------------------------------------
export function tokenize(q) {
  return String(q === undefined || q === null ? '' : q).toLowerCase().split(/\s+/).filter(Boolean).slice(0, 8);
}

/** search-index.json -> entries with lower-case fields ready for ranking. */
export function prepareIndex(raw) {
  const docs = raw && Array.isArray(raw.docs) ? raw.docs : [];
  return docs.map((d) => ({
    p: d.p, t: d.t || '', s: d.s || '', h: d.h || [], x: d.x || '', k: d.k || '',
    lt: String(d.t || '').toLowerCase(), ls: String(d.s || '').toLowerCase(), lx: String(d.x || '').toLowerCase(),
    lk: String(d.k || '').toLowerCase(), lh: (d.h || []).map((h) => String(h).toLowerCase()), lp: String(d.p || '').toLowerCase(),
  }));
}

function wordStart(hay, tok) {
  let i = hay.indexOf(tok);
  while (i >= 0) { if (i === 0 || /[^a-z0-9]/.test(hay.charAt(i - 1))) return true; i = hay.indexOf(tok, i + 1); }
  return false;
}

function scoreDoc(d, toks, phrase) {
  let score = 0, inTitle = false, headingIdx = -1, headingScore = 0;
  for (const tok of toks) {
    let t = 0;
    if (d.lt === tok) t = 120;
    else if (d.lt.indexOf(tok) === 0) t = 80;
    else if (d.lt.indexOf(tok) > 0) t = wordStart(d.lt, tok) ? 60 : 40;
    if (t) inTitle = true;
    let hb = 0, hi = -1;
    for (let i = 0; i < d.lh.length; i++) {
      if (d.lh[i].indexOf(tok) < 0) continue;
      const v = wordStart(d.lh[i], tok) ? 25 : 15;
      if (v > hb) { hb = v; hi = i; }
    }
    if (hb > headingScore) { headingScore = hb; headingIdx = hi; }
    let best = Math.max(t, hb);
    if (d.lk.indexOf(tok) >= 0) best = Math.max(best, 12);
    if (d.lp.indexOf(tok) >= 0) best = Math.max(best, 8);
    if (d.ls.indexOf(tok) >= 0) best = Math.max(best, 6);
    if (d.lx.indexOf(tok) >= 0) best = Math.max(best, 4);
    if (!best) return null;                     // every word must match somewhere
    score += best;
  }
  if (toks.length > 1) {
    if (d.lt.indexOf(phrase) >= 0) score += 60;
    else if (d.lh.some((h) => h.indexOf(phrase) >= 0)) score += 30;
    else if (d.lx.indexOf(phrase) >= 0) score += 10;
  }
  if (d.lp.indexOf('/reference/glossary/') >= 0) score = Math.round(score * 0.75);   // a definition ranks below the page that explains the thing
  return { score, hit: inTitle ? 'title' : (headingIdx >= 0 ? 'heading' : 'text'), heading: headingIdx >= 0 ? d.h[headingIdx] : null };
}

/** Rank pages for a query: title matches first, then headings, then the rest of the text. All words must match. */
export function searchDocs(index, query, limit) {
  const toks = tokenize(query);
  if (!toks.length) return [];
  const phrase = toks.join(' ');
  const out = [];
  for (const d of index) {
    const r = scoreDoc(d, toks, phrase);
    if (r) out.push({ doc: d, score: r.score, hit: r.hit, heading: r.heading });
  }
  out.sort((a, b) => b.score - a.score || a.doc.t.length - b.doc.t.length || (a.doc.p < b.doc.p ? -1 : 1));
  return out.slice(0, limit || 30);
}

/** Where a result opens: the page, or the heading that matched. */
export function resultPath(r) {
  if (r.hit === 'heading' && r.heading && r.doc.p.indexOf('#') < 0) return r.doc.p + '#' + anchorOf(r.heading);
  return r.doc.p;
}

/** A short piece of text around the first match, as [{ text, mark }] segments. */
export function snippet(doc, query, width) {
  const toks = tokenize(query);
  const src = doc.x || '';
  if (!src) return [];
  const low = src.toLowerCase();
  let at = -1;
  for (const tok of toks) { const i = low.indexOf(tok); if (i >= 0 && (at < 0 || i < at)) at = i; }
  const w = width || 140;
  const start = Math.max(0, (at < 0 ? 0 : at) - Math.floor(w / 3));
  const text = (start > 0 ? '…' : '') + src.slice(start, start + w) + (start + w < src.length ? '…' : '');
  const lowText = text.toLowerCase();
  const marks = [];
  for (const tok of toks) { let i = lowText.indexOf(tok); while (i >= 0) { marks.push([i, i + tok.length]); i = lowText.indexOf(tok, i + tok.length); } }
  marks.sort((a, b) => a[0] - b[0]);
  const segs = []; let pos = 0;
  for (const m of marks) {
    if (m[0] < pos) continue;
    if (m[0] > pos) segs.push({ text: text.slice(pos, m[0]), mark: false });
    segs.push({ text: text.slice(m[0], m[1]), mark: true });
    pos = m[1];
  }
  if (pos < text.length) segs.push({ text: text.slice(pos), mark: false });
  return segs;
}

// ---- navigation tree -------------------------------------------------------------------------------------------------
/** The chain of nodes from the top level down to the one showing `path` ([] when it is not in the tree). */
export function ancestorsOf(nav, path) {
  const want = toMirrorPath(path), page = pageOf(want);
  let found = null, pageHit = null;
  (function walk(nodes, trail) {
    for (const n of nodes || []) {
      if (found) return;
      const here = trail.concat([n]);
      if (n.p === want) { found = here; return; }
      if (!pageHit && pageOf(n.p) === page && n.p.indexOf('#') < 0) pageHit = here;
      if (n.c) walk(n.c, here);
    }
  })(nav || [], []);
  return found || pageHit || [];
}

/** Titles from the top down, used for the breadcrumb line above the page. */
export const trailTitles = (nav, path) => ancestorsOf(nav, path).map((n) => n.t);

// ---- messages from the page inside the iframe -----------------------------------------------------------------------
/** Only trust what the mirror page itself sends: a known type and plain string fields. */
export function parseFrameMessage(data) {
  if (!data || typeof data !== 'object' || typeof data.type !== 'string') return null;
  if (data.type === 'ka-docs-page') return { type: 'page', path: toMirrorPath(String(data.path || '') + String(data.hash || '')), title: String(data.title || '') };
  if (data.type === 'ka-docs-nav') return { type: 'nav', path: toMirrorPath(String(data.path || '') + String(data.hash || '')) };
  if (data.type === 'ka-docs-scroll') return { type: 'scroll', y: Math.max(0, Number(data.y) || 0) };
  if (data.type === 'ka-docs-key' && data.key === 'search') return { type: 'search' };
  return null;
}
