// Sessions: every session by state with age, owner, task, VM and provisioning latency; inspect, terminate, force reset, retry, orphan cleanup.
import { h, clear, btn, icon, confirmDialog, toast } from '../../dom.js';
import { t } from '../../i18n.js';
import { stateLabel } from '../../state.js';
import { badge, emptyState } from '../components.js';
import { when, table, guard, fmtDuration, segmented, openDialog } from './common.js';

export const GROUPS = {
  all: null,
  running: ['ACTIVE', 'CHECKING'],
  provisioning: ['REQUESTED', 'PROVISIONING', 'SETUP', 'CONFIRMING'],
  resetting: ['RESETTING'],
  failed: ['INVALID'],
  ended: ['ENDED', 'DESTROYED'],
};

/** Sessions of one group ('all' keeps everything). */
export function inGroup(rows, group) {
  const states = GROUPS[group];
  return states ? rows.filter((r) => states.includes(r.state)) : rows;
}

export function sessionsModule(env) {
  const { api, reload } = env;
  const ui = { group: 'all', data: null };

  async function act(kind, s) {
    const key = { terminate: 'terminate', 'force-reset': 'reset', retry: 'retry' }[kind];
    if (!(await confirmDialog(t(`adm.sess.${key}.title`), t(`adm.sess.${key}.body`, { id: s.id, u: s.owner }), t(`adm.sess.${key}.ok`)))) return;
    if (await guard(() => api.admSessionAction(s.id, kind), t(`adm.sess.${key}.done`))) reload();
  }

  async function inspect(s) {
    const body = h('div', {}, h('p', { class: 'muted' }, t('common.loading')));
    const dlg = h('dialog', { class: 'dlg wide adm-inspect', 'aria-label': s.id }, h('h3', {}, t('adm.sess.inspect'), ' ', h('code', {}, s.id)), body,
      h('div', { class: 'row end' }, btn(t('adm.close'), { cls: 'primary', onclick: () => dlg.close() })));
    openDialog(dlg);
    try {
      const d = await api.admSession(s.id);
      clear(body).append(
        h('div', { class: 'adm-facts' }, [[t('admin.col.state'), badge(stateLabel(d.state), `state-${d.state}`)], [t('admin.col.owner'), d.owner], [t('admin.col.scenario'), d.scenario_id || '-'],
          [t('adm.col.sandbox'), d.sandbox_id || '-'], [t('admin.col.created'), when(d.created_at)], [t('admin.col.expires'), when(d.expires_at)], [t('adm.col.latency'), fmtDuration(d.provisioning_seconds)],
          [t('adm.sess.attempt'), String(d.attempt)]].map(([k, v]) => h('div', {}, h('div', { class: 'muted small-text' }, k), h('div', {}, v)))),
        d.message ? h('div', { class: 'alert warn' }, icon('warn'), d.message) : null,
        h('h4', {}, t('adm.sess.targets')), d.targets.length ? h('p', {}, d.targets.map((x) => h('span', { class: 'badge tag adm-gap' }, `${x.name} · ${x.role}`))) : h('p', { class: 'muted' }, t('adm.sess.noTargets')),
        h('h4', {}, t('adm.sess.log')), h('pre', { class: 'log adm-log', tabindex: '0' }, d.log.length ? d.log.map((l) => `${(l.ts || '').slice(11, 19)} ${l.line}`).join('\n') : t('adm.sess.noLog')));
    } catch (e) { clear(body).append(h('div', { class: 'alert error' }, e.message)); }
  }

  async function cleanup(orphans) {
    if (!(await confirmDialog(t('adm.orph.title'), t('adm.orph.body', { n: orphans.length }), t('adm.orph.ok')))) return;
    const r = await guard(() => api.admCleanupOrphans());
    if (r) { toast(t('adm.orph.done', { n: r.count })); reload(); }
  }

  function row(s) {
    const a = s.actions || {};
    return h('tr', {}, h('td', {}, h('code', {}, s.id)), h('td', {}, s.owner),
      h('td', {}, s.task || s.scenario_id || h('span', { class: 'muted' }, s.type === 'exam_unit' ? t('adm.sess.examUnit') : s.type), s.task ? h('div', { class: 'muted small-text' }, s.type) : null),
      h('td', {}, badge(stateLabel(s.state), `state-${s.state}`), s.state === 'INVALID' && s.message ? h('div', { class: 'muted small-text adm-msg', title: s.message }, s.message.slice(0, 70)) : null),
      h('td', {}, fmtDuration(s.age_seconds)), h('td', {}, s.vms == null ? '-' : String(s.vms), s.sandbox_id ? h('div', { class: 'muted small-text' }, h('code', {}, s.sandbox_id)) : null),
      h('td', {}, fmtDuration(s.provisioning_seconds)),
      h('td', { class: 'actions-cell' }, h('div', { class: 'adm-actions' }, btn(t('adm.sess.inspect'), { cls: 'small', onclick: () => inspect(s) }),
        a.retry ? btn(t('adm.sess.retry.ok'), { cls: 'small primary', onclick: () => act('retry', s) }) : null,
        a.force_reset ? btn(t('adm.sess.reset.ok'), { cls: 'small', onclick: () => act('force-reset', s) }) : null,
        a.terminate ? btn(t('adm.sess.terminate.ok'), { cls: 'small danger', onclick: () => act('terminate', s) }) : null)));
  }

  return {
    async load() { ui.data = await api.admSessions(); return ui.data; },
    render(data, root) {
      const all = data.sessions;
      const counts = Object.fromEntries(Object.keys(GROUPS).map((g) => [g, inGroup(all, g).length]));
      const holder = h('div', {});
      function paint() {
        const rows = inGroup(all, ui.group);
        clear(holder).append(rows.length ? table(['ID', t('admin.col.owner'), t('admin.col.scenario'), t('admin.col.state'), t('adm.col.age'), t('adm.col.vms'), t('adm.col.latency'), ''], rows.map(row), 'adm-sessions') : emptyState(t('admin.none')));
      }
      const seg = h('div', {});
      const drawSeg = () => clear(seg).append(segmented(Object.keys(GROUPS).map((g) => [g, `${t(`adm.group.${g}`)} (${counts[g]})`]), ui.group, (g) => { ui.group = g; drawSeg(); paint(); }));
      drawSeg();
      root.append(h('div', { class: 'row wrap adm-head' }, h('h2', {}, t('adm.mod.sessions')), h('div', { class: 'spacer' }), btn(t('admin.refresh'), { iconName: 'refresh', onclick: reload })));
      if (data.orphans.length) {
        root.append(h('div', { class: 'alert warn adm-orphans' }, icon('warn'), h('span', {}, t('adm.orph.note', { n: data.orphans.length })), h('div', { class: 'spacer' }),
          btn(t('adm.orph.ok'), { cls: 'small', onclick: () => cleanup(data.orphans) })));
      }
      root.append(seg, holder);
      paint();
    },
  };
}
