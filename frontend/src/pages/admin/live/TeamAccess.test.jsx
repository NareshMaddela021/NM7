// @vitest-environment happy-dom
// Team and access (PR U2): the Make team member steps, the Team and access page actions, the user page badge, the
// roles table (Custom ticks) and the invite page. The server enforces every rule; these check the screens. Made-up
// people only.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { AdminInvite, INVITE_KEY, forgetInvite, inviteToken } from '../../auth/AdminInvite';
import { CUSTOM_SECTIONS, ROLES, adminCan, roleText, sectionsOf, userTabs } from '../roles';
import { NAV } from './common';
import { ChangeRoleDialog, MakeTeamMember, TeamBadge, TeamTable, choiceIssue, tomorrowIst, untilText } from './TeamAccess';
import { TeamPanel, UserHeader } from './UserPages';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let root; let host;
beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); document.body.innerHTML = ''; });

const render = (el) => act(() => root.render(el));
const flush = () => act(async () => { await Promise.resolve(); await Promise.resolve(); await Promise.resolve(); });
function type(el, text) {
  const set = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value').set;
  act(() => { set.call(el, text); el.dispatchEvent(new Event('input', { bubbles: true })); });
}
function pick(el, value) {
  const set = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el), 'value').set;
  act(() => { set.call(el, value); el.dispatchEvent(new Event('change', { bubbles: true })); });
}
const click = (el) => act(() => { el.dispatchEvent(new MouseEvent('click', { bubbles: true })); });
const button = (text) => [...document.body.querySelectorAll('button')].find((b) => b.textContent.trim() === text);
const submit = (el) => act(async () => { el.form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); });
const $ = (sel) => document.body.querySelector(sel);

const person = { id: 'u1', name: 'Asha Test', email: 'asha.test@example.com' };
const member = (over = {}) => ({ id: 'a1', name: 'Asha Test', email: 'asha.test@example.com', role: 'support', roleLabel: 'Support', sections: [], status: 'active', twoStep: true, disabled: false, accessUntil: null, lastLogin: null, addedBy: 'Owner Test', addedAt: 1764547200000, inviteExpiresAt: null, nm7Id: 'NM7-26-001234', ...over });

describe('roles: the new roles and Custom ticks', () => {
  it('has the new roles with their labels, and Custom opens only its ticks', () => {
    expect(['jobs_companies', 'colleges', 'content', 'practice', 'custom'].map((r) => ROLES[r].label)).toEqual(['Jobs and companies', 'Colleges', 'Content', 'Practice', 'Custom']);
    expect(sectionsOf('custom', ['jobs', 'team', 'nope'])).toEqual(['jobs']); // never Team and access
    expect(sectionsOf('ops', ['payments'])).toEqual(ROLES.ops.can);
    expect(adminCan({ adminRole: 'custom', adminSections: ['seo'] })).toEqual(['seo']);
    expect(CUSTOM_SECTIONS).not.toContain('team');
    expect(userTabs('custom', ['customers'])).toEqual(userTabs('support'));
    expect(userTabs('jobs_companies')).toEqual([]);
    expect(roleText('custom', ['jobs'])).toBe('Custom (Jobs)');
    expect(roleText('content')).toBe('Content');
  });
  it('the menu says Team and access', () => {
    expect(NAV.find(([, to]) => to === '/admin/team')[2]).toBe('Team and access');
  });
  it('checks a choice like the server', () => {
    expect(choiceIssue({ role: 'custom', sections: [] })).toBe('Tick at least one section.');
    expect(choiceIssue({ role: 'owner', sections: [], accessUntil: '2027-01-01' })).toBe('Owners have no end date.');
    expect(choiceIssue({ role: 'support', sections: [], accessUntil: '2027-01-01' })).toBe('');
    expect(untilText('2026-12-20')).toBe('20 Dec 2026');
    expect(untilText(null)).toBe('No end date');
    expect(tomorrowIst(Date.UTC(2026, 11, 8, 20, 0))).toBe('2026-12-10'); // 01:30 IST on the 9th: tomorrow is the 10th
  });
});

