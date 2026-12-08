// @vitest-environment happy-dom
// Admin > Users (PR U1): the list (search, filters, columns), tabs per role, the phone Show dialog, action reason
// dialogs, the nm7 ID copy button, and the rename from Customers with the old address still working. Made-up people.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes, useLocation, useParams } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import Nm7Id from '../../../components/Nm7Id';
import { ROLES, USER_TABS, userTabs } from '../roles';
import { NAV, NAV_GROUPS } from './common';
import { ActionsPanel, ActivityTab, OldCustomersRedirect, PhoneField, UserHeader, UsersFilters, UsersTable, oldCustomersTarget, tabsFor, usersPath } from './UserPages';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let root; let host;
beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); document.body.innerHTML = ''; });

const render = (el) => act(() => root.render(el));
const flush = () => act(async () => { await Promise.resolve(); await Promise.resolve(); });
function type(el, text) {
  const set = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value').set;
  act(() => { set.call(el, text); el.dispatchEvent(new Event('input', { bubbles: true })); });
}
const click = (el) => act(() => { el.dispatchEvent(new MouseEvent('click', { bubbles: true })); });
const button = (text) => [...document.body.querySelectorAll('button')].find((b) => b.textContent.trim() === text);

const person = (over = {}) => ({ id: 'u1', nm7Id: 'NM7-26-001234', name: 'Asha Test', email: 'asha.test@example.com', joined: 1764547200000, lastActive: null, college: 'Test College of Engineering', plan: 'pass', points: 120, orders: 2, status: 'active', match: null, ...over });

describe('Admin > Users: list, search and filters', () => {
  it('builds the list request from the search box and filters', () => {
    expect(usersPath()).toBe('/api/admin/users?limit=100');
    expect(usersPath({ q: ' nm7-26-001234 ', plan: 'pass', joined: '30', college: 'org1', activity: 'inactive30' }))
      .toBe('/api/admin/users?limit=100&q=nm7-26-001234&plan=pass&joined=30&college=org1&activity=inactive30');
  });
  it('shows every column, the nm7 ID and which college a roll number belongs to', () => {
    const html = renderToStaticMarkup(createElement(MemoryRouter, null, createElement(UsersTable, { items: [person({ match: { roll: '26CSE014', college: 'Test College of Engineering' } }), person({ id: 'u2', status: 'paused', plan: 'free', nm7Id: null })], onOpen: () => {} })));
    for (const col of ['Name', 'Joined', 'Last active', 'College', 'Plan', 'Points', 'Orders', 'Status']) expect(html).toContain(`>${col}</th>`);
    expect(html).toContain('NM7-26-001234');
    expect(html).toContain('Roll 26CSE014 · Test College of Engineering');
    expect(html).toContain('Annual pass');
    expect(html).toContain('Paused');
    expect(html.match(/data-testid="user-row"/g)).toHaveLength(2);
  });
  it('has the plan, joined, college and activity filters', () => {
    const html = renderToStaticMarkup(createElement(UsersFilters, { f: { plan: '', joined: '', college: '', activity: '' }, setF: () => {}, colleges: [{ id: 'org1', name: 'Test College of Engineering' }] }));
    for (const t of ['Any plan', 'Annual pass', 'Joined in 7 days', 'Test College of Engineering', 'Active in 7 days', 'Inactive 30+ days']) expect(html).toContain(t);
  });
});

describe('Admin > Users: tabs per role', () => {
  it('matches the server table: Support sees Overview, Orders and money, Support', () => {
    expect(userTabs('support')).toEqual(['overview', 'money', 'support']);
    expect(userTabs('owner')).toHaveLength(9);
    for (const r of ['ops', 'finance', 'quality', undefined]) expect(userTabs(r)).toEqual([]);
    for (const r of Object.keys(USER_TABS)) expect(ROLES[r].can).toContain('customers');
  });
  it('shows only the tabs the server allowed, in order', () => {
    expect(tabsFor(['support', 'overview', 'money'])).toEqual([['overview', 'Overview'], ['money', 'Orders and money'], ['support', 'Support']]);
    expect(tabsFor([])).toEqual([]);
  });
  it('shows team actions in the activity timeline apart from the person’s own', () => {
    const html = renderToStaticMarkup(createElement(ActivityTab, { d: { items: [{ at: 1, what: 'user.pause', byTeam: true, by: 'Support Test', reason: 'Spam reports' }, { at: 2, what: 'auth.login', byTeam: false }] } }));
    expect(html).toContain('data-testid="activity-team"');
    expect(html).toContain('Support Test: Spam reports');
    expect(html).toContain('border-left:3px solid var(--warning)');
  });
});

