// Public landing page for people who are not signed in: Get Started (sign in or register at the identity provider) or ask for a
// password reset. The language choice is kept in this browser and passed on to the login page.
import { h, clear, btn, icon } from './dom.js';
import { t, LOCALES, getLang, setLang } from './i18n.js';
import { createApi } from './api.js';
import { friendlyError } from './state.js';

const api = createApi({ onUnauthenticated: () => {} });
const root = document.getElementById('welcome');

function forgotForm() {
  const who = h('input', { required: true, autocomplete: 'username', 'aria-label': t('welcome.userOrEmail'), placeholder: t('welcome.userOrEmail') });
  const note = h('input', { maxlength: '500', 'aria-label': t('welcome.note'), placeholder: t('welcome.note') });
  const out = h('div', { role: 'status' });
  const form = h('form', { class: 'form', onsubmit: async (e) => {
    e.preventDefault(); clear(out);
    try { await api.forgotPassword(who.value, note.value); clear(form).append(h('div', { class: 'alert' }, icon('check'), t('welcome.sent'))); }
    catch (ex) { out.append(h('div', { class: 'alert error' }, friendlyError(ex))); }
  } }, h('p', { class: 'muted small-text' }, t('welcome.forgotNote')), who, note, out, btn(t('welcome.send'), { cls: 'primary', type: 'submit' }));
  return form;
}

const globe = '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.3 3 14.7 0 18M12 3c-3 3.3-3 14.7 0 18"/>';
const globeIcon = icon('plus'); globeIcon.innerHTML = globe;
const lang = h('label', { class: 'langpick' }, globeIcon, h('select', { 'aria-label': t('common.language'), onchange: (e) => setLang(e.target.value) },
  Object.entries(LOCALES).map(([k, v]) => h('option', { value: k, selected: k === getLang() }, v))));
const forgot = h('details', { class: 'forgot', id: 'forgot' }, h('summary', {}, t('welcome.forgot')), forgotForm());
if (location.hash === '#forgot') forgot.open = true;

clear(root).append(
  h('div', { class: 'langcorner' }, lang),
  h('div', { class: 'welcome-card' },
    h('div', { class: 'row welcome-brand' }, h('img', { class: 'brand-logo', src: 'kubearena-icon.svg', alt: '' }),
      h('div', {}, h('strong', { class: 'brand-name' }, 'Kube', h('span', { class: 'brand-accent' }, 'Arena')), h('div', { class: 'brand-lab' }, 'CNLab'))),
    h('h1', {}, t('welcome.title')), h('p', { class: 'lead' }, t('welcome.lead')),
    h('a', { class: 'btn primary big', href: `/auth/login?lang=${getLang()}` }, icon('arrow'), t('welcome.cta')),
    h('p', { class: 'welcome-features' }, t('welcome.features')), forgot));
document.body.append(h('footer', { class: 'welcome-foot' }, h('span', {}, t('shell.designed'), ' ', h('strong', {}, 'CNLab'), ' · KubeArena'), h('span', { class: 'muted' }, t('shell.tagline'))));
