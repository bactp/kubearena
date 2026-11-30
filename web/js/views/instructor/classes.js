// Instructor Studio: the class list, a class's Members and Settings tabs, and the instructor's own activity.
import { h, clear, btn, icon, confirmDialog, toast } from '../../dom.js';
import { t } from '../../i18n.js';
import { badge, errorBox, emptyState } from '../components.js';
import { classHref, classFlags, isOpenClass } from './helpers.js';
import { when, day, guard, formDialog, copyText, table } from './ui.js';

/** The list of classes (all classes for an admin). */
export function renderClasses(box, env) {
  const { api, isAdmin } = env;
  const ui = { rows: [], archived: false };
  const list = h('div', {});
  function draw() {
    clear(list);
    const rows = ui.rows.filter((c) => ui.archived || !c.archived);
    if (!rows.length) { list.append(emptyState(t('inst.classes.empty'), t('inst.classes.emptyHint'), btn(t('inst.classes.new'), { cls: 'primary', iconName: 'plus', onclick: create }))); return; }
    list.append(table([t('inst.col.name'), t('inst.col.owner'), t('inst.col.members'), t('inst.col.live'), t('inst.col.exams'), t('inst.col.ends'), t('inst.col.code')],
      rows.map((c) => h('tr', {}, h('td', {}, h('a', { href: classHref(c.id) }, h('strong', {}, c.name)), ' ', classFlags(c).map((f) => badge(t(`inst.class.${f}`), f === 'archived' ? 'tag' : 'st-attempted'))),
        h('td', {}, c.owner || t('inst.class.admins')), h('td', { class: 'num' }, String(c.members)), h('td', { class: 'num' }, c.live ? badge(String(c.live), 'state-ACTIVE') : '0'), h('td', { class: 'num' }, String(c.exams)),
        h('td', {}, c.ends_at ? day(c.ends_at) : h('span', { class: 'muted' }, t('inst.class.noEnd'))), h('td', {}, h('code', { class: 'inst-code' }, c.code))))));
  }
  function create() {
    const name = h('input', { type: 'text', required: true, maxlength: '100', autofocus: true });
    const ends = h('input', { type: 'date' });
    const owner = h('input', { type: 'text', autocomplete: 'off', maxlength: '200' });
    const fields = [h('label', {}, t('inst.create.name'), name), h('label', {}, t('inst.create.ends'), ends)];
    if (isAdmin) fields.push(h('label', {}, t('inst.create.owner'), owner, h('span', { class: 'small-text' }, t('inst.create.ownerHint'))));
    formDialog(t('inst.create.title'), fields, t('inst.create.save'), async () => {
      const c = await api.instCreateClass({ name: name.value, ends_at: ends.value || null, owner: owner.value.trim() || null });
      toast(t('inst.create.done'));
      location.hash = classHref(c.id, 'members');
      return true;
    });
  }
  async function load() {
    try { ui.rows = await api.instClasses(); draw(); } catch (e) { clear(list).append(errorBox(e, load)); }
  }
  const showArchived = h('input', { type: 'checkbox', onchange: (e) => { ui.archived = e.target.checked; draw(); } });
  clear(box).append(h('div', { class: 'row inst-toolbar' }, h('p', { class: 'muted inst-intro' }, t('inst.classes.intro')), h('div', { class: 'spacer' }),
    h('label', { class: 'check small-text' }, showArchived, ' ', t('inst.classes.showArchived')), btn(t('inst.classes.new'), { cls: 'primary', iconName: 'plus', onclick: create })), list);
  return load();
}

/** Members tab. */
export function renderMembers(box, env) {
  const { api, cls } = env;
  const text = h('textarea', { rows: '4', placeholder: 'student01\nstudent02, student03', 'aria-label': t('inst.mb.add'), disabled: !isOpenClass(cls) });
  const result = h('div', { class: 'inst-result', role: 'status', 'aria-live': 'polite' });
  const list = h('div', {});
  async function add() {
    clear(result);
    if (!text.value.trim()) return;
    const r = await guard(() => api.instAddMembers(cls.id, text.value));
    if (!r) return;
    const line = (key, items, tone) => (items.length ? h('div', { class: `alert ${tone}` }, icon(tone === 'warn' ? 'warn' : 'check'), t(key, { list: items.join(', ') })) : null);
    result.append(line('inst.mb.added', r.added, ''), line('inst.mb.already', r.already, ''), line('inst.mb.unknown', r.unknown, 'warn'));
    text.value = r.unknown.join('\n');         // what could not be added stays in the box to fix
    load();
  }
  async function remove(m) {
    if (!(await confirmDialog(t('inst.mb.removeTitle', { name: m.username }), t('inst.mb.removeBody'), t('inst.mb.remove')))) return;
    if (await guard(() => api.instRemoveMember(cls.id, m.username))) load();
  }
  async function load() {
    try {
      const rows = await api.instMembers(cls.id);
      clear(list).append(h('h3', {}, `${t('inst.mb.title')} (${rows.length})`), rows.length ? table([t('inst.st.user'), 'E-mail', t('inst.mb.joined'), ''],
        rows.map((m) => h('tr', {}, h('td', {}, m.username), h('td', { class: 'muted' }, m.email || ''), h('td', {}, when(m.joined_at)), h('td', {}, btn(t('inst.mb.remove'), { cls: 'small', onclick: () => remove(m) }))))) : h('p', { class: 'muted' }, t('inst.mb.empty')));
    } catch (e) { clear(list).append(errorBox(e, load)); }
  }
  clear(box).append(h('section', { class: 'card inst-add' }, h('h3', {}, t('inst.mb.add')), h('p', { class: 'muted small-text' }, isOpenClass(cls) ? t('inst.mb.hint') : t('inst.mb.archived')), text,
    h('div', { class: 'row' }, btn(t('inst.mb.addBtn'), { cls: 'primary', iconName: 'plus', disabled: !isOpenClass(cls), onclick: add })), result), list);
  return load();
}

