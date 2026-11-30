// Hash router. Routes are "#/name"; unknown routes fall back to the default.

export function parseHash(hash, routes, fallback) {
  const name = String(hash || '').replace(/^#\/?/, '').split(/[/?]/)[0];
  return routes.includes(name) ? name : fallback;
}

export function createRouter({ routes, fallback, onRoute, win = globalThis }) {
  const current = () => parseHash(win.location.hash, routes, fallback);
  const handle = () => onRoute(current());
  win.addEventListener('hashchange', handle);
  return {
    start: handle,
    current,
    go(name) { if (current() === name && win.location.hash === `#/${name}`) handle(); else win.location.hash = `#/${name}`; },
  };
}

/** Query parameters after "?" in a "#/name?a=1&b=2" hash. */
export function hashParams(hash = globalThis.location ? globalThis.location.hash : '') {
  const i = String(hash || '').indexOf('?');
  return new URLSearchParams(i >= 0 ? String(hash).slice(i + 1) : '');
}

/** Path segments of the hash without the query: "#/admin/sessions?x=1" -> ["admin", "sessions"]. */
export function hashPath(hash = globalThis.location ? globalThis.location.hash : '') {
  return String(hash || '').replace(/^#\/?/, '').split('?')[0].split('/').filter(Boolean);
}
