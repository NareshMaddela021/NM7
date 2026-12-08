// Admin -> Organizations -> a college: email domains (public mail refused), the college code and rotation, the join
// group; and the queue of "My college isn't listed" requests. Made-up colleges and people only.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { CollegeJoiningView, RequestRow } from './CollegeJoinAdmin';

const noop = () => {};
const groups = [{ id: 'g1', name: 'Batch 2027', code: 'TC27' }, { id: 'g2', name: 'Students', code: 'TC26' }];
const view = (s, extra = {}) => renderToStaticMarkup(<CollegeJoiningView s={s} groups={groups} text={(s.emailDomains || []).join('\n')} setText={noop} group="" setGroup={noop} problem="" busy={false} onSave={noop} onRotate={noop} onCopy={noop} {...extra} />);

describe('admin: college joining', () => {
  it('shows the domains, the code with rotate, and the join group', () => {
    const out = view({ emailDomains: ['testcollege.ac.in', 'student.testcollege.ac.in'], code: 'K7M2QX9P', codeRotatedAt: Date.UTC(2026, 11, 1), joinGroupId: 'g2' });
    expect(out).toContain('testcollege.ac.in\nstudent.testcollege.ac.in');
    expect(out).toContain('public mail services are refused');
    expect(out).toContain('K7M2QX9P');
    expect(out).toContain('Make a new code');
    expect(out).toContain('students can’t use the old code any more');
    expect(out).toContain('Students (TC26) · current');
  });

  it('with no code yet offers to make one, and a domain problem blocks saving', () => {
    const out = view({ emailDomains: [], code: '', joinGroupId: null }, { problem: '“gmail.com” is a public email service, not the college’s own domain.' });
    expect(out).toContain('No code yet');
    expect(out).toContain('Make a code');
    expect(out).toContain('A “Students” group (made on the first join)');
    expect(out).toMatch(/role="alert"[^>]*>“gmail\.com” is a public email service/);
    expect(out).toMatch(/<button type="submit"[^>]*disabled=""[^>]*>Save/);
  });

  it('a request row offers add, link to a similar college, and reject', () => {
    const r = { id: 'q1', name: 'Test Polytechnic', city: 'Testpur', state: 'Telangana', website: 'testpoly.ac.in', domain: 'testpoly.ac.in', createdAt: Date.UTC(2026, 11, 2), student: { name: 'Asha Test' }, similar: [{ id: 'o9', name: 'Test Polytechnic College', city: 'Testpur' }] };
    const out = renderToStaticMarkup(<ul><RequestRow r={r} busy={false} onApprove={noop} onLink={noop} onReject={noop} /></ul>);
    expect(out).toContain('Testpur, Telangana · testpoly.ac.in · email domain testpoly.ac.in');
    expect(out).toContain('Asked by Asha Test');
    expect(out).toContain('Link to Test Polytechnic College, Testpur');
    expect(out).toContain('Add this college');
    expect(out).toContain('Reject');
  });
});
