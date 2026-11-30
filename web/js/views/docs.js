// Kubernetes documentation reader. The pages come from the offline mirror the platform serves at /docs-mirror
// (scripts/build_docs_mirror.py): navigation tree and search on the left, the page in a sandboxed same-origin iframe on
// the right. The Mock Exam uses the same component (createDocsView(ctx) -> { el, mount }); the exam clusters have no internet.
// Without the mirror only a notice for the administrator and plain kubernetes.io links are shown, never an embedded site.
import { h, clear, icon } from '../dom.js';
import { t } from '../i18n.js';
import { hashParams } from '../router.js';
import {
  MIRROR, HOME, toMirrorPath, mirrorUrl, externalUrl, docsHref, pageOf, prepareIndex, searchDocs, resultPath, snippet,
  ancestorsOf, parseFrameMessage,
} from '../docs-core.js';

export { docsHref };
/** Kept for callers of the old embedded-site view: the live kubernetes.io address of a documentation path. */
export const docsUrl = (u) => externalUrl(u);

const QUICK = [['docs.q.concepts', '/docs/concepts/'], ['docs.q.tasks', '/docs/tasks/'], ['docs.q.tutorials', '/docs/tutorials/'],
  ['docs.q.reference', '/docs/reference/'], ['docs.q.cheatsheet', '/docs/reference/kubectl/quick-reference/']];
const isTypingTarget = (el) => !!el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.tagName === 'SELECT' || el.isContentEditable);
const plainClick = (e) => e.button === 0 && !e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey;
const onDocsRoute = () => /^#\/docs(\?|$|\/)/.test(globalThis.location ? globalThis.location.hash : '');

