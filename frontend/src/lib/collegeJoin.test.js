// College joining check: the shared words and first checks (the server has the last word on everything).
import { describe, expect, it } from 'vitest';
import { PATHS, branchParts, checkLine, collegeLine, domainProblem, inviteProfileBody, invitePrefill, joinBody, normalizeDomain, parseDomains, requestProblem, statusLabel } from './collegeJoin';

const BRANCHES = ['Mechanical', 'Civil', 'Other'];
const info = { org: { id: 'o1', name: 'Test College' }, group: { shareWithRecruiters: false } };

describe('college joining helpers', () => {
  it('offers three ways in: email and code verify, the list does not', () => {
    expect(PATHS.map((p) => p[0])).toEqual(['email', 'code', 'list']);
    expect(PATHS[2][2]).toMatch(/Not verified/);
  });

  it('says how a membership was checked', () => {
    expect(statusLabel({ status: 'verified' })).toBe('Verified');
    expect(statusLabel({ status: 'unverified' })).toBe('Not verified');
    expect(checkLine({ status: 'verified', method: 'domain', domain: 'testcollege.ac.in' })).toBe('Verified by college email (testcollege.ac.in)');
    expect(checkLine({ status: 'verified', method: 'code' })).toBe('Verified by college code');
    expect(checkLine({ status: 'unverified', method: 'list' })).toBe('Not verified (picked from the list)');
    expect(checkLine({ status: 'unverified', method: 'group_code' })).toBe('Not verified (group join code)');
    expect(collegeLine({ orgName: 'Test College', branch: 'Civil', year: 2027 })).toBe('Test College · Civil · Batch of 2027');
  });

  it('maps a stored branch back to the list or Other', () => {
    expect(branchParts('Civil', BRANCHES)).toEqual({ branch: 'Civil', other: '' });
    expect(branchParts('Marine Engineering', BRANCHES)).toEqual({ branch: 'Other', other: 'Marine Engineering' });
    expect(branchParts('', BRANCHES)).toEqual({ branch: '', other: '' });
  });

  it('builds the join body for each way in, never assuming consent', () => {
    const f = { consent: true, recruit: true, fields: { roll: '21A01' }, branch: 'Other', other: 'Marine', year: 2027 };
    expect(joinBody({ info, method: 'email' }, f, 'X', 'r1')).toEqual({ method: 'domain', orgId: 'o1', code: null, consent: true, recruiterOptIn: false, fields: { roll: '21A01' }, resumeId: 'r1', branch: 'Other', branchOther: 'Marine', year: 2027 });
    expect(joinBody({ info, method: 'code' }, f, 'K7M2QX9P', 'r1').code).toBe('K7M2QX9P');
    const list = joinBody({ info, method: 'list' }, { fields: {}, branch: 'Civil' }, 'K7M2QX9P', 'r1');
    expect(list).toMatchObject({ method: 'list', code: null, consent: false, branch: 'Civil', branchOther: null, year: null });
  });

  it('checks college domains like the server: public mail and shared suffixes refused, subdomains fine', () => {
    expect(normalizeDomain(' @Student.TestCollege.ac.in ')).toBe('student.testcollege.ac.in');
    expect(normalizeDomain('https://www.testcollege.ac.in/about')).toBe('testcollege.ac.in');
    for (const d of ['gmail.com', 'yahoo.co.in', 'outlook.com', 'hotmail.com', 'mail.gmail.com']) expect(domainProblem(d)).toMatch(/public email service/);
    for (const d of ['ac.in', 'edu.in']) expect(domainProblem(d)).toMatch(/shared by many/);
    expect(domainProblem('not a domain')).toMatch(/isn’t a domain/);
    expect(domainProblem('student.testcollege.ac.in')).toBe('');
    expect(parseDomains('testcollege.ac.in\nTESTCOLLEGE.ac.in, student.testcollege.ac.in')).toEqual({ domains: ['testcollege.ac.in', 'student.testcollege.ac.in'], problem: '' });
    expect(parseDomains('testcollege.ac.in gmail.com').problem).toMatch(/gmail\.com/);
    expect(parseDomains('')).toEqual({ domains: [], problem: '' });
  });

  it('checks the add-my-college form', () => {
    const ok = { name: 'Test Polytechnic', city: 'Testpur', state: 'Telangana', domain: '', consent: true };
    expect(requestProblem(ok)).toBe('');
    expect(requestProblem({ ...ok, name: 'X' })).toMatch(/full name/);
    expect(requestProblem({ ...ok, state: '' })).toMatch(/state/);
    expect(requestProblem({ ...ok, domain: 'gmail.com' })).toMatch(/public/);
    expect(requestProblem({ ...ok, consent: false })).toMatch(/tick the box/);
  });

  it('a personal invite link from the college list counts as verified; a group join code does not', () => {
    expect(checkLine({ status: 'verified', method: 'invite' })).toBe('Verified: on your college’s student list');
    expect(statusLabel({ status: 'verified', method: 'invite' })).toBe('Verified');
    expect(checkLine({ status: 'unverified', method: 'group_code' })).toBe('Not verified (group join code)');
  });

  it('fills branch and year in from the invite and sends them only when the student changed them', () => {
    const j = { branch: 'Civil', year: 2027, branches: BRANCHES };
    const start = invitePrefill(j);
    expect(start).toEqual({ branch: 'Civil', other: '', year: 2027 });
    expect(invitePrefill({ branch: 'Marine Engineering', year: null, branches: BRANCHES })).toEqual({ branch: 'Other', other: 'Marine Engineering', year: '' });
    expect(invitePrefill(null)).toEqual({ branch: '', other: '', year: '' });
    expect(inviteProfileBody(start, start)).toEqual({});
    expect(inviteProfileBody({ ...start, year: 2028 }, start)).toEqual({ branch: 'Civil', branchOther: null, year: 2028 });
    expect(inviteProfileBody({ branch: 'Other', other: 'Marine', year: 2027 }, start)).toEqual({ branch: 'Other', branchOther: 'Marine', year: 2027 });
    expect(inviteProfileBody(null, start)).toEqual({});
  });
});