describe('Make team member: the three steps', () => {
  it('role and date, then the Owner code, then the emailed invite', async () => {
    const send = vi.fn(async () => ({ inviteExpiresAt: 1765372800000, member: {} }));
    const onDone = vi.fn();
    render(createElement(MakeTeamMember, { person, onClose: () => {}, onDone, send }));
    expect($('[data-testid="make-team-member"]').textContent).toContain('Step 1 of 3');
    pick($('#mtm-role'), 'custom');
    expect(button('Next').disabled).toBe(true); // Custom needs a tick
    const ticks = [...document.body.querySelectorAll('[data-testid="custom-ticks"] input')];
    expect(ticks).toHaveLength(CUSTOM_SECTIONS.length);
    click(ticks[CUSTOM_SECTIONS.indexOf('jobs')]);
    expect(button('Next').disabled).toBe(false);
    pick($('#mtm-until'), '2027-03-31');
    await submit(button('Next'));
    expect($('[data-testid="make-team-member"]').textContent).toContain('Step 2 of 3');
    expect($('[data-testid="make-team-member"]').textContent).toContain('31 Mar 2027');
    expect(button('Send invite').disabled).toBe(true);
    type($('#mtm-code'), '12a34');
    expect($('#mtm-code').value).toBe('1234');
    type($('#mtm-code'), '123456');
    expect(button('Send invite').disabled).toBe(false);
    await submit(button('Send invite'));
    await flush();
    expect(send).toHaveBeenCalledWith({ userId: 'u1', role: 'custom', sections: ['jobs'], accessUntil: '2027-03-31', code: '123456' });
    expect(onDone).toHaveBeenCalled();
    const text = $('[data-testid="make-team-member"]').textContent;
    expect(text).toContain('Step 3 of 3');
    expect(text).toContain('Invite emailed to asha.test@example.com');
    expect(text).toContain('48 hours');
  });
  it('a wrong Owner code stays on step 2 with the message', async () => {
    const send = vi.fn(async () => { throw new Error('That code is wrong. Enter the 6-digit code from your own authenticator app.'); });
    render(createElement(MakeTeamMember, { person, onClose: () => {}, send }));
    await submit(button('Next'));
    type($('#mtm-code'), '000000');
    await submit(button('Send invite'));
    await flush();
    expect($('[role="alert"]').textContent).toContain('That code is wrong');
    expect($('#mtm-code').value).toBe('');
    expect($('[data-testid="make-team-member"]').textContent).toContain('Step 2 of 3');
  });
  it('an Owner gets no end date', () => {
    render(createElement(MakeTeamMember, { person, onClose: () => {}, send: vi.fn() }));
    pick($('#mtm-role'), 'owner');
    expect($('#mtm-until').disabled).toBe(true);
  });
  it('only Owners see the button on the user page; members already on the team don’t', () => {
    const page = (over) => renderToStaticMarkup(createElement(TeamPanel, { p: { id: 'u1', name: 'Asha Test', email: 'a@example.com', canMakeTeamMember: true, teamMember: null, ...over }, onDone: () => {} }));
    expect(page({})).toContain('Make team member');
    expect(page({ canMakeTeamMember: false })).toBe('');
    expect(page({ teamMember: { status: 'active' } })).toBe('');
    expect(page({ teamMember: { status: 'invited' } })).toContain('Send a new invite');
  });
});

describe('the user page badge', () => {
  it('shows Team member, role, added by and date', () => {
    const html = renderToStaticMarkup(createElement(TeamBadge, { m: { role: 'support', roleLabel: 'Support', addedBy: 'Owner Test', addedAt: Date.UTC(2026, 11, 1), status: 'active' } }));
    expect(html).toContain('Team member');
    expect(html).toContain('Support');
    expect(html).toContain('Added by Owner Test');
    expect(html).toContain('2026');
    expect(renderToStaticMarkup(createElement(TeamBadge, { m: { roleLabel: 'Content', status: 'invited', addedAt: 1 } }))).toContain('Invite sent');
    expect(renderToStaticMarkup(createElement(TeamBadge, { m: null }))).toBe('');
  });
  it('sits in the user page header', () => {
    const html = renderToStaticMarkup(createElement(UserHeader, { h: { name: 'Asha Test', email: 'asha.test@example.com', status: 'active', roles: [], nm7Id: null, teamMember: { roleLabel: 'Practice', addedBy: 'Owner Test', addedAt: 1, status: 'active' } } }));
    expect(html).toContain('data-testid="team-badge"');
    expect(html).toContain('Practice');
  });
});

