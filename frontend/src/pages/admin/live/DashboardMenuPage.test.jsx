// @vitest-environment happy-dom
// Admin -> Setup -> Dashboard menu: the role switch, the same editor with Admin's words, the live preview for computer
// and phone, Save storing the site default, and "Apply to everyone" behind an inline "Are you sure?".
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

const calls = [];
vi.mock('../../../services/http', async (importOriginal) => ({
  ...(await importOriginal()),
  http: vi.fn(async (path, opts = {}) => {
    calls.push([path, opts]);
    if (path === '/api/admin/me-menu/apply-all') return { default: { seeker: null, student: null }, customised: { seeker: 0, student: 1 }, cleared: 2 };
    return { default: { seeker: opts.body?.saved ?? null, student: null }, customised: { seeker: 2, student: 1 } };
  }),
}));

const { DashboardMenuEditor, MenuPreview, ADMIN_COPY } = await import('./DashboardMenuPage');
const { NAV, NAV_GROUPS } = await import('./common');
const { resolveMenu } = await import('../../../lib/meMenu');
const { meGroups } = await import('../../me/MeLayout');

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let root; let host;
beforeEach(() => { calls.length = 0; host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (el) => { await act(async () => { el.dispatchEvent(new MouseEvent('click', { bubbles: true })); }); };
const DATA = { default: { seeker: null, student: null }, customised: { seeker: 2, student: 1 } };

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
  });

  it('the preview follows the editor; Save stores the default (null when it is Nm7’s original)', async () => {
    act(() => root.render(createElement(DashboardMenuEditor, { data: DATA })));
    await click($('mm-hide-covers'));
    expect($('dm-preview-computer').textContent).not.toContain('Cover letters');
    expect($('dm-dirty')).not.toBeNull();
    expect($('dm-apply-all').disabled).toBe(true); // save first
    await click($('menu-done'));
    const [path, opts] = calls.at(-1);
    expect(path).toBe('/api/admin/me-menu');
    expect(opts.method).toBe('PUT');
    expect(opts.body.role).toBe('seeker');
    expect(opts.body.saved.hidden).toEqual(['covers']);
    expect($('dm-dirty')).toBeNull();
    expect($('dm-status').textContent).toContain('get your saved default menu');
    // Reset to Nm7 original, then Save: the default goes back to none
    await click($('menu-reset'));
    await click($('menu-reset-yes'));
    await click($('menu-done'));
    expect(calls.at(-1)[1].body).toEqual({ role: 'seeker', saved: null });
  });

  it('switching role with unsaved changes asks first; Apply to everyone asks "Are you sure?"', async () => {
    act(() => root.render(createElement(DashboardMenuEditor, { data: DATA })));
    await click($('mm-hide-covers'));
    await click($('dm-role-student'));
    expect($('dm-role-ask').textContent).toContain('Are you sure?');
    await click($('dm-role-ask').querySelector('button'));
    expect($('dm-role-student').getAttribute('aria-checked')).toBe('true');
    expect($('mm-hidden-covers')).toBeNull(); // the change was thrown away
    expect(host.querySelector('[data-mm-group="Learning"]')).not.toBeNull();
    await click($('dm-apply-all'));
    expect($('dm-apply-ask').textContent).toContain('Are you sure? This clears the saved menus of 1 students');
    expect(calls).toHaveLength(0);
    await click($('dm-apply-yes'));
    expect(calls.at(-1)).toEqual(['/api/admin/me-menu/apply-all', { method: 'POST', body: { role: 'student', confirm: true } }]);
  });

  it('the phone preview shows the bottom bar and the More sheet', () => {
    const menu = resolveMenu(meGroups(true), null, { defaultTabs: ['home', 'orders', 'resumes', 'jobs'] });
    act(() => root.render(createElement(MenuPreview, { menu })));
    expect([...$('dm-preview-tabs').querySelectorAll('li')].map((l) => l.textContent)).toEqual(['Home', 'Orders', 'Resumes', 'Jobs', 'More']);
    expect($('dm-preview-phone').textContent).not.toContain('My orders'); // in the bar, not in the sheet
  });
});
