// Draggable divider between the left pane and the terminal pane of a `.two-pane` layout.
// The width of the left pane is kept per layout key in localStorage (a convenience only).

const MIN_LEFT = 280, MIN_RIGHT = 320, STEP = 24;

function load(key) { try { return Number(localStorage.getItem(`kubearena.split.${key}`)) || null; } catch { return null; } }
function save(key, px) { try { localStorage.setItem(`kubearena.split.${key}`, String(Math.round(px))); } catch { /* storage blocked */ } }

export function clampLeft(px, total) {
  const max = Math.max(MIN_LEFT, total - MIN_RIGHT);
  return Math.min(Math.max(px, MIN_LEFT), max);
}

/** Insert (once) a separator before `rightEl` inside `root` and make it draggable. */
export function attachSplitter(root, rightEl, key) {
  let bar = root.querySelector(':scope > .splitter');
  if (!bar) {
    bar = document.createElement('div');
    bar.className = 'splitter';
    bar.setAttribute('role', 'separator');
    bar.setAttribute('aria-orientation', 'vertical');
    bar.setAttribute('aria-label', 'Resize the task pane');
    bar.tabIndex = 0;
    bar.title = 'Drag to resize (double-click to reset)';
    const apply = (px) => {
      const left = clampLeft(px, root.clientWidth);
      root.style.setProperty('--left-w', `${left}px`);
      bar.setAttribute('aria-valuenow', String(Math.round(left)));
      return left;
    };
    const current = () => { const l = bar.previousElementSibling; return l ? l.getBoundingClientRect().width : MIN_LEFT; };
    bar.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      bar.setPointerCapture(e.pointerId);
      root.classList.add('dragging');
      const x0 = root.getBoundingClientRect().left;
      const move = (ev) => apply(ev.clientX - x0 - 12);
      const up = () => {
        bar.removeEventListener('pointermove', move); bar.removeEventListener('pointerup', up); bar.removeEventListener('pointercancel', up);
        root.classList.remove('dragging'); save(key, current());
      };
      bar.addEventListener('pointermove', move); bar.addEventListener('pointerup', up); bar.addEventListener('pointercancel', up);
    });
    bar.addEventListener('keydown', (e) => {
      if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
      e.preventDefault();
      save(key, apply(current() + (e.key === 'ArrowLeft' ? -STEP : STEP)));
    });
    bar.addEventListener('dblclick', () => { root.style.removeProperty('--left-w'); try { localStorage.removeItem(`kubearena.split.${key}`); } catch { /* ignore */ } });
    const saved = load(key);
    if (saved) requestAnimationFrame(() => apply(saved));
  }
  if (rightEl && bar.nextElementSibling !== rightEl) root.insertBefore(bar, rightEl);
  return bar;
}
