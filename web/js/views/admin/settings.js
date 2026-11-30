// Settings (read-only running configuration) and the audit log.
import { h, clear, btn } from '../../dom.js';
import { t, has } from '../../i18n.js';
import { emptyState } from '../components.js';
import { when, table, section } from './common.js';

const yn = (v) => (v ? t('adm.on') : t('adm.off'));

/** Rows [label, value] of the settings groups, ready to render; exported for tests. */
export function settingsGroups(s) {
  const f = s.features || {};
  return [
    ['adm.set.sessions', [
      ['adm.set.limit', s.sessions.limit == null ? t('adm.infra.byProvider') : s.sessions.limit], ['adm.set.perUser', s.sessions.per_user],
      ['adm.set.practiceTtl', t('adm.set.minutes', { n: s.sessions.practice_ttl_minutes })], ['adm.set.playgroundTtl', t('adm.set.minutes', { n: s.sessions.playground_ttl_minutes })],
      ['adm.set.extensions', s.sessions.max_extensions], ['adm.set.pool', s.sessions.warm_pool_size], ['adm.set.sweep', t('adm.set.seconds', { n: s.sessions.sweep_interval_seconds })]]],
    ['adm.set.features', Object.keys(f).sort().map((k) => [`adm.feat.${k}`, yn(f[k])])],
    ['adm.set.exams', [
      ['adm.set.units', s.exams.max_units], ['adm.set.pause', t('adm.set.seconds', { n: s.exams.max_pause_seconds })], ['adm.set.provision', t('adm.set.seconds', { n: s.exams.provision_timeout_seconds })],
      ['adm.set.grace', t('adm.set.minutes', { n: s.exams.grace_minutes })], ['adm.set.templates', s.exams.templates]]],
    ['adm.set.tutor', [['adm.set.tutorOn', yn(s.tutor.enabled)], ['adm.set.model', s.tutor.model || '-'], ['adm.set.perHour', s.tutor.max_per_hour], ['adm.set.maxTokens', s.tutor.max_tokens]]],
    ['adm.set.platform', [['adm.set.provider', s.provider], ['adm.set.auth', s.auth_mode], ['adm.set.scenarios', s.catalog.scenarios], ['adm.set.catalogMode', s.catalog.mode]]],
  ];
}

export function settingsModule(env) {
  const { api, reload } = env;
  const ui = { q: '', action: '', actor: '' };
  const ACTIONS = ['user.', 'session.', 'content.', 'orphans.', 'password.', 'permission.', 'class', 'exam'];

  return {
    async load() {
      const [settings, audit] = await Promise.all([api.admSettings(), api.admAudit({ limit: 200 })]);
      return { settings, audit };
    },
    render({ settings, audit }, root) {
      root.append(h('div', { class: 'row wrap adm-head' }, h('h2', {}, t('adm.mod.settings')), h('div', { class: 'spacer' }), btn(t('admin.refresh'), { iconName: 'refresh', onclick: reload })),
        h('p', { class: 'muted small-text' }, t('adm.set.note')),
        h('div', { class: 'adm-cards' }, settingsGroups(settings).map(([title, rows]) => h('div', { class: 'card adm-set' }, h('h4', {}, t(title)),
          h('dl', { class: 'adm-dl' }, rows.map(([k, v]) => [h('dt', {}, has(k) ? t(k) : k.replace(/^adm\.feat\./, '')), h('dd', {}, String(v))]).flat())))));
      const holder = h('div', {});
      const paint = () => {
        const needle = ui.q.trim().toLowerCase();
        const rows = audit.filter((a) => (!ui.action || a.action.startsWith(ui.action)) && (!ui.actor || a.actor === ui.actor)
          && (!needle || `${a.actor} ${a.action} ${a.target} ${a.detail}`.toLowerCase().includes(needle)));
        clear(holder).append(rows.length ? table([t('admin.col.when'), t('admin.col.actor'), t('admin.col.action'), t('admin.col.target'), t('admin.col.detail')],
          rows.map((a) => h('tr', {}, h('td', {}, when(a.ts)), h('td', {}, a.actor), h('td', {}, h('code', {}, a.action)), h('td', {}, a.target), h('td', { class: 'muted' }, a.detail)))) : emptyState(t('admin.none')));
      };
      const actors = [...new Set(audit.map((a) => a.actor))].sort();
      const opt = (v, l, cur) => h('option', { value: v, selected: v === cur }, l);
      root.append(section(t('adm.audit.title'), h('p', { class: 'muted small-text' }, t('adm.audit.note')),
        h('div', { class: 'row wrap admin-toolbar' }, h('input', { type: 'search', placeholder: t('adm.audit.search'), 'aria-label': t('adm.audit.search'), oninput: (e) => { ui.q = e.target.value; paint(); } }),
          h('select', { 'aria-label': t('admin.col.action'), onchange: (e) => { ui.action = e.target.value; paint(); } }, opt('', t('adm.audit.anyAction'), ui.action), ACTIONS.map((a) => opt(a, a, ui.action))),
          h('select', { 'aria-label': t('admin.col.actor'), onchange: (e) => { ui.actor = e.target.value; paint(); } }, opt('', t('adm.audit.anyActor'), ui.actor), actors.map((a) => opt(a, a, ui.actor)))), holder));
      paint();
    },
  };
}
