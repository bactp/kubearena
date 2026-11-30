import { attachSplitter } from '../split.js';
import { h, clear, btn, confirmDialog, toast } from '../dom.js';
import { friendlyError, canAct, formatCountdown } from '../state.js';
import { StateBlock, emptyState, badge } from './components.js';
import { t } from '../i18n.js';

export function createPlaygroundView(ctx) {
  const { api, store, pane } = ctx;
  const stateBlock = new StateBlock();
  const info = h('div', { class: 'pg-info' });
  const root = h('div', { class: 'two-pane' });
  const left = h('section', { class: 'pane left-pane', 'aria-label': t('pg.title') }, h('div', { class: 'pane-head' }, h('h2', { class: 'pane-title' }, t('pg.title'))), h('div', { class: 'pane-body' }, info));
  root.append(left);
  let busy = false;

  const pg = () => (store.session && store.session.type === 'playground' && !['ENDED', 'DESTROYED'].includes(store.session.state) ? store.session : null);

  async function run(fn, ok) {
    busy = true; render();
    try { const r = await fn(); if (ok) toast(ok); return r; }
    catch (e) { toast(friendlyError(e), 'error'); }
    finally { busy = false; render(); }
  }
  const create = async () => { const s = await run(() => api.createSession({ type: 'playground' })); if (s) store.adopt(s); };
  const extend = async () => { const s = await run(() => api.extend(pg().id), t('shell.extended')); if (s) store.setSession(s); else store.refresh().catch(() => {}); };
  const reset = async () => {
    if (!(await confirmDialog(t('pg.reset.title'), t('pg.reset.body'), t('pg.reset')))) return;
    const s = await run(() => api.restart(pg().id)); if (s) { store.setSession(s); store.watch(s.id); }
  };
  const del = async () => {
    if (!(await confirmDialog(t('pg.delete.title'), t('pg.delete.body'), t('pg.delete')))) return;
    await run(() => api.remove(pg().id), t('pg.delete.done')); store.refresh().catch(() => {});
  };

  function render() {
    clear(info);
    const other = store.session && store.session.type === 'practice' && !['ENDED', 'DESTROYED'].includes(store.session.state);
    const s = pg();
    if (!s) {
      info.append(emptyState(t('pg.intro'), t('pg.introText'),
        other ? h('p', { class: 'alert warn' }, t('pg.practiceActive'), h('a', { href: '#/practice' }, t('pg.resume')), t('pg.orEnd'))
          : btn(t('pg.create'), { iconName: 'play', cls: 'primary', disabled: busy, onclick: create })));
      return;
    }
    const ok = canAct(s.state);
    info.append(h('div', { class: 'row wrap' }, h('strong', {}, t('pg.title')), badge(t('pg.extensions', { n: s.extensions }), 'tag')),
      stateBlock.el,
      h('p', {}, t('pg.expires'), h('strong', { dataset: { countdown: s.expires_at } }, formatCountdown(s.expires_at))),
      h('div', { class: 'actions' },
        btn(t('shell.extend'), { iconName: 'clock', disabled: busy, onclick: extend }),
        btn(t('pg.reset'), { iconName: 'undo', disabled: busy || !ok, onclick: reset }),
        btn(t('pg.delete'), { iconName: 'stop', cls: 'danger', disabled: busy, onclick: del })));
    stateBlock.update(store);
  }

  return {
    el: root,
    mount() { root.append(pane.el); attachSplitter(root, pane.el, 'playground'); pane.setExtraTabs([]); render(); pane.mounted(); },
    onStore() { render(); },
  };
}
