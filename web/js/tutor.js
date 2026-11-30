// Tutor: a floating assistant next to the lesson or the task (docked panel, streamed answers, cited sources).
import { h, clear, icon, btn } from './dom.js';
import { SSEParser } from './sse.js';
import { markdownBlock } from './views/components.js';
import { friendlyError, canAct } from './state.js';
import { hashParams } from './router.js';
import { t, getLang } from './i18n.js';

const KEEP = 'kubearena.tutor';

/** What the tutor may be told about the page: the open lesson and the learner's own active practice task. */
export function tutorContext(hash, session) {
  const p = hashParams(hash);
  const lesson = /^#\/learning/.test(hash || '') ? p.get('lesson') : null;
  const practice = session && session.type === 'practice' && session.task && canAct(session.state) ? session : null;
  return { lesson_id: lesson || null, session_id: practice ? practice.id : null, hasCheck: !!(practice && practice.last_check), task: practice ? practice.task.title : null };
}

export function quickActions(ctx) {
  const out = [];
  if (ctx.session_id) {
    out.push('tutor.q.stuck');
    if (ctx.hasCheck) out.push('tutor.q.failed');
  }
  if (ctx.lesson_id) out.push('tutor.q.simple', 'tutor.q.quiz');
  if (!out.length) out.push('tutor.q.start', 'tutor.q.kubectl');
  return out;
}

export function createTutor({ api, store, config }) {
  const state = { open: false, busy: false, msgs: [], ctl: null };
  try { state.msgs = JSON.parse(sessionStorage.getItem(KEEP) || '[]'); } catch { state.msgs = []; }
  const save = () => { try { sessionStorage.setItem(KEEP, JSON.stringify(state.msgs.slice(-40))); } catch { /* no storage */ } };

  const list = h('div', { class: 'tutor-msgs', role: 'log', 'aria-live': 'polite' });
  const chips = h('div', { class: 'tutor-ctx' });
  const quick = h('div', { class: 'tutor-quick' });
  const input = h('textarea', { rows: '2', placeholder: t('tutor.placeholder'), 'aria-label': t('tutor.placeholder'), maxlength: '4000',
    onkeydown: (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(input.value); } } });
  const sendBtn = btn(t('tutor.send'), { cls: 'primary small', iconName: 'play', onclick: () => send(input.value) });
  const stopBtn = btn(t('tutor.stop'), { cls: 'small', iconName: 'stop', onclick: () => state.ctl && state.ctl.abort() });
  const panel = h('aside', { class: 'tutor-panel', 'aria-label': t('tutor.title'), hidden: true },
    h('div', { class: 'tutor-head' }, h('strong', {}, icon('bulb'), t('tutor.title')), h('div', { class: 'spacer' }),
      btn(t('tutor.clear'), { cls: 'small', onclick: () => { state.msgs = []; save(); render(); } }), h('button', { class: 'tab-x', type: 'button', 'aria-label': t('tutor.close'), onclick: () => toggle(false) }, '×')),
    chips, list, quick, h('div', { class: 'tutor-form' }, input, h('div', { class: 'row end' }, stopBtn, sendBtn)), h('p', { class: 'muted small-text tutor-note' }, t('tutor.note')));
  const fab = h('button', { class: 'tutor-fab', type: 'button', 'aria-label': t('tutor.title'), 'aria-expanded': 'false', onclick: () => toggle(!state.open) }, icon('bulb'), t('tutor.title'));
  const root = h('div', { class: 'tutor' }, fab, panel);

  const ctx = () => tutorContext(location.hash, store.session);
  function toggle(open) {
    state.open = open; panel.hidden = !open; fab.setAttribute('aria-expanded', String(open)); fab.hidden = open;
    if (open) { render(); input.focus(); }
  }
  function render() {
    const c = ctx();
    clear(chips);
    if (c.lesson_id) chips.append(h('span', { class: 'badge tag' }, t('tutor.ctx.lesson')));
    if (c.session_id) chips.append(h('span', { class: 'badge tag' }, `${t('tutor.ctx.task')}: ${c.task}`));
    if (!chips.children.length) chips.append(h('span', { class: 'muted small-text' }, t('tutor.ctx.none')));
    clear(quick).append(...quickActions(c).map((k) => h('button', { type: 'button', class: 'chip', disabled: state.busy, onclick: () => send(t(k)) }, t(k))));
    clear(list);
    if (!state.msgs.length) list.append(h('p', { class: 'muted pad' }, t('tutor.hello')));
    for (const m of state.msgs) {
      const row = h('div', { class: `tmsg ${m.role}` });
      if (m.role === 'assistant') {
        row.append(markdownBlock(m.content || '…'));
        if (m.sources && m.sources.length) row.append(h('div', { class: 'tsrc small-text muted' }, `${t('tutor.sources')}: `, ...m.sources.flatMap((s) => [h('a', { href: s.url.startsWith('/') && !s.url.startsWith('/#') ? `#/docs?u=${encodeURIComponent(s.url)}` : s.url }, `[${s.n}] ${s.title}`), ' '])));
        if (m.error) row.append(h('div', { class: 'alert error' }, m.error));
      } else row.append(h('div', {}, m.content));
      list.append(row);
    }
    list.scrollTop = list.scrollHeight;
    sendBtn.disabled = state.busy; stopBtn.hidden = !state.busy; stopBtn.disabled = !state.busy;
  }

  async function send(text) {
    text = String(text || '').trim();
    if (!text || state.busy) return;
    input.value = '';
    const c = ctx();
    state.msgs.push({ role: 'user', content: text });
    const reply = { role: 'assistant', content: '', sources: [] };
    state.msgs.push(reply);
    state.busy = true; state.ctl = new AbortController(); render();
    try {
      const res = await fetch('/api/tutor/chat', { method: 'POST', credentials: 'same-origin', signal: state.ctl.signal,
        headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
        body: JSON.stringify({ messages: state.msgs.slice(0, -1).map((m) => ({ role: m.role, content: m.content })), lesson_id: c.lesson_id, session_id: c.session_id, lang: getLang() }) });
      if (!res.ok) {
        let e = {}; try { e = await res.json(); } catch { /* no body */ }
        throw Object.assign(new Error(e.detail || res.statusText), { code: e.error, detail: e.detail, status: res.status });
      }
      const parser = new SSEParser(), dec = new TextDecoder(), rd = res.body.getReader();
      for (;;) {
        const { done, value } = await rd.read();
        if (done) break;
        for (const ev of parser.feed(dec.decode(value, { stream: true }))) {
          let d; try { d = JSON.parse(ev.data); } catch { continue; }
          if (d.type === 'sources') reply.sources = d.items;
          else if (d.type === 'delta') reply.content += d.text;
          else if (d.type === 'error') reply.error = d.detail || d.error;
          render();
        }
      }
    } catch (e) {
      if (e.name !== 'AbortError') reply.error = e.status === 403 || e.status === 409 ? (e.detail || friendlyError(e)) : friendlyError(e);
    }
    state.busy = false; state.ctl = null; save(); render();
  }

  // hidden while an exam runs (the server refuses too) and when the platform has no model configured
  const sync = () => { const off = !config.features.tutor || document.body.classList.contains('exam-running'); root.hidden = off; if (off && state.open) toggle(false); };
  new MutationObserver(sync).observe(document.body, { attributes: true, attributeFilter: ['class'] });
  window.addEventListener('hashchange', () => { if (state.open) render(); });
  store.subscribe(() => { if (state.open) render(); });
  sync(); render();
  return { el: root, open: () => toggle(true) };
}
