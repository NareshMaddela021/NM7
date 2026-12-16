// @vitest-environment happy-dom
// Admin -> Setup -> Dashboard menu: the role switch, the same editor with Admin's words, the live preview for computer
// and phone, Save storing the site default after the Owner's two-step code, "Apply to everyone" behind an inline
// "Are you sure?" with the code, Undo last save, Copy from the other role, Preview as student, and Admin's names,
// sections and items showing in the preview (outside links with the external-link icon).
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const calls = [];
vi.mock('../../../services/http', async (importOriginal) => ({
  ...(await importOriginal()),
  http: vi.fn(async (path, opts = {}) => {
    calls.push([path, opts]);
    if (path === '/api/admin/me-menu/apply-all') return { default: { seeker: null, student: null }, customised: { seeker: 0, student: 1 }, cleared: 2 };
    if (path === '/api/admin/me-menu/undo') return { default: { seeker: null, student: null }, customised: { seeker: 2, student: 1 }, undo: { seeker: null, student: null } };
    return { default: { seeker: opts.body?.saved ?? null, student: null }, customised: { seeker: 2, student: 1 } };
  }),
}));

const { DashboardMenuEditor, MenuPreview, ADMIN_COPY } = await import('./DashboardMenuPage');
const { NAV, NAV_GROUPS } = await import('./common');
const { mergeMenu, resolveMenu } = await import('../../../lib/meMenu');
const { meGroups } = await import('../../me/MeLayout');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let root; let host;
beforeEach(() => { calls.length = 0; host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); document.body.innerHTML = ''; });
const $ = (id) => document.querySelector(`[data-testid="${id}"]`);
const click = async (el) => { await act(async () => { el.dispatchEvent(new MouseEvent('click', { bubbles: true })); }); };
const type = async (el, v) => {
  await act(async () => {
    Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value').set.call(el, v);
    el.dispatchEvent(new Event(el.tagName === 'SELECT' ? 'change' : 'input', { bubbles: true }));
  });
};
const code = async () => { await type($('dm-code'), '123456'); await click($('dm-code-yes')); };
const DATA = { default: { seeker: null, student: null }, customised: { seeker: 2, student: 1 }, today: '2026-12-08' };
const OPTS = { defaultTabs: ['home', 'orders', 'resumes', 'jobs'] };

