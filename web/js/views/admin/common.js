// Shared helpers of the Admin Console modules.
import { h, clear, btn, toast } from '../../dom.js';
import { friendlyError } from '../../state.js';
import { t } from '../../i18n.js';

export const day = (iso) => (iso ? iso.slice(0, 10) : '');
export const when = (iso) => (iso ? new Date(iso).toLocaleString() : '-');
export const csvCell = (v) => `"${String(v == null ? '' : v).replace(/"/g, '""')}"`;

/** "45 s", "12 min", "3 h 05 min", "2 d 4 h": compact age or duration in the interface language. */
export function fmtDuration(sec) {
  if (sec == null || Number.isNaN(Number(sec))) return '-';
  const s = Math.max(0, Math.round(sec));
  if (s < 60) return t('adm.dur.s', { n: s });
  const m = Math.floor(s / 60);
  if (m < 60) return t('adm.dur.min', { n: m });
  const hh = Math.floor(m / 60);
  if (hh < 24) return t('adm.dur.h', { h: hh, m: String(m % 60).padStart(2, '0') });
  return t('adm.dur.d', { d: Math.floor(hh / 24), h: hh % 24 });
}

export const gib = (mib) => `${(mib / 1024).toFixed(mib >= 10240 ? 0 : 1)} GiB`;
export const cores = (milli) => `${(milli / 1000).toFixed(milli % 1000 === 0 ? 0 : 1)}`;
export const percent = (used, total) => (total > 0 ? Math.min(100, Math.round((100 * used) / total)) : 0);
/** Colour of a usage bar: green below 70 %, amber to 85 %, red above. */
export const tone = (pct) => (pct > 85 ? 'bad' : pct > 70 ? 'warn' : 'ok');

export function table(cols, rows, cls = '') {
  return h('div', { class: `table-wrap ${cls}` }, h('table', {}, h('thead', {}, h('tr', {}, cols.map((c) => h('th', { scope: 'col' }, c)))), h('tbody', {}, rows)));
}

export function kpi(value, label, { cls = '', hint = '' } = {}) {
  return h('div', { class: `kpi ${cls}` }, h('div', { class: 'kpi-value' }, String(value)), h('div', { class: 'kpi-label' }, label), hint ? h('div', { class: 'kpi-hint muted small-text' }, hint) : null);
}

/** A labelled usage bar: label, bar, text ("3.1 / 16 GiB (19%)"). */
export function usageBar(label, used, total, text) {
  const p = percent(used, total);
  return h('div', { class: label ? 'adm-usage' : 'adm-usage nolabel' }, h('div', { class: 'adm-usage-label' }, label),
    h('div', { class: 'bar adm-bar', role: 'img', 'aria-label': `${label}: ${p}%` }, h('span', { class: `adm-fill ${tone(p)}`, style: `width:${p}%` })),
    h('div', { class: 'muted small-text adm-usage-text' }, `${text} (${p}%)`));
}

export const section = (title, ...kids) => h('section', { class: 'adm-section' }, h('h3', {}, title), ...kids);
export const openDialog = (dlg) => { dlg.addEventListener('close', () => dlg.remove()); document.body.append(dlg); dlg.showModal(); };
export const label = (text, ...kids) => h('label', {}, text, ...kids);

export async function guard(fn, ok) {
  try { const r = await fn(); if (ok) toast(ok); return r; } catch (e) { toast(friendlyError(e), 'error'); return null; }
}

/** A modal form: onSubmit(dlg) may throw to show the error in the dialog. */
export function form(title, fields, onSubmit, okLabel) {
  const err = h('div', { class: 'alert error', hidden: true });
  const dlg = h('dialog', { class: 'dlg' });
  const f = h('form', { method: 'dialog', class: 'form' }, h('h3', {}, title), ...fields, err,
    h('div', { class: 'row end' }, btn(t('common.cancel'), { onclick: () => dlg.close() }), btn(okLabel, { cls: 'primary', type: 'submit' })));
  f.addEventListener('submit', async (e) => { e.preventDefault(); try { await onSubmit(dlg); } catch (ex) { err.hidden = false; err.textContent = friendlyError(ex); } });
  dlg.append(f); openDialog(dlg);
  return dlg;
}

/** A segmented control: items [[value, label]], current value, onChange(value). */
export function segmented(items, current, onChange) {
  return h('div', { class: 'seg', role: 'tablist' }, items.map(([v, l]) => h('button', { type: 'button', role: 'tab', 'aria-selected': String(v === current), onclick: () => onChange(v) }, l)));
}

export const emptyRow = (cols, text) => h('tr', {}, h('td', { colspan: String(cols), class: 'muted' }, text));
export { clear };
