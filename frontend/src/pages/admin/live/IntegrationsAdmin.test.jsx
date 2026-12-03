// Admin -> Integrations (step D): the numbers (with "not yet" for helper 1.2 while nothing logs it), new jobs per
// source per day, and the company list (every company "Proposed" and unverified at first; Approve, Turn off, Verify).
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { CompanyList, IntegrationsNumbers, JobsPerDay, sourceLabel } from './IntegrationsAdmin';
import { NAV, NAV_GROUPS } from './common';

const html = (el) => renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>);
const SYSTEMS = { greenhouse: 'Greenhouse', lever: 'Lever', ashby: 'Ashby', smartrecruiters: 'SmartRecruiters', workday: 'Workday' };
const D = {
  switches: { addressOn: false, boardsOn: false },
  mail: { addressesOn: 3, received7d: 12, labelled7d: 10, byLabel: {}, refused7d: 4, refusedBy: { spam_words: 3, rate_address: 1 }, spam7d: 3, bounced: 1 },
  helper: { fills7d: 25, v12Events7d: null },
  boards: { companies: 2, jobs: 140, days: [], systems: SYSTEMS },
};
const row = (over) => ({ id: 'greenhouse-acme', name: 'Acme', system: 'greenhouse', token: 'acme', host: '', site: '', careersUrl: 'https://job-boards.greenhouse.io/acme', status: 'proposed', verified: false, verify: null, lastRead: null, ...over });

describe('Admin Integrations', () => {
  it('is in the side menu under Jobs & companies, for the jobs permission', () => {
    expect(NAV.find((x) => x[1] === '/admin/integrations')[0]).toBe('jobs');
    expect(NAV_GROUPS.find((g) => g[0] === 'Jobs & companies')[1]).toContain('/admin/integrations');
  });

  it('shows the numbers, and "not yet" for helper 1.2', () => {
    const h = html(<IntegrationsNumbers d={D} />);
    for (const t of ['Addresses turned on', 'Mails received (7 days)', '10 labelled', 'Mails refused (7 days)', '3 as spam', 'Own email bounced', 'Helper 1.2 events: not yet', 'Companies approved', 'Not read: switch off', '140']) expect(h).toContain(t);
    expect(h).toContain('spam words 3');
    expect(html(<IntegrationsNumbers d={{ ...D, helper: { fills7d: 1, v12Events7d: 7 } }} />)).toContain('Helper 1.2 events: 7');
  });

  it('shows new jobs per source per day', () => {
    const h = html(<JobsPerDay rows={[{ day: '2026-11-30', sources: { collector: 4, board_greenhouse: 2 }, total: 6 }]} systems={SYSTEMS} />);
    expect(h).toContain('Job collector');
    expect(h).toContain('Greenhouse (company boards)');
    expect(h).toContain('2026-11-30');
    expect(sourceLabel('board_workday', SYSTEMS)).toBe('Workday (company boards)');
    expect(html(<JobsPerDay rows={[]} systems={SYSTEMS} />)).toContain('No new jobs');
  });

  it('lists companies as proposed and unverified, with Approve and Verify; approved ones can be turned off', () => {
    const rows = [row(), row({ id: 'lever-x', name: 'Xco', system: 'lever', token: 'x', status: 'approved', verify: { ok: true, jobs: 9, india: 4, at: 1 } }),
      row({ id: 'workday-y', name: 'Yco', system: 'workday', token: 'y', host: 'y.wd3.myworkdayjobs.com', site: 'External', verify: { ok: false, error: 'robots', at: 1 } })];
    const h = html(<CompanyList rows={rows} systems={SYSTEMS} busy={false} onAction={vi.fn()} onVerify={vi.fn()} />);
    expect(h).toContain('every token is unverified');
    expect(h.match(/data-testid="int-admin-approve"/g)).toHaveLength(2);
    expect(h.match(/data-testid="int-admin-off"/g)).toHaveLength(1);
    expect(h.match(/data-testid="int-admin-verify"/g)).toHaveLength(3);
    expect(h).toContain('Answers: 9 jobs, 4 in India');
    expect(h).toContain('No answer: robots');
    expect(h).toContain('y.wd3.myworkdayjobs.com / External');
    expect(h).toContain('3 of 3 companies');
    expect(h).not.toMatch(/\p{Extended_Pictographic}/u);
  });
});
