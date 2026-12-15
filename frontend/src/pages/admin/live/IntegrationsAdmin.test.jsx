// Admin -> Integrations (step D): the numbers (with "not yet" for helper 1.2 while nothing logs it), new jobs per
// source per day, and the company career sites (PR CJ: every company Approved, Off or Blocked, with its live jobs, last
// read and last error; Turn off, Approve, Verify).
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
const row = (over) => ({ id: 'greenhouse-acme', name: 'Acme', system: 'greenhouse', token: 'acme', host: '', site: '', careersUrl: 'https://job-boards.greenhouse.io/acme', status: 'approved', sector: 'product', jobs: 0, verified: true, verifiedAt: '2026-12-15', robots: '2026-12-15: robots.txt 200, rules read; /v1/boards/acme/jobs allowed for Nm7JobSources', lastError: '', blockedWhy: '', offWhy: '', verify: null, lastRead: null, ...over });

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

  it('lists every company as Approved, Off or Blocked with its jobs, last read and last error', () => {
    const rows = [
      row({ jobs: 12, lastRead: { at: 1, ok: true, found: 40, india: 15, created: 3, duplicate: 2 } }),
      row({ id: 'lever-x', name: 'Xco', system: 'lever', token: 'x', status: 'off', offWhy: 'rate limited during verify, 2026-12-15; re-check later', sector: 'finance', verify: { ok: true, jobs: 9, india: 4, at: 1 } }),
      row({ id: 'workday-y', name: 'Yco', system: 'workday', token: 'y', host: 'y.wd3.myworkdayjobs.com', site: 'External', sector: 'manufacturing', status: 'blocked',
        blockedWhy: 'robots.txt does not allow the list', lastError: 'robots', lastRead: { at: 1, ok: false, error: 'robots', found: 0, india: 0, created: 0 } }),
    ];
    const h = html(<CompanyList rows={rows} systems={SYSTEMS} busy={false} onAction={vi.fn()} onVerify={vi.fn()} />);
    for (const t of ['Approved', 'Off', 'Blocked', 'Blocked: robots.txt does not allow the list', 'Last error: robots', 'Off: rate limited during verify, 2026-12-15; re-check later', '12 live jobs',
      '40 jobs, 15 in India, 3 new, 2 already on nm7', 'Checked 2026-12-15', 'Answers: 9 jobs, 4 in India', 'y.wd3.myworkdayjobs.com / External',
      'Banking and finance', 'Manufacturing', 'robots.txt: 2026-12-15', 'The owner approved the whole list', '3 of 3 companies']) expect(h).toContain(t);
    expect(h.match(/data-testid="int-admin-approve"/g)).toHaveLength(1); // only the one that is off
    expect(h.match(/data-testid="int-admin-off"/g)).toHaveLength(2); // approved and blocked ones can be turned off
    expect(h.match(/data-testid="int-admin-verify"/g)).toHaveLength(3);
    expect(h).toContain('Not read yet');
    expect(h).not.toMatch(/\p{Extended_Pictographic}/u);
  });
});