describe('Admin > Users: the phone Show dialog', () => {
  it('asks for a reason, then shows the number from the server', async () => {
    const onShow = vi.fn(async () => '+919876543421');
    render(createElement(PhoneField, { masked: '+91 ••••• ••421', hasPhone: true, onShow }));
    expect(host.textContent).toContain('+91 ••••• ••421');
    click(button('Show'));
    const dlg = document.body.querySelector('[data-testid="reason-dialog"]');
    expect(dlg).toBeTruthy();
    const submit = button('Show number');
    expect(submit.disabled).toBe(true);
    type(document.body.querySelector('#rd-reason'), 'abc');
    expect(button('Show number').disabled).toBe(true); // at least 5 letters
    type(document.body.querySelector('#rd-reason'), 'Ticket T-1041 callback');
    expect(button('Show number').disabled).toBe(false);
    await act(async () => { button('Show number').form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); });
    await flush();
    expect(onShow).toHaveBeenCalledWith('Ticket T-1041 callback');
    expect(host.textContent).toContain('+919876543421');
    expect(document.body.querySelector('[data-testid="reason-dialog"]')).toBeNull();
  });
  it('says when there is no phone number', () => {
    expect(renderToStaticMarkup(createElement(PhoneField, { masked: '', hasPhone: false, onShow: () => {} }))).toContain('No phone number');
  });
});

describe('Admin > Users: action reason dialogs', () => {
  it('every action asks for a reason before it runs', async () => {
    const onRun = vi.fn(async () => {});
    render(createElement(ActionsPanel, { actions: ['pause', 'unpause', 'sign_out', 'export', 'delete'], status: 'active', onRun }));
    expect(button('Unpause account')).toBeUndefined(); // only for a paused account
    click(button('Pause account'));
    const go = () => [...document.body.querySelectorAll('[data-testid="reason-dialog"] button[type="submit"]')][0];
    expect(go().disabled).toBe(true);
    type(document.body.querySelector('#rd-reason'), 'Reported for spam');
    await act(async () => { go().form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); });
    await flush();
    expect(onRun).toHaveBeenCalledWith('pause', { reason: 'Reported for spam' });
  });
  it('a ticket needs what it is about too', async () => {
    const onRun = vi.fn(async () => {});
    render(createElement(ActionsPanel, { actions: ['open_ticket'], status: 'active', onRun }));
    click(button('Open a support ticket'));
    type(document.body.querySelector('#rd-reason'), 'Phone call today');
    const go = () => document.body.querySelector('[data-testid="reason-dialog"] button[type="submit"]');
    expect(go().disabled).toBe(true);
    type(document.body.querySelector('#ot-text'), 'Cannot download the resume');
    expect(go().disabled).toBe(false);
    await act(async () => { go().form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); });
    await flush();
    expect(onRun).toHaveBeenCalledWith('open_ticket', { reason: 'Phone call today', topic: 'Account', text: 'Cannot download the resume' });
  });
  it('shows nothing when the role has no actions', () => {
    expect(renderToStaticMarkup(createElement(ActionsPanel, { actions: [], status: 'active', onRun: () => {} }))).toBe('');
  });
});

describe('the nm7 ID copy button', () => {
  it('copies the ID and says so', async () => {
    const writeText = vi.fn(async () => {});
    Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true });
    render(createElement(Nm7Id, { id: 'NM7-26-001234', label: 'nm7 ID' }));
    expect(host.textContent).toContain('NM7-26-001234');
    await act(async () => { host.querySelector('button').dispatchEvent(new MouseEvent('click', { bubbles: true })); });
    await flush();
    expect(writeText).toHaveBeenCalledWith('NM7-26-001234');
    expect(host.textContent).toContain('Copied');
  });
  it('renders nothing without an ID, and sits at the top of the user page', () => {
    expect(renderToStaticMarkup(createElement(Nm7Id, { id: null }))).toBe('');
    const html = renderToStaticMarkup(createElement(UserHeader, { h: { name: 'Asha Test', email: 'asha.test@example.com', status: 'active', roles: ['student'], nm7Id: 'NM7-26-001234' } }));
    expect(html).toContain('NM7-26-001234');
    expect(html).toContain('Copy');
  });
});

describe('Customers is now Users; the old address still works', () => {
  it('the menu says Users at /admin/users, in People', () => {
    const item = NAV.find(([, to]) => to === '/admin/users');
    expect(item[0]).toBe('customers');
    expect(item[2]).toBe('Users');
    expect(NAV.some(([, to]) => to === '/admin/customers')).toBe(false);
    expect(NAV_GROUPS.find(([g]) => g === 'People')[1]).toContain('/admin/users');
  });
  it('maps old links', () => {
    expect(oldCustomersTarget('?id=u1')).toBe('/admin/users/u1');
    expect(oldCustomersTarget('?tab=tickets')).toBe('/admin/users?tab=tickets');
    expect(oldCustomersTarget('')).toBe('/admin/users');
  });
  it('redirects /admin/customers in the app', () => {
    function Where() { const { id } = useParams(); const { pathname, search } = useLocation(); return createElement('p', { id: 'where' }, `${pathname}${search}|${id || ''}`); }
    const app = (url) => createElement(MemoryRouter, { initialEntries: [url] }, createElement(Routes, null,
      createElement(Route, { path: '/admin/customers', element: createElement(OldCustomersRedirect) }),
      createElement(Route, { path: '/admin/users', element: createElement(Where) }),
      createElement(Route, { path: '/admin/users/:id', element: createElement(Where) })));
    render(app('/admin/customers?id=u1'));
    expect(host.querySelector('#where').textContent).toBe('/admin/users/u1|u1');
    act(() => root.unmount()); root = createRoot(host);
    render(app('/admin/customers?tab=tickets'));
    expect(host.querySelector('#where').textContent).toBe('/admin/users?tab=tickets|');
  });
});
