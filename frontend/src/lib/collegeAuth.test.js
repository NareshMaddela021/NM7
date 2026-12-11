// @vitest-environment happy-dom
// College sign-up rules (PR CL): the mobile pattern (+91, 10 digits starting 6-9), password length and match, the
// role select, the required terms box (never ticked for the person), academic emails, and where a college sign-in
// goes (one college -> dashboard, several -> picker then the remembered one, none -> the message).
import { afterEach, describe, expect, it, vi } from 'vitest';
import {
  accountIssues, collegeDestination, collegeIssues, groupIssue, hasIssues, isAcademicEmail, mobileIssue, rememberOrg, rememberedOrg,
} from './collegeAuth';

const OK = { name: 'Priya Rao', email: 'tpo@college.example', roleTitle: 'tpo', mobile: '98765 43210', password: 'Placement2027', confirm: 'Placement2027', agree: true };

describe('step 1: account', () => {
  it('a complete form has no problems', () => {
    expect(hasIssues(accountIssues(OK))).toBe(false);
  });
  it.each(['98765 43210', '9876543210', '6000000000', '7000 000000'])('mobile %s is fine', (m) => {
    expect(mobileIssue(m)).toBe('');
  });
  it.each(['', '12345 67890', '5876543210', '98765', '98765 4321'])('mobile "%s" is refused', (m) => {
    expect(mobileIssue(m)).not.toBe('');
  });
  it('password: 8 or more characters with letters and a number, typed twice the same', () => {
    expect(accountIssues({ ...OK, password: 'Ab1', confirm: 'Ab1' }).password).toMatch(/8 characters/);
    expect(accountIssues({ ...OK, password: 'abcdefgh', confirm: 'abcdefgh' }).password).toMatch(/number/);
    expect(accountIssues({ ...OK, confirm: 'Placement2028' }).confirm).toBe('Passwords don’t match');
    expect(accountIssues({ ...OK, confirm: '' }).confirm).toBe('Type your password again');
  });
  it('the role must be one from the list', () => {
    expect(accountIssues({ ...OK, roleTitle: '' }).roleTitle).toBe('Choose your role');
    expect(accountIssues({ ...OK, roleTitle: 'dean' }).roleTitle).toBe('Choose your role');
    for (const r of ['tpo', 'principal', 'hod', 'faculty', 'other']) expect(accountIssues({ ...OK, roleTitle: r }).roleTitle).toBe('');
  });
  it('name, work email and the account tick are required', () => {
    const i = accountIssues({ ...OK, name: ' ', email: 'not-an-email', agree: false });
    expect(i.name).toBeTruthy(); expect(i.email).toBeTruthy(); expect(i.agree).toBeTruthy();
  });
});

describe('step 3: college', () => {
  const C = { name: 'Sri Venkateswara Engineering College', type: 'college', city: 'Tirupati', band: '500_3000', terms: true };
  it('needs every field, a band from the list and the terms box ticked', () => {
    expect(hasIssues(collegeIssues(C))).toBe(false);
    expect(collegeIssues({ ...C, terms: false }).terms).toBe('Please agree to the Terms for companies and colleges');
    expect(collegeIssues({ ...C, band: '' }).band).toBeTruthy();
    expect(collegeIssues({ ...C, band: '10000' }).band).toBeTruthy();
    expect(collegeIssues({ ...C, type: 'company' }).type).toBeTruthy();
  });
  it('step 4 needs a group name', () => {
    expect(groupIssue('')).toBeTruthy();
    expect(groupIssue('Final year 2027')).toBe('');
  });
  it('.ac.in and .edu.in addresses take the Verified college badge path', () => {
    expect(isAcademicEmail('tpo@cse.jntua.ac.in')).toBe(true);
    expect(isAcademicEmail('dean@iitb.edu.in')).toBe(true);
    expect(isAcademicEmail('someone@gmail.com')).toBe(false);
    expect(isAcademicEmail('x@college.edu')).toBe(false);
  });
});

describe('where a college sign-in goes', () => {
  const A = { orgId: 'a1', orgName: 'Alpha College', role: 'owner' };
  const B = { orgId: 'b2', orgName: 'Beta College', role: 'coordinator' };
  afterEach(() => { localStorage.clear(); vi.unstubAllGlobals(); });

  it('one college: straight to its dashboard', () => {
    expect(collegeDestination([A], 'u1')).toEqual({ go: '/org/a1/dashboard' });
    expect(collegeDestination([{ ...A, role: 'viewer' }], 'u1')).toEqual({ go: '/org/a1/dashboard' });
  });
  it('several: the picker, then the remembered one for that person only', () => {
    expect(collegeDestination([A, B], 'u1')).toEqual({ pick: [A, B] });
    rememberOrg('u1', 'b2');
    expect(collegeDestination([A, B], 'u1')).toEqual({ go: '/org/b2/dashboard' });
    expect(collegeDestination([A, B], 'u2')).toEqual({ pick: [A, B] }); // another account on this device
  });
  it('a remembered college that no longer applies falls back to the picker', () => {
    rememberOrg('u1', 'gone');
    expect(collegeDestination([A, B], 'u1')).toEqual({ pick: [A, B] });
  });
  it('none: the "not part of a college yet" message', () => {
    expect(collegeDestination([], 'u1')).toEqual({ none: true });
    expect(collegeDestination(null, 'u1')).toEqual({ none: true });
  });
  it('blocked storage never breaks sign-in (the picker shows)', () => {
    const no = () => { throw new Error('blocked'); };
    vi.stubGlobal('localStorage', { getItem: no, setItem: no, removeItem: no, clear: () => {} });
    expect(() => rememberOrg('u1', 'a1')).not.toThrow();
    expect(rememberedOrg('u1')).toBe('');
    expect(collegeDestination([A, B], 'u1')).toEqual({ pick: [A, B] });
  });
});
