// Interface language: English, Korean, Vietnamese. `t(KEY, {name: value})`; a missing key falls back to English,
// then to the key itself. The choice is kept in localStorage (a convenience only) and applied by reloading the page.
import en from './locales/en.js';
import vi from './locales/vi.js';
import ko from './locales/ko.js';

export const LOCALES = { en: 'English', ko: '한국어', vi: 'Tiếng Việt' };
const DICTS = { en, ko, vi };
const STORE = 'kubearena.lang';

export function detectLang(nav = globalThis.navigator, storage = globalThis.localStorage, search = globalThis.location ? globalThis.location.search : '') {
  const q = /[?&]lang=(\w\w)/.exec(search || '');       // ?lang=vi picks a language for this visit (shareable link)
  if (q && DICTS[q[1]]) return q[1];
  try { const s = storage && storage.getItem(STORE); if (s && DICTS[s]) return s; } catch { /* storage blocked */ }
  for (const l of (nav && (nav.languages || [nav.language])) || []) {
    const code = String(l || '').slice(0, 2).toLowerCase();
    if (DICTS[code]) return code;
  }
  return 'en';
}

let lang = detectLang();
export const getLang = () => lang;
export function setLang(l, { reload = true } = {}) {
  if (!DICTS[l]) return;
  lang = l;
  try { localStorage.setItem(STORE, l); } catch { /* ignore */ }
  if (typeof document !== 'undefined') document.documentElement.lang = l;
  if (reload && typeof location !== 'undefined') location.reload();
}
export function useLang(l) { if (DICTS[l]) lang = l; }   // tests

export const has = (key) => DICTS[lang][key] !== undefined || en[key] !== undefined;

export function t(key, vars) {
  let s = DICTS[lang][key];
  if (s === undefined) s = en[key];
  if (s === undefined) return key;
  return vars ? s.replace(/\{(\w+)\}/g, (m, k) => (vars[k] !== undefined ? String(vars[k]) : m)) : s;
}
