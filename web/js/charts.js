// Small SVG charts for the Progress page (no library). Colours come from CSS variables
// (--st-solved, --st-assisted, --st-attempted, --st-track), validated for light and dark surfaces.

const NS = 'http://www.w3.org/2000/svg';

function el(tag, attrs = {}, ...kids) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) if (v != null) e.setAttribute(k, String(v));
  for (const k of kids) if (k != null) e.append(k);
  return e;
}

// one shared tooltip per page
let tip = null;
function tooltip() {
  if (!tip) { tip = document.createElement('div'); tip.className = 'chart-tip'; tip.hidden = true; document.body.append(tip); }
  return tip;
}
function bindTip(node, html) {
  const show = (e) => {
    const t = tooltip(); t.innerHTML = html; t.hidden = false;
    const x = Math.min(e.clientX + 14, window.innerWidth - t.offsetWidth - 8);
    t.style.left = `${x}px`; t.style.top = `${e.clientY + 14}px`;
  };
  node.addEventListener('pointermove', show);
  node.addEventListener('pointerleave', () => { tooltip().hidden = true; });
}
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

export const STATUS_SERIES = [
  { key: 'solved', label: 'Solved', color: 'var(--st-solved)' },
  { key: 'assisted', label: 'Solved with solution', color: 'var(--st-assisted)' },
  { key: 'attempted', label: 'Attempted', color: 'var(--st-attempted)' },
];

export function legend(items) {
  const box = document.createElement('div');
  box.className = 'chart-legend';
  for (const it of items) {
    const sw = document.createElement('span'); sw.className = 'sw'; sw.style.background = it.color;
    const lab = document.createElement('span'); lab.textContent = it.label;
    const row = document.createElement('span'); row.append(sw, lab); box.append(row);
  }
  return box;
}

/** Horizontal stacked bars: rows = [{label, total, solved, assisted, attempted}], one row per domain. */
export function domainBars(rows, { width = 520 } = {}) {
  const labelW = 190, valueW = 56, rowH = 30, barH = 14, gap = 2;
  const plotW = width - labelW - valueW;
  const svg = el('svg', { viewBox: `0 0 ${width} ${rows.length * rowH + 4}`, class: 'chart', role: 'img',
    'aria-label': 'Progress by domain: stacked bars of solved, solved with solution and attempted tasks' });
  rows.forEach((r, i) => {
    const y = i * rowH + (rowH - barH) / 2 + 2;
    svg.append(el('text', { x: 0, y: y + barH - 2, class: 'ch-label' }, document.createTextNode(r.label)));
    const track = el('rect', { x: labelW, y, width: plotW, height: barH, rx: 4, class: 'ch-track' });
    svg.append(track);
    bindTip(track, `<b>${esc(r.label)}</b><br>${r.total - r.solved - r.assisted - r.attempted} of ${r.total} not started`);
    let x = labelW;
    for (const s of STATUS_SERIES) {
      const n = r[s.key] || 0;
      if (!n || !r.total) continue;
      const w = Math.max(2, (n / r.total) * plotW - gap);
      const seg = el('rect', { x, y, width: w, height: barH, rx: 3, fill: s.color, class: 'ch-mark' });
      bindTip(seg, `<b>${esc(r.label)}</b><br>${esc(s.label)}: ${n} of ${r.total}`);
      svg.append(seg);
      x += w + gap;
    }
    const done = r.solved + r.assisted;
    svg.append(el('text', { x: width, y: y + barH - 2, class: 'ch-value', 'text-anchor': 'end' }, document.createTextNode(`${done} / ${r.total}`)));
  });
  return svg;
}

/** Column chart of CHECKs per day; passes stacked under the other checks. days = [{date, checks, passes}]. */
export function activityColumns(days, { width = 1040, height = 200 } = {}) {
  const left = 28, bottom = 22, top = 8;
  const plotW = width - left, plotH = height - bottom - top;
  const max = Math.max(4, ...days.map((d) => d.checks));
  const yMax = Math.ceil(max / 4) * 4;
  const colW = plotW / Math.max(1, days.length);
  const svg = el('svg', { viewBox: `0 0 ${width} ${height}`, class: 'chart', role: 'img',
    'aria-label': `CHECKs per day for the last ${days.length} days, passed and not passed` });
  for (let t = 0; t <= 4; t++) {           // recessive grid, 4 steps
    const v = (yMax / 4) * t, y = top + plotH - (v / yMax) * plotH;
    svg.append(el('line', { x1: left, x2: width, y1: y, y2: y, class: t ? 'ch-grid' : 'ch-axis' }));
    svg.append(el('text', { x: left - 6, y: y + 4, class: 'ch-tick', 'text-anchor': 'end' }, document.createTextNode(String(v))));
  }
  days.forEach((d, i) => {
    const x = left + i * colW + 2, w = Math.max(2, colW - 4);
    const hit = el('rect', { x: left + i * colW, y: top, width: colW, height: plotH, fill: 'transparent' });
    const fails = d.checks - d.passes;
    const hp = (d.passes / yMax) * plotH, hf = (fails / yMax) * plotH;
    if (d.passes) svg.append(el('rect', { x, y: top + plotH - hp, width: w, height: hp, rx: 3, fill: 'var(--st-solved)', class: 'ch-mark' }));
    if (fails) svg.append(el('rect', { x, y: top + plotH - hp - hf - (d.passes ? 2 : 0), width: w, height: hf, rx: 3, fill: 'var(--st-attempted)', class: 'ch-mark' }));
    const label = new Date(`${d.date}T00:00:00Z`).toLocaleDateString(undefined, { month: 'short', day: 'numeric', timeZone: 'UTC' });
    bindTip(hit, `<b>${esc(label)}</b><br>${d.checks} CHECK${d.checks === 1 ? '' : 's'}, ${d.passes} passed`);
    svg.append(hit);
    if (i % 7 === (days.length - 1) % 7) {
      svg.append(el('text', { x: left + i * colW + colW / 2, y: height - 6, class: 'ch-tick', 'text-anchor': 'middle' }, document.createTextNode(label)));
    }
  });
  return svg;
}
