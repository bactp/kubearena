// Overview: health badge, accounts, sessions by state, warm pool, slots, capacity (RAM and CPU), things that need action.
import { h, icon } from '../../dom.js';
import { t } from '../../i18n.js';
import { kpi, section, usageBar, gib, cores } from './common.js';

const REASONS = ['provider', 'database', 'failures', 'slots'];

export function statusBlock(st) {
  const ok = st.state === 'healthy';
  return h('div', { class: `adm-health ${ok ? 'healthy' : 'degraded'}`, role: 'status' },
    h('span', { class: 'adm-health-dot', 'aria-hidden': 'true' }),
    h('div', {}, h('strong', {}, ok ? t('adm.health.healthy') : t('adm.health.degraded')),
      h('div', { class: 'small-text' }, ok ? t('adm.health.healthyNote') : (st.reasons || []).filter((r) => REASONS.includes(r)).map((r) => t(`adm.reason.${r}`, { n: st.failed_1h, max: st.failed_threshold })).join(' · '))));
}

export function overviewModule(env) {
  return {
    load: () => env.api.admOverview(),
    render(o, root) {
      const sl = o.slots;
      const limit = sl.limit == null ? '∞' : sl.limit;
      root.append(h('div', { class: 'row wrap adm-head' }, h('h2', {}, t('adm.mod.overview')), h('div', { class: 'spacer' }), statusBlock(o.status)));
      root.append(h('div', { class: 'kpis adm-kpis' },
        kpi(sl.used == null ? '?' : `${sl.used} / ${limit}`, t('adm.kpi.slots'), { cls: sl.free === 0 ? 'warn' : '', hint: t('adm.kpi.slotsHint') }),
        kpi(o.sessions.running, t('adm.kpi.running')),
        kpi(o.sessions.provisioning, t('adm.kpi.provisioning')),
        kpi(o.sessions.resetting, t('adm.kpi.resetting')),
        kpi(o.sessions.failed_1h, t('adm.kpi.failed'), { cls: o.sessions.failed_1h ? 'warn' : '', hint: t('adm.kpi.failedHint') }),
        kpi(`${o.warm_pool.ready} / ${o.warm_pool.target}`, t('adm.kpi.pool'), { hint: t('adm.kpi.poolHint') }),
        kpi(o.accounts.total, t('adm.kpi.accounts'), { hint: t('adm.kpi.accountsHint', { a: o.accounts.active_7d, b: o.accounts.instructors }) })));

      const nodes = o.capacity.nodes || [];
      root.append(section(t('adm.capacity'), h('p', { class: 'muted small-text' }, t('adm.capacity.note', { provider: o.capacity.provider })),
        nodes.length ? h('div', { class: 'adm-nodes' }, nodes.map((n) => h('div', { class: 'adm-node card' }, h('strong', {}, n.name),
          usageBar(t('adm.ram'), n.memory_requested_mib, n.memory_allocatable_mib, `${gib(n.memory_requested_mib)} / ${gib(n.memory_allocatable_mib)}`),
          n.cpu_allocatable_m ? usageBar(t('adm.cpu'), n.cpu_requested_m, n.cpu_allocatable_m, t('adm.cpu.of', { a: cores(n.cpu_requested_m), b: cores(n.cpu_allocatable_m) })) : null))) : h('p', { class: 'muted' }, t('adm.capacity.none'))));

      const a = o.attention;
      const todo = [];
      if (a.password_requests) todo.push([t('adm.todo.password', { n: a.password_requests }), '#/admin/users', t('adm.todo.open')]);
      if (a.expired) todo.push([t('adm.todo.expired', { n: a.expired }), '#/admin/users', t('adm.todo.open')]);
      if (a.expiring_14d) todo.push([t('adm.todo.expiring', { n: a.expiring_14d }), '#/admin/users', t('adm.todo.open')]);
      if (a.failed_sessions) todo.push([t('adm.todo.failed', { n: a.failed_sessions }), '#/admin/sessions', t('adm.todo.open')]);
      if (a.orphans) todo.push([t('adm.todo.orphans', { n: a.orphans }), '#/admin/sessions', t('adm.todo.open')]);
      root.append(section(t('adm.todo.title'), todo.length ? h('div', { class: 'adm-todos' }, todo.map(([text, href, go]) => h('div', { class: 'adm-todo' }, icon('warn'), h('span', {}, text), h('div', { class: 'spacer' }), h('a', { class: 'btn small', href }, go))))
        : h('div', { class: 'alert adm-ok' }, icon('check'), t('adm.todo.none'))));
    },
  };
}
