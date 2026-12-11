// My college: the three ways in (college email, college code, the list), the join step (consent still asked, the
// verified state shown before joining), the profile display (college, branch, year, verified or not) and the
// "My college isn't listed" request form. Made-up colleges and people only.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import MyCollege, { CollegeSummary, EmailProof, JoinStep, PathTabs, RequestForm, RequestList, VerifyBox } from './MyCollege';

const BRANCHES = ['Computer Science (CSE)', 'Mechanical', 'Other'];
const YEARS = [2025, 2026, 2027];
const info = (extra = {}) => ({
  org: { id: 'o1', name: 'Test College', city: 'Testpur', state: 'Telangana' },
  group: { name: 'Students', customFields: [{ key: 'roll', label: 'Roll number', type: 'text', required: true }], shareWithRecruiters: false },
  consentText: 'My resume will be shared with Test College and Nm7 for printing and placement support.',
  problem: null,
  ...extra,
});
const f0 = { consent: false, recruit: false, fields: {}, branch: '', other: '', year: '', resume: 'r1' };
const resumes = [{ id: 'r1', name: 'Main resume' }];
const noop = () => {};
const step = (method, f = f0, i = info()) => renderToStaticMarkup(<JoinStep picked={{ info: i, method }} f={f} set={noop} resumes={resumes} branches={BRANCHES} years={YEARS} busy={false} onJoin={noop} onBack={noop} />);

describe('My college: joining', () => {
  it('shows nothing off the live site', () => {
    expect(renderToStaticMarkup(<MyCollege />)).toBe('');
  });

  it('offers the three ways in, with which ones verify', () => {
    for (const path of ['email', 'code', 'list']) {
      const out = renderToStaticMarkup(<PathTabs path={path} setPath={noop} />);
      expect(out).toContain('College email');
      expect(out).toContain('College code');
      expect(out).toContain('Pick from the list');
      expect(out.match(/checked=""/g)).toHaveLength(1);
    }
    expect(renderToStaticMarkup(<PathTabs path="list" setPath={noop} />)).toContain('Not verified yet: you can verify later');
  });

  it('the email path asks for the college email first, then the code', () => {
    const out = renderToStaticMarkup(<EmailProof onProved={noop} />);
    expect(out).toContain('Your college email');
    expect(out).toContain('Send code');
    expect(out).not.toContain('Code from the email');
  });

  it('the join step keeps the consent step and says whether the student will be verified', () => {
    const email = step('email');
    expect(email).toContain('Will be verified');
    expect(email).toContain('My resume will be shared with Test College and Nm7');
    expect(email).toMatch(/<button type="submit"[^>]*disabled=""[^>]*>Join Test College/); // no consent yet
    expect(email).toContain('Roll number *');
    expect(email).toContain('Year of passing');
    expect(email).toContain('Main resume');
    expect(step('code')).toContain('Will be verified');
    const list = step('list', { ...f0, consent: true });
    expect(list).toContain('Not verified yet');
    expect(list).not.toMatch(/<button type="submit"[^>]*disabled=""/);
    expect(step('list', { ...f0, branch: 'Other' })).toContain('Your branch');
    expect(step('list', { ...f0, consent: true }, info({ problem: 'This group isn’t taking new members.' }))).toMatch(/role="alert"[^>]*>This group isn/);
  });
});

describe('My college: the profile', () => {
  it('shows college, branch and year with the verified state', () => {
    const c = { orgName: 'Test College', city: 'Testpur', state: 'Telangana', branch: 'Mechanical', year: 2027, status: 'verified', method: 'domain', domain: 'testcollege.ac.in' };
    const out = renderToStaticMarkup(<CollegeSummary c={c} />);
    expect(out).toContain('Test College');
    expect(out).toContain('Testpur, Telangana');
    expect(out).toContain('Mechanical · Batch of 2027');
    expect(out).toContain('Verified by college email (testcollege.ac.in)');
    expect(out).toMatch(/data-testid="college-status"[^>]*>.*Verified/);
  });

  it('a student who joined with the college invite link shows the list branch and year, verified by the list', () => {
    const c = { orgName: 'Test College', groupName: 'CSE 2027', branch: 'Computer Science (CSE)', year: 2027, status: 'verified', method: 'invite' };
    const out = renderToStaticMarkup(<CollegeSummary c={c} />);
    expect(out).toContain('Computer Science (CSE) · Batch of 2027');
    expect(out).not.toContain('not added');
    expect(out).toContain('Verified: on your college’s student list');
    expect(out).not.toContain('Not verified');
  });

  it('an unverified member sees Not verified and how to verify', () => {
    const c = { orgName: 'Test College', branch: '', year: null, status: 'unverified', method: 'list', canVerifyByEmail: true };
    const out = renderToStaticMarkup(<CollegeSummary c={c} />);
    expect(out).toContain('Not verified');
    expect(out).toContain('Branch not added · Year not added');
    const box = renderToStaticMarkup(<VerifyBox c={c} verifying="" setVerifying={noop} busy={false} run={noop} done={noop} />);
    expect(box).toContain('With my college email');
    expect(box).toContain('With the college code');
    const noEmail = renderToStaticMarkup(<VerifyBox c={{ ...c, canVerifyByEmail: false }} verifying="code" setVerifying={noop} busy={false} run={noop} done={noop} />);
    expect(noEmail).not.toContain('With my college email');
    expect(noEmail).toContain('College code');
  });
});

describe('My college: a missing college', () => {
  it('the request form asks for name, city, state, optional website and domain, and consent', () => {
    const f = { name: 'Test Polytechnic', city: '', state: '', website: '', domain: '', consent: false, resume: 'r1', touched: true };
    const out = renderToStaticMarkup(<RequestForm f={f} set={noop} resumes={resumes} busy={false} onSubmit={noop} onCancel={noop} />);
    for (const l of ['College name', 'City', 'State', 'Website (optional)', 'College email domain (optional)', 'Telangana', 'When Nm7 adds my college']) expect(out).toContain(l);
    expect(out).toContain('Type the city.');
  });

  it('lists the student’s requests with the answer', () => {
    const out = renderToStaticMarkup(<RequestList requests={[
      { id: 'a', name: 'Test Polytechnic', city: 'Testpur', state: 'Telangana', status: 'pending' },
      { id: 'b', name: 'Other College', status: 'rejected', reason: 'We couldn’t find it.' },
      { id: 'c', name: 'Third College', status: 'approved', orgName: 'Third College Testpur' },
    ]} />);
    expect(out).toContain('Waiting for Nm7');
    expect(out).toContain('Why: We couldn’t find it.');
    expect(out).toContain('added as Third College Testpur');
    expect(renderToStaticMarkup(<RequestList requests={[]} />)).toBe('');
  });
});
