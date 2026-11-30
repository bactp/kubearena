// Small DOM helpers shared by the Instructor Studio screens.
import { h, btn, toast } from '../../dom.js';
import { friendlyError } from '../../state.js';
import { t } from '../../i18n.js';

export const when = (iso) => (iso ? new Date(iso).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' }) : '–');
export const day = (iso) => (iso ? new Date(iso).toLocaleDateString() : '–');

/** Run an API call; report failures as a toast and return null. */
export async function guard(fn, ok) {
  try { const r = await fn(); if (ok) toast(ok); return r; } catch (e) { toast(friendlyError(e), 'error'); return null; }
}

export function openDialog(node) {
  const dlg = h('dialog', { class: 'dlg inst-dlg' }, node);
  dlg.addEventListener('close', () => dlg.remove());
  document.body.append(dlg);
  if (dlg.showModal) dlg.showModal(); else dlg.setAttribute('open', '');
  return dlg;
}

/** A form dialog: `fields` are label/input pairs; onSubmit(dlg) returns a promise, the dialog closes when it resolves truthy. */
export function formDialog(title, fields, submitLabel, onSubmit, extra) {
  const err = h('div', { class: 'alert error', hidden: true });
  let dlg;
  const form = h('form', { class: 'form', onsubmit: async (e) => {
    e.preventDefault(); err.hidden = true;
    try { if (await onSubmit()) dlg.close('ok'); } catch (ex) { err.hidden = false; err.textContent = friendlyError(ex); }
  } }, h('h3', {}, title), extra || null, fields, err,
  h('div', { class: 'row end' }, btn(t('inst.cancel'), { onclick: () => dlg.close('cancel') }), btn(submitLabel, { cls: 'primary', type: 'submit' })));
  dlg = openDialog(form);
  return dlg;
}

export async function copyText(text) {
  try { await navigator.clipboard.writeText(text); return true; } catch (e) { /* insecure context or blocked: fall through */ }
  try {
    const ta = h('textarea', { style: 'position:fixed;opacity:0' }, text);
    document.body.append(ta); ta.select();
    const ok = document.execCommand('copy'); ta.remove(); return ok;
  } catch (e) { return false; }
}

export function table(cols, rows, cls = '') {
  return h('div', { class: `table-wrap ${cls}`.trim() }, h('table', { class: 'inst-table' }, h('thead', {}, h('tr', {}, cols.map((c) => h('th', { scope: 'col' }, c)))), h('tbody', {}, rows)));
}