describe('Admin > Setup > Dashboard menu', () => {
  it('sits in the Setup group', () => {
    expect(NAV.find((n) => n[1] === '/admin/dashboard-menu')[2]).toBe('Dashboard menu');
    expect(NAV_GROUPS.find(([g]) => g === 'Setup')[1]).toContain('/admin/dashboard-menu');
  });

  it('shows the role switch, the editor with Admin words, and the live preview', () => {
    act(() => root.render(createElement(DashboardMenuEditor, { data: DATA })));
    expect([...$('dm-roles').querySelectorAll('[role="radio"]')].map((b) => [b.textContent, b.getAttribute('aria-checked')])).toEqual([['Job seekers', 'true'], ['Students', 'false']]);
    expect(host.querySelector('.mm h2').textContent).toBe(ADMIN_COPY.heading);
    expect([...host.querySelectorAll('.mm-actions button')].map((b) => b.textContent)).toEqual(['Save', 'Undo', 'Reset to Nm7 original', 'Discard changes']);
    expect($('dm-preview-computer').textContent).toContain('Resume tools');
    expect($('dm-preview-tabs').textContent).toContain('More');
    expect($('dm-status').textContent).toContain('Nm7’s original menu');
    expect($('dm-custom').textContent).toContain('2 of your job seekers have their own menu');
    expect($('dm-copy').disabled).toBe(true); // Students have no saved default to copy
    expect($('dm-undo')).toBeNull(); // nothing saved yet
  });

  it('PR J: “Move to section” moves an nm7 item between Jobs (Manual apply) and Jobs automation, and the preview follows', async () => {
    act(() => root.render(createElement(DashboardMenuEditor, { data: DATA })));
    expect($('mm-to-hire').textContent).toBe('Move to section');
    await click($('mm-to-hire'));
    await click($('mm-to-hire-Jobs-automation'));
    const groups = [...$('dm-preview-computer').querySelectorAll('.dm-group')].map((g) => g.textContent);
    const auto = groups.find((g) => g.startsWith('Jobs automation'));
    expect(auto.endsWith('Ready to join')).toBe(true);
    expect(groups.find((g) => g.startsWith('Jobs') && !g.startsWith('Jobs automation'))).not.toContain('Ready to join'); // PR D1: Manual apply is shown as Jobs
    await click($('menu-done'));
    await code();
    const put = calls.find(([, o]) => o?.method === 'PUT');
    expect(put[1].body.saved.groups.find(([g]) => g === 'Jobs automation')[1].at(-1)).toBe('hire');
  });

  it('the preview follows the editor; Save asks for the two-step code, then stores the default (null when it is Nm7’s original)', async () => {
    act(() => root.render(createElement(DashboardMenuEditor, { data: DATA })));
    await click($('mm-off-covers'));
    expect($('dm-preview-computer').textContent).not.toContain('Cover letters');
    expect($('dm-dirty')).not.toBeNull();
    expect($('dm-apply-all').disabled).toBe(true); // save first
    await click($('menu-done'));
    expect(calls).toHaveLength(0); // not without the code
    expect($('dm-code-yes').disabled).toBe(true);
    await code();
    const [path, opts] = calls.at(-1);
    expect(path).toBe('/api/admin/me-menu');
    expect(opts.method).toBe('PUT');
    expect(opts.body.role).toBe('seeker');
    expect(opts.body.code).toBe('123456');
    expect(opts.body.saved.hidden).toEqual(['covers']);
    expect($('dm-dirty')).toBeNull();
    expect($('dm-code-ask')).toBeNull();
    expect($('dm-status').textContent).toContain('get your saved default menu');
    // Reset to Nm7 original, then Save: the default goes back to none
    await click($('menu-reset'));
    await click($('menu-reset-yes'));
    await click($('menu-done'));
    await code();
    expect(calls.at(-1)[1].body).toEqual({ role: 'seeker', saved: null, code: '123456' });
  });

  it('switching role with unsaved changes asks first; Apply to everyone asks "Are you sure?" and the code', async () => {
    act(() => root.render(createElement(DashboardMenuEditor, { data: DATA })));
    await click($('mm-off-covers'));
    await click($('dm-role-student'));
    expect($('dm-role-ask').textContent).toContain('Are you sure?');
    await click($('dm-role-ask').querySelector('button'));
    expect($('dm-role-student').getAttribute('aria-checked')).toBe('true');
    expect($('mm-off-covers').getAttribute('aria-checked')).toBe('true'); // the change was thrown away
    expect(host.querySelector('[data-mm-group="Learning"]')).not.toBeNull();
    await click($('dm-apply-all'));
    expect($('dm-apply-ask').textContent).toContain('Are you sure? This clears the saved menus of 1 students');
    expect(calls).toHaveLength(0);
    await code();
    expect(calls.at(-1)).toEqual(['/api/admin/me-menu/apply-all', { method: 'POST', body: { role: 'student', confirm: true, code: '123456' } }]);
  });

  it('the phone preview shows the bottom bar and the More sheet', () => {
    const menu = resolveMenu(meGroups(true), null, OPTS);
    act(() => root.render(createElement(MenuPreview, { menu })));
    expect([...$('dm-preview-tabs').querySelectorAll('li')].map((l) => l.textContent)).toEqual(['Home', 'Orders', 'Resumes', 'Applications', 'More']);
    expect($('dm-preview-phone').textContent).not.toContain('Payments & orders'); // in the bar, not in the sheet
  });

  it('the live preview shows renames (also in the phone bar), new sections and items, outside links with the icon, and New until its end date', () => {
    const admin = {
      names: { resumes: 'CV studio', practice: 'Practice zone' },
      groupNames: { 'Manual apply': 'Work' },
      sections: [{ id: 's_tests1', name: 'Tests &amp; more' }],
      items: [
        { key: 'x_mock01', name: 'Mock tests', icon: 'book', to: '/me/practice/mock', external: false, section: 's_tests1' },
        { key: 'x_gov001', name: 'Govt jobs', icon: 'globe', to: 'https://example.org/jobs', external: true, section: 'Manual apply' },
      ],
      newUntil: { x_mock01: '2026-12-31', practice: '2026-12-01' },
    };
    const menu = mergeMenu(meGroups(false), null, admin, OPTS);
    act(() => root.render(createElement(MenuPreview, { menu, today: '2026-12-08' })));
    const pc = $('dm-preview-computer');
    expect(pc.textContent).toContain('Work');
    expect(pc.textContent).not.toContain('Manual apply');
    expect(pc.textContent).toContain('Tests & more'); // stored escaped, shown as text
    expect($('dm-item-practice').textContent).toBe('Practice zone'); // its New tag ended on 1 December
    expect($('dm-item-x_mock01').textContent).toBe('Mock testsNew');
    expect($('dm-item-x_gov001').querySelector('svg[aria-label="Opens another website"]')).not.toBeNull();
    expect([...$('dm-preview-tabs').querySelectorAll('li')].map((l) => l.textContent)).toEqual(['Home', 'Orders', 'CV studio', 'Applications', 'More']);
  });

  it('Preview as student shows what a student sees; Copy from the other role fills the editor', async () => {
    const student = { names: { learn: 'My paths' }, hidden: ['covers'], groups: [], tabs: ['home', 'learn'] };
    act(() => root.render(createElement(DashboardMenuEditor, { data: { ...DATA, default: { seeker: null, student } } })));
    await click($('dm-preview-as'));
    expect(document.querySelector('[role="dialog"]').textContent).toContain('Preview as job seeker');
    await click($('dm-role-student'));
    await click($('dm-copy')); // Students -> nothing to copy from Job seekers
    expect($('dm-copy').disabled).toBe(true);
    await click($('dm-role-seeker'));
    await click($('dm-copy'));
    expect($('dm-preview-computer').textContent).toContain('My paths');
    expect($('dm-dirty')).not.toBeNull(); // copied, not saved
    await click($('dm-role-student'));
    await click($('dm-role-ask').querySelector('button'));
    await click($('dm-preview-as'));
    const dlg = $('dm-person');
    expect(dlg.textContent).toContain('My paths');
    expect(dlg.textContent).not.toContain('Cover letters');
    expect(document.querySelector('[role="dialog"]').textContent).toContain('Preview as student');
  });

  it('PR MS: section and item On/Off switches; an Off section greys and locks its items; the preview follows at once', async () => {
    act(() => root.render(createElement(DashboardMenuEditor, { data: DATA })));
    // Overview is always on; More holds Profile & settings and Help, so it stays on; those items have no Off
    expect($('mg-off-Overview').disabled).toBe(true);
    expect($('mg-start-Overview')).toBeNull();
    expect($('mg-off-More').disabled).toBe(true);
    expect($('mg-locked-More')).not.toBeNull();
    expect($('mm-off-settings').disabled).toBe(true);
    expect($('mm-off-home').disabled).toBe(true);
    expect($('mm-hide-covers')).toBeNull(); // the switch replaces Hide / Show
    // an item Off: it stays in its place, greyed, and leaves the preview (no Hidden list)
    await click($('mm-off-covers'));
    expect($('mm-off-covers').getAttribute('aria-checked')).toBe('false');
    expect($('mm-covers').hasAttribute('data-off')).toBe(true);
    expect($('mm-hidden')).toBeNull();
    expect($('dm-preview').textContent).not.toContain('Cover letters');
    // a section Off: its items greyed and locked, the section gone from the preview and its items from the bar
    await click($('mg-off-Resume-tools'));
    expect($('mg-off-Resume-tools').getAttribute('aria-checked')).toBe('false');
    expect($('mm-off-resumes').disabled).toBe(true);
    expect($('mm-resumes').hasAttribute('data-off')).toBe(true);
    expect($('dm-preview-computer').textContent).not.toContain('Resume tools');
    expect([...$('dm-preview-tabs').querySelectorAll('li')].map((l) => l.textContent)).toEqual(['Home', 'Orders', 'Applications', 'More']);
    // Undo steps back one change at a time
    await click($('menu-undo'));
    expect($('mg-off-Resume-tools').getAttribute('aria-checked')).toBe('true');
    await click($('mg-off-Learning'));
    await click($('menu-done'));
    await code();
    const saved = calls.at(-1)[1].body.saved;
    expect(saved.offGroups).toEqual(['Learning']);
    expect(saved.hidden).toEqual(['covers']);
  });

  it('PR MS: Starts open / Starts closed per section, shown in the preview and saved', async () => {
    act(() => root.render(createElement(DashboardMenuEditor, { data: DATA })));
    expect($('mg-start-More').value).toBe('closed'); // nm7's default
    expect($('mg-start-Learning').value).toBe('open');
    expect($('dm-group-More').textContent).toContain('(starts closed)');
    expect($('dm-group-More').querySelector('ul')).toBeNull();
    await type($('mg-start-Learning'), 'closed');
    await type($('mg-start-More'), 'open');
    expect($('dm-group-Learning').textContent).toContain('(starts closed)');
    expect($('dm-group-More').querySelector('ul')).not.toBeNull();
    expect($('dm-group-Learning').querySelector('svg.dm-arrow')).not.toBeNull();
    await click($('menu-done'));
    await code();
    expect(calls.at(-1)[1].body.saved.closed).toEqual(['Learning']);
  });

  it('PR MS: Students have their own settings', async () => {
    const data = { ...DATA, default: { seeker: { groups: [], hidden: [], tabs: [], offGroups: ['Learning'] }, student: null } };
    act(() => root.render(createElement(DashboardMenuEditor, { data })));
    expect($('mg-off-Learning').getAttribute('aria-checked')).toBe('false');
    await click($('dm-role-student'));
    expect($('mg-off-Learning').getAttribute('aria-checked')).toBe('true');
  });

  it('Undo last save shows for 7 days after a save and asks for the code', async () => {
    const at = '2026-12-05T10:00:00Z';
    const data = { ...DATA, default: { seeker: { hidden: ['covers'], groups: [], tabs: [] }, student: null }, undo: { seeker: { at }, student: null } };
    act(() => root.render(createElement(DashboardMenuEditor, { data, now: new Date('2026-12-08T10:00:00Z') })));
    await click($('dm-undo'));
    await code();
    expect(calls.at(-1)).toEqual(['/api/admin/me-menu/undo', { method: 'POST', body: { role: 'seeker', code: '123456' } }]);
    expect($('dm-undo')).toBeNull();
    act(() => root.render(createElement('div')));
    act(() => root.render(createElement(DashboardMenuEditor, { data, now: new Date('2026-12-13T10:00:01Z') })));
    expect($('dm-undo')).toBeNull(); // more than 7 days later
  });
});