/** Settings tab: name, end date, join code and switch, archive, CSV export. `env.reload` re-reads the class. */
export function renderSettings(box, env) {
  const { api, cls, config } = env;
  const platformOff = config.features.class_self_join === false;
  const name = h('input', { type: 'text', value: cls.name, maxlength: '100', required: true });
  const ends = h('input', { type: 'date', value: cls.ends_at ? cls.ends_at.slice(0, 10) : '' });
  const patch = async (body, ok) => { const r = await guard(() => api.instPatchClass(cls.id, body), ok); if (r) env.reload(); return r; };
  const code = h('code', { class: 'inst-code big' }, cls.code);
  const join = h('input', { type: 'checkbox', checked: cls.join_enabled, onchange: (e) => patch({ join_enabled: e.target.checked }) });
  const archive = async () => {
    if (!cls.archived && !(await confirmDialog(t('inst.se.archiveTitle'), t('inst.se.archiveBody'), t('inst.se.archive')))) return;
    patch({ archived: !cls.archived }, t('inst.se.saved'));
  };
  clear(box).append(
    h('section', { class: 'card' }, h('h3', {}, t('inst.se.title')),
      h('form', { class: 'form inst-form', onsubmit: (e) => { e.preventDefault(); patch({ name: name.value, ends_at: ends.value }, t('inst.se.saved')); } },
        h('label', {}, t('inst.se.name'), name), h('label', {}, t('inst.se.ends'), ends), h('div', { class: 'row' }, btn(t('inst.se.save'), { cls: 'primary', type: 'submit' })))),
    h('section', { class: 'card' }, h('h3', {}, t('inst.se.code')), h('div', { class: 'row wrap' }, code, btn(t('inst.se.copy'), { cls: 'small', onclick: async () => { if (await copyText(cls.code)) toast(t('inst.as.pwCopied')); } }),
      btn(t('inst.se.newCode'), { cls: 'small', iconName: 'refresh', onclick: () => patch({ new_code: true }, t('inst.se.saved')) })), h('p', { class: 'muted small-text' }, t('inst.se.codeHint')),
    h('label', { class: 'check' }, join, ' ', t('inst.se.joinOn')), platformOff ? h('div', { class: 'alert warn' }, icon('warn'), t('inst.se.joinOffPlatform')) : null),
    h('section', { class: 'card' }, h('h3', {}, t('inst.se.export')), h('p', { class: 'muted small-text' }, t('inst.se.exportNote')),
      h('a', { class: 'btn', href: api.instExportUrl(cls.id), download: '' }, icon('arrow'), t('inst.se.export'))),
    h('section', { class: 'card danger-zone' }, btn(cls.archived ? t('inst.se.restore') : t('inst.se.archive'), { cls: cls.archived ? '' : 'danger', iconName: cls.archived ? 'undo' : 'stop', onclick: archive }),
      cls.archived ? null : h('p', { class: 'muted small-text' }, t('inst.se.archiveBody'))));
}

/** The instructor's own audit trail. */
export function renderActivity(box, env) {
  const { api } = env;
  async function load() {
    clear(box).append(h('p', { class: 'muted pad' }, t('common.loading')));
    try {
      const rows = await api.instAudit();
      clear(box).append(h('h3', {}, t('inst.au.title')), h('p', { class: 'muted' }, t('inst.au.intro')),
        rows.length ? table([t('inst.au.time'), t('inst.au.action'), t('inst.au.target'), t('inst.au.detail')], rows.map((a) => h('tr', {}, h('td', {}, when(a.ts)), h('td', {}, h('code', {}, a.action)), h('td', {}, a.target), h('td', { class: 'muted' }, a.detail)))) : h('p', { class: 'muted' }, t('inst.au.empty')));
    } catch (e) { clear(box).append(errorBox(e, load)); }
  }
  return load();
}