export function createDocsView() {
  const S = { status: 'init', info: null, nav: null, index: null, indexP: null, path: HOME, y: 0, sel: -1, results: [], query: '', cur: null };

  // A page change makes a new iframe instead of changing `src`: navigating an iframe adds browser history entries, which would
  // make the back button undo frame navigations the reader does not know about.
  const makeFrame = () => {
    const f = h('iframe', { class: 'docs-frame', title: t('docs.title'), referrerpolicy: 'no-referrer',
      sandbox: 'allow-scripts allow-downloads allow-popups allow-popups-to-escape-sandbox', allow: 'clipboard-write' });
    f.addEventListener('load', () => tell({ type: 'ka-theme', theme: themeName() }, f));
    return f;
  };
  let frame = makeFrame();
  const input = h('input', { class: 'dr-input', type: 'search', placeholder: t('docs.search'), 'aria-label': t('docs.search'), autocomplete: 'off',
    spellcheck: 'false', 'aria-controls': 'dr-results', 'aria-autocomplete': 'list' });
  const resultsEl = h('ul', { class: 'dr-results', id: 'dr-results', role: 'listbox', 'aria-label': t('docs.search.results'), hidden: true });
  const treeEl = h('nav', { class: 'dr-tree', 'aria-label': t('docs.nav') });
  const hint = h('div', { class: 'dr-hint muted small-text' }, t('docs.search.hint'));
  const side = h('div', { class: 'dr-side' }, h('div', { class: 'dr-searchbox' }, input), hint, resultsEl, treeEl);
  const crumb = h('span', { class: 'dr-crumb muted small-text' });
  const menuBtn = h('button', { class: 'btn small dr-menu', type: 'button', 'aria-expanded': 'false', onclick: () => toggleSide() }, icon('layers'), t('docs.nav.toggle'));
  const openLink = h('a', { class: 'btn small', target: '_blank', rel: 'noopener' }, icon('external'), t('docs.open'));
  const bar = h('div', { class: 'dr-bar' }, menuBtn, crumb, h('div', { class: 'spacer' }), openLink);
  const note = h('div', { class: 'docs-note muted small-text' });
  const main = h('div', { class: 'dr-main' }, bar, frame, note);
  const grid = h('div', { class: 'dr' }, side, main);
  const root = h('div', { class: 'docs-view docs-reader' }, h('div', { class: 'muted pad' }, t('docs.loading')));

  // ---- the mirror: is it installed, and the files it brings ----
  async function getJson(url) {
    const r = await fetch(url, { cache: 'no-cache', credentials: 'same-origin' });
    if (!r.ok) throw new Error(String(r.status));
    return r.json();
  }
  async function ensure() {
    if (S.status === 'ready' || S.status === 'missing') return S.status;
    try { S.info = await getJson(`${MIRROR}/build-info.json`); S.status = 'ready'; } catch (e) { S.status = 'missing'; }
    return S.status;
  }
  const loadNav = () => (S.nav ? Promise.resolve(S.nav) : getJson(`${MIRROR}/nav.json`).then((n) => { S.nav = n; return n; }).catch(() => { S.nav = []; return S.nav; }));
  function loadIndex() {
    if (!S.indexP) S.indexP = getJson(`${MIRROR}/search-index.json`).then((j) => { S.index = prepareIndex(j); return S.index; }).catch(() => { S.index = []; return S.index; });
    return S.indexP;
  }

  // ---- navigation tree ----
  function nodeLi(n) {
    const kids = n.c && n.c.length;
    const a = h('a', { class: 'dr-link', href: docsHref(n.p), onclick: (e) => { if (plainClick(e)) { e.preventDefault(); go(n.p, { push: true }); closeSide(); } } }, n.t);
    const tw = kids
      ? h('button', { class: 'dr-tw', type: 'button', 'aria-expanded': 'false', 'aria-label': n.t, onclick: () => setOpen(li, !li._open) }, '▸')
      : h('span', { class: 'dr-tw dr-tw-empty', 'aria-hidden': 'true' });
    const li = h('li', {}, h('div', { class: 'dr-row' }, tw, a));
    li._node = n; li._open = false; li._a = a; li._tw = tw; li._ul = null;
    return li;
  }
  function setOpen(li, on) {
    if (!li._tw || !li._node.c) return;
    if (on && !li._ul) { li._ul = h('ul', {}, li._node.c.map(nodeLi)); li.append(li._ul); }
    li._open = on;
    if (li._ul) li._ul.hidden = !on;
    li._tw.setAttribute('aria-expanded', String(on));
    li._tw.textContent = on ? '▾' : '▸';
  }
  function renderTree() {
    clear(treeEl);
    treeEl.append(h('ul', { class: 'dr-top' }, (S.nav || []).map(nodeLi)));
  }
  function revealCurrent() {
    if (!S.nav || !S.nav.length || !treeEl.firstChild) return;
    const chain = ancestorsOf(S.nav, S.path);
    if (S.cur) { S.cur.removeAttribute('aria-current'); S.cur = null; }
    let list = treeEl.firstChild;
    chain.forEach((n, i) => {
      const li = Array.prototype.find.call(list.children, (x) => x._node === n);
      if (!li) return;
      if (i < chain.length - 1) { setOpen(li, true); list = li._ul; } else { li._a.setAttribute('aria-current', 'page'); S.cur = li._a; }
    });
    if (S.cur && S.cur.scrollIntoView && treeEl.offsetParent) S.cur.scrollIntoView({ block: 'nearest' });
  }
  function crumbText() {
    if (!S.nav) return '';
    return ancestorsOf(S.nav, S.path).map((n) => n.t).join(' › ');
  }

  // ---- showing a page ----
  function themeName() {
    const attr = document.documentElement.getAttribute('data-theme');
    if (attr === 'dark' || attr === 'light') return attr;
    return globalThis.matchMedia && globalThis.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  function tell(msg, f) { const fr = f || frame; try { if (fr.contentWindow) fr.contentWindow.postMessage(msg, '*'); } catch (e) { /* frame gone */ } }
  function syncUrl(mode) {
    if (!onDocsRoute() || !globalThis.history) return;
    const hash = docsHref(S.path);
    if (globalThis.location.hash !== hash) globalThis.history[mode === 'push' ? 'pushState' : 'replaceState'](null, '', hash);
  }
  function decorate() {
    openLink.href = mirrorUrl(S.path);
    crumb.textContent = crumbText();
    revealCurrent();
  }
  function showFrame(url, sameDocument) {
    if (sameDocument) { frame.setAttribute('src', url); return; }       // only the #fragment changes: the page scrolls
    const nf = makeFrame();
    nf.setAttribute('src', url);
    frame.replaceWith(nf);
    frame = nf;
  }
  /** Open a page. `push` records a history entry (the browser's back button returns to the previous page). */
  function go(u, opts) {
    const o = opts || {};
    const path = toMirrorPath(u);
    const samePage = pageOf(path) === pageOf(S.path) && !!frame.getAttribute('src');
    if (path !== S.path) S.y = 0;
    S.path = path;
    const url = mirrorUrl(path);
    if (frame.getAttribute('src') !== url) showFrame(url, samePage);
    decorate();
    if (o.push) syncUrl('push'); else if (o.replace) syncUrl('replace');
  }

  // ---- search ----
  function clearResults() { S.results = []; S.sel = -1; clear(resultsEl); resultsEl.hidden = true; treeEl.hidden = false; hint.hidden = false; input.removeAttribute('aria-activedescendant'); }
  async function runSearch() {
    const q = input.value;
    S.query = q;
    if (!q.trim()) { clearResults(); return; }
    treeEl.hidden = true; hint.hidden = true; resultsEl.hidden = false;
    if (!S.index) { clear(resultsEl); resultsEl.append(h('li', { class: 'dr-none muted' }, t('docs.loading'))); await loadIndex(); if (input.value !== q) return; }
    S.results = searchDocs(S.index, q, 40);
    S.sel = S.results.length ? 0 : -1;
    clear(resultsEl);
    if (!S.results.length) { resultsEl.append(h('li', { class: 'dr-none muted' }, t('docs.search.none', { q: q.trim() }))); return; }
    S.results.forEach((r, i) => {
      const path = resultPath(r);
      const snip = r.hit === 'text' ? snippet(r.doc, q, 120) : [];
      const a = h('a', { class: 'dr-res-link', href: docsHref(path), tabindex: '-1', onclick: (e) => { if (plainClick(e)) { e.preventDefault(); pick(i); } } },
        h('span', { class: 'dr-res-title' }, r.doc.t, r.hit === 'heading' && r.heading ? h('span', { class: 'dr-res-sub' }, ` › ${r.heading}`) : null),
        h('span', { class: 'dr-res-sec muted' }, r.doc.s),
        snip.length ? h('span', { class: 'dr-res-snip muted' }, snip.map((s) => (s.mark ? h('mark', {}, s.text) : s.text))) : null);
      resultsEl.append(h('li', { id: `dr-res-${i}`, role: 'option', 'aria-selected': String(i === S.sel), class: i === S.sel ? 'sel' : '' }, a));
    });
    input.setAttribute('aria-activedescendant', 'dr-res-0');
  }
  function select(i) {
    if (!S.results.length) return;
    S.sel = (i + S.results.length) % S.results.length;
    Array.prototype.forEach.call(resultsEl.children, (li, k) => { li.classList.toggle('sel', k === S.sel); li.setAttribute('aria-selected', String(k === S.sel)); });
    const li = resultsEl.children[S.sel];
    input.setAttribute('aria-activedescendant', li.id);
    if (li.scrollIntoView) li.scrollIntoView({ block: 'nearest' });
  }
  function pick(i) {
    const r = S.results[i];
    if (!r) return;
    go(resultPath(r), { push: true });
    closeSide();
  }
  let timer = null;
  input.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(runSearch, 60); if (compact()) openSide(); });
  input.addEventListener('focus', () => { loadIndex(); if (compact()) openSide(); });
  input.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); select(S.sel + 1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); select(S.sel - 1); }
    else if (e.key === 'Enter') { if (S.results.length) { e.preventDefault(); pick(S.sel < 0 ? 0 : S.sel); } }
    else if (e.key === 'Escape') { if (input.value) { input.value = ''; clearResults(); } else input.blur(); }
  });
  function focusSearch() { openSide(); input.focus(); input.select(); }

  // ---- narrow layouts: the left column becomes a drawer ----
  const compact = () => grid.classList.contains('compact');
  function openSide() { if (compact()) { grid.classList.add('open'); menuBtn.setAttribute('aria-expanded', 'true'); } }
  function closeSide() { grid.classList.remove('open'); menuBtn.setAttribute('aria-expanded', 'false'); }
  function toggleSide() { if (grid.classList.contains('open')) closeSide(); else openSide(); }
  function watchSize() {
    const apply = () => { const w = root.clientWidth; if (w) grid.classList.toggle('compact', w < 860); if (!compact()) closeSide(); };
    if (typeof ResizeObserver !== 'undefined') new ResizeObserver(apply).observe(root); else apply();
  }

  // ---- what the page in the iframe tells us (same-origin mirror, but sandboxed: it only talks by messages) ----
  globalThis.addEventListener('message', (ev) => {
    if (!frame.contentWindow || ev.source !== frame.contentWindow) return;
    const m = parseFrameMessage(ev.data);
    if (!m) return;
    if (m.type === 'page') {
      tell({ type: 'ka-theme', theme: themeName() });
      const fresh = !!(ev.data && ev.data.fresh);
      if (fresh && m.path !== S.path) { showFrame(mirrorUrl(S.path), false); return; }    // the frame was re-created at an older address
      if (fresh && S.y > 5) tell({ type: 'ka-scroll', y: S.y });
      if (!fresh && m.path !== S.path) { S.path = m.path; decorate(); syncUrl('replace'); }
    } else if (m.type === 'nav') go(m.path, { push: true });
    else if (m.type === 'scroll') S.y = m.y;
    else if (m.type === 'search') focusSearch();
  });
  if (globalThis.matchMedia) {
    const mq = globalThis.matchMedia('(prefers-color-scheme: dark)');
    const fn = () => tell({ type: 'ka-theme', theme: themeName() });
    if (mq.addEventListener) mq.addEventListener('change', fn); else if (mq.addListener) mq.addListener(fn);
  }
  document.addEventListener('keydown', (e) => {
    if (!root.isConnected || !root.offsetParent || S.status !== 'ready') return;
    if ((e.key === '/' && !isTypingTarget(e.target) && !e.ctrlKey && !e.metaKey) || ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k' && root.contains(e.target))) { e.preventDefault(); focusSearch(); }
  });

  // ---- the mirror is not installed ----
  function renderMissing(u) {
    const want = u ? toMirrorPath(u) : null;
    clear(root).append(h('div', { class: 'dr-missing' },
      h('h2', {}, icon('warn'), t('docs.missing.title')),
      h('p', {}, t('docs.missing.body')),
      h('div', { class: 'dr-admin' }, h('strong', {}, t('docs.missing.admin')), h('pre', {}, h('code', {}, 'python scripts/build_docs_mirror.py --fetch')),
        h('p', { class: 'small-text muted' }, t('docs.missing.where'))),
      h('p', {}, t('docs.missing.links')),
      h('ul', { class: 'plain' }, QUICK.map(([k, p]) => h('li', {}, h('a', { href: externalUrl(p), target: '_blank', rel: 'noopener noreferrer' }, t(k)))),
        want && want !== HOME ? h('li', {}, h('a', { href: externalUrl(want), target: '_blank', rel: 'noopener noreferrer' }, `kubernetes.io${pageOf(want)}`)) : null)));
  }

  // ---- lifecycle ----
  let built = false;
  async function mount() {
    const want = onDocsRoute() ? hashParams().get('u') : null;
    if (S.status === 'init') {
      S.status = 'loading';
      await ensure();
    } else if (S.status === 'loading') await ensure();
    if (S.status === 'missing') { renderMissing(want); return; }
    if (!built) {
      built = true;
      clear(root).append(grid);
      watchSize();
      const nav = await loadNav();
      note.textContent = t('docs.attrib', { version: S.info && S.info.k8s_version ? S.info.k8s_version : '' });
      if (nav.length) renderTree(); else treeEl.append(h('p', { class: 'muted pad' }, t('docs.nav.none')));
    }
    if (want) go(want, { replace: true });
    else go(S.path, {});
  }
  function unmount() { closeSide(); }

  return { el: root, mount, unmount, onStore() {} };
}
