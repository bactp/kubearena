// Infrastructure: provider, nodes (CPU and RAM requested vs allocatable), VMs per session, warm pool, session limit, failed provisioning.
import { h, btn, icon } from '../../dom.js';
import { t } from '../../i18n.js';
import { stateLabel } from '../../state.js';
import { badge, emptyState } from '../components.js';
import { when, table, kpi, section, usageBar, gib, cores, fmtDuration } from './common.js';

export function infraModule(env) {
  const { api, reload } = env;
  return {
    load: () => api.admInfra(),
    render(d, root) {
      const sl = d.slots;
      root.append(h('div', { class: 'row wrap adm-head' }, h('h2', {}, t('adm.mod.infra')), h('div', { class: 'spacer' }), btn(t('admin.refresh'), { iconName: 'refresh', onclick: reload })));
      if (d.error) root.append(h('div', { class: 'alert error' }, icon('warn'), t('adm.infra.error', { e: d.error })));
      root.append(h('div', { class: 'kpis adm-kpis five' },
        kpi(d.provider, t('adm.infra.provider')),
        kpi(sl.used == null ? '?' : `${sl.used} / ${sl.limit == null ? '∞' : sl.limit}`, t('adm.kpi.slots'), { hint: t('adm.kpi.slotsHint') }),
        kpi(d.session_limit == null ? t('adm.infra.byProvider') : d.session_limit, t('adm.infra.limit'), { hint: sl.provider_max != null ? t('adm.infra.providerMax', { n: sl.provider_max }) : '' }),
        kpi(`${d.warm_pool.ready} / ${d.warm_pool.target}`, t('adm.kpi.pool'), { hint: d.warm_pool.filling ? t('adm.infra.filling', { n: d.warm_pool.filling }) : '' }),
        kpi(d.vm_total, t('adm.infra.vms'), { hint: t('adm.infra.perUser', { n: d.sessions_per_user }) })));
      root.append(section(t('adm.infra.nodes'), d.nodes.length ? table([t('adm.col.node'), t('adm.ram'), t('adm.cpu')], d.nodes.map((n) => h('tr', {}, h('td', {}, h('strong', {}, n.name)),
        h('td', { class: 'adm-cell-bar' }, usageBar('', n.memory_requested_mib, n.memory_allocatable_mib, `${gib(n.memory_requested_mib)} / ${gib(n.memory_allocatable_mib)}`)),
        h('td', { class: 'adm-cell-bar' }, n.cpu_allocatable_m ? usageBar('', n.cpu_requested_m, n.cpu_allocatable_m, t('adm.cpu.of', { a: cores(n.cpu_requested_m), b: cores(n.cpu_allocatable_m) })) : '-')))) : emptyState(t('adm.capacity.none'))));
      if (d.estimate) root.append(estimateSection(d.estimate));
      root.append(section(t('adm.infra.perSession'), d.sessions.length ? table(['ID', t('admin.col.owner'), t('admin.col.type'), t('admin.col.state'), t('adm.col.vms'), t('adm.col.sandbox'), t('adm.col.age')],
        d.sessions.map((s) => h('tr', {}, h('td', {}, h('code', {}, s.id)), h('td', {}, s.owner), h('td', {}, s.type), h('td', {}, badge(stateLabel(s.state), `state-${s.state}`)), h('td', {}, s.vms == null ? '-' : String(s.vms)),
          h('td', {}, s.sandbox_id ? h('code', {}, s.sandbox_id) : '-'), h('td', {}, fmtDuration(s.age_seconds))))) : h('p', { class: 'muted' }, t('adm.infra.noSessions'))));
      root.append(section(t('adm.infra.failed'), d.failed_provisioning.length ? table(['ID', t('admin.col.owner'), t('adm.col.reason'), t('admin.col.created')],
        d.failed_provisioning.map((s) => h('tr', {}, h('td', {}, h('code', {}, s.id)), h('td', {}, s.owner), h('td', { class: 'muted' }, s.message || '-'), h('td', {}, when(s.created_at))))) : h('p', { class: 'muted' }, t('adm.infra.noFailed'))));
    },
  };
}

function estimateSection(e) {
  const rec = e.recommended;
  const verdict = e.limit == null ? t('adm.est.noLimit', { n: rec }) : e.limit > e.total ? t('adm.est.tooHigh', { a: e.limit, n: rec }) : e.limit < rec ? t('adm.est.room', { a: e.limit, n: rec }) : t('adm.est.ok', { a: e.limit });
  return section(t('adm.est.title'), h('div', {},
    h('div', { class: 'kpis adm-kpis four' },
      kpi(e.more, t('adm.est.more'), { hint: t('adm.est.moreHint') }),
      kpi(e.total, t('adm.est.total'), { hint: t('adm.est.totalHint') }),
      kpi(rec, t('adm.est.recommended'), { hint: t('adm.est.recommendedHint') }),
      kpi(gib(e.per_session_mib), t('adm.est.per'), { hint: t('adm.est.perHint') })),
    h('p', { class: 'adm-note' }, verdict),
    e.cpu_hot ? h('div', { class: 'alert warn' }, icon('warn'), t('adm.est.cpuHot')) : '',
    table([t('adm.col.node'), t('adm.est.free'), t('adm.est.fits')], e.nodes.map((n) => h('tr', {}, h('td', {}, h('strong', {}, n.name)), h('td', {}, gib(n.free_mib)), h('td', {}, String(n.fits))))),
    h('p', { class: 'muted small-text' }, t('adm.est.exam', { n: e.exam_units })),
    h('p', { class: 'muted small-text' }, t('adm.est.how', { n: rec }))));
}