describe('Team and access: the table and its actions', () => {
  it('shows role, two-step status, access until, last sign-in and added by', () => {
    const html = renderToStaticMarkup(createElement(TeamTable, { team: [member(), member({ id: 'a2', status: 'invited', twoStep: false, accessUntil: '2027-01-31', roleLabel: 'Custom (Jobs)', inviteExpiresAt: 1765372800000 })], meId: 'me', onChangeRole() {}, onSwitch() {}, onRemove() {} }));
    for (const col of ['Role', 'Two-step', 'Access until', 'Last sign-in', 'Added by', 'Actions']) expect(html).toContain(`>${col}</th>`);
    expect(html).toContain('Set up');
    expect(html).toContain('Not set up');
    expect(html).toContain('31 Jan 2027');
    expect(html).toContain('No end date');
    expect(html).toContain('Invite sent');
    expect(html).toContain('Owner Test');
    expect(html).toContain('NM7-26-001234');
  });
  it('change role, switch off and remove; never on your own row', () => {
    const onChangeRole = vi.fn(); const onSwitch = vi.fn(); const onRemove = vi.fn();
    render(createElement(TeamTable, { team: [member({ id: 'me', name: 'Owner Test', role: 'owner' }), member()], meId: 'me', onChangeRole, onSwitch, onRemove }));
    const rows = [...document.body.querySelectorAll('[data-testid="team-row"]')];
    const inRow = (row, t) => [...row.querySelectorAll('button')].find((b) => b.textContent === t);
    expect(inRow(rows[0], 'Switch off')).toBeUndefined();
    expect(inRow(rows[0], 'Remove')).toBeUndefined();
    expect(inRow(rows[0], 'Change role')).toBeTruthy(); // an Owner may hand over (the last-Owner rule still applies)
    click(inRow(rows[1], 'Change role'));
    expect(onChangeRole).toHaveBeenCalledWith(expect.objectContaining({ id: 'a1' }));
    click(inRow(rows[1], 'Switch off'));
    expect(onSwitch).toHaveBeenCalledWith(expect.objectContaining({ id: 'a1' }), true);
    click(inRow(rows[1], 'Remove'));
    expect(onRemove).toHaveBeenCalledWith(expect.objectContaining({ id: 'a1' }));
  });
  it('a switched-off member can be switched on', () => {
    const onSwitch = vi.fn();
    render(createElement(TeamTable, { team: [member({ disabled: true, status: 'off' })], meId: 'me', onChangeRole() {}, onSwitch, onRemove() {} }));
    click(button('Switch on'));
    expect(onSwitch).toHaveBeenCalledWith(expect.objectContaining({ id: 'a1' }), false);
  });
  it('change role needs the Owner code and says it signs them out', async () => {
    const onSave = vi.fn(async () => {});
    render(createElement(ChangeRoleDialog, { member: member(), onClose: () => {}, onSave }));
    expect($('[data-testid="change-role"]').textContent).toContain('signed out');
    pick($('#cr-role'), 'finance');
    expect(button('Change role').disabled).toBe(true);
    type($('#cr-code'), '654321');
    await submit(button('Change role'));
    await flush();
    expect(onSave).toHaveBeenCalledWith({ role: 'finance', sections: [], accessUntil: null, code: '654321' });
  });
});

describe('the invite page', () => {
  const store = () => { const m = new Map(); return { getItem: (k) => m.get(k) ?? null, setItem: (k, v) => m.set(k, v), removeItem: (k) => m.delete(k) }; };
  const TOKEN = 'made-up-invite-token-0123456789';
  it('reads the token after # and keeps it for this tab while they sign in', () => {
    const s = store();
    expect(inviteToken(`#t=${TOKEN}`, s)).toBe(TOKEN);
    expect(s.getItem(INVITE_KEY)).toBe(TOKEN);
    expect(inviteToken('', s)).toBe(TOKEN);
    forgetInvite(s);
    expect(inviteToken('', s)).toBe('');
    expect(inviteToken('#t=short', s)).toBe('');
  });
  it('asks to sign in to the invited account first', async () => {
    const calls = { check: vi.fn(async () => ({ roleLabel: 'Support', signedInAsInvitee: false })) };
    render(createElement(MemoryRouter, null, createElement(AdminInvite, { calls, hash: `#t=${TOKEN}` })));
    await flush();
    expect(calls.check).toHaveBeenCalledWith(TOKEN);
    expect($('[data-testid="invite-sign-in"]')).toBeTruthy();
    expect(host.textContent).toContain('Sign in first');
  });
  it('sets their own password, then the authenticator, then done', async () => {
    const calls = {
      check: vi.fn(async () => ({ name: 'Asha Test', roleLabel: 'Content', signedInAsInvitee: true, accessUntil: null })),
      start: vi.fn(async () => ({ otpauthUri: 'otpauth://totp/Nm7:asha?secret=MADEUP', secret: 'MADEUPSECRET', recoveryCodes: ['AAAA-BBBB', 'CCCC-DDDD'] })),
      finish: vi.fn(async () => ({ ok: true, email: 'asha.test@example.com' })),
    };
    render(createElement(MemoryRouter, null, createElement(AdminInvite, { calls, hash: `#t=${TOKEN}` })));
    await flush();
    expect(host.textContent).toContain('added to the Nm7 team as Content');
    type($('#ai-p'), 'Admin-pass-2026');
    type($('#ai-p2'), 'Admin-pass-2026');
    await submit(button('Continue'));
    await flush();
    expect(calls.start).toHaveBeenCalledWith(TOKEN, 'Admin-pass-2026', 'Admin-pass-2026');
    expect(host.textContent).toContain('MADEUPSECRET');
    expect(host.textContent).toContain('AAAA-BBBB');
    type($('#ai-c'), '123456');
    expect(button('Finish').disabled).toBe(true); // recovery codes saved first
    click($('.ad-auth-trust input'));
    await submit(button('Finish'));
    await flush();
    expect(calls.finish).toHaveBeenCalledWith(TOKEN, '123456');
    expect($('[data-testid="invite-done"]')).toBeTruthy();
    expect(host.textContent).toContain('Go to admin sign in');
  });
  it('says when the link has expired or was used', async () => {
    const calls = { check: vi.fn(async () => { throw new Error('This invite link has expired. Ask the Owner for a new one.'); }) };
    render(createElement(MemoryRouter, null, createElement(AdminInvite, { calls, hash: `#t=${TOKEN}` })));
    await flush();
    expect(host.textContent).toContain('This invite link has expired');
  });
});
