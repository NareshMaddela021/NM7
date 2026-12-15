// Daily report: the company career sites part (PR CJ): new jobs today, failed and blocked companies.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { CareerSites } from './DailyReport';

const html = (cs) => renderToStaticMarkup(<MemoryRouter><CareerSites cs={cs} /></MemoryRouter>);
const CS = { on: true, day: '2026-12-15', newJobs: 37, read: 120, companies: 210, failed: 2, blocked: 1,
  failedList: [{ id: 'a', name: 'Acme', error: 'timeout' }, { id: 'b', name: 'Beta', error: 'http_500' }],
  blockedList: [{ id: 'c', name: 'Cco', why: 'robots.txt does not allow the list' }] };

describe('Daily report: company career sites', () => {
  it('shows new jobs, failed and blocked companies', () => {
    const h = html(CS);
    for (const t of ['Company career sites', '37 new jobs today from 120 companies read (210 on the list). 2 failed, 1 blocked.',
      'Failed today: Acme (timeout), Beta (http_500)', 'Blocked: Cco (robots.txt does not allow the list)']) expect(h).toContain(t);
    expect(h).not.toContain('Off: nothing is read');
  });

  it('says when the switch is off, and shows nothing without data', () => {
    expect(html({ ...CS, on: false, failed: 0, blocked: 0, failedList: [], blockedList: [] })).toContain('Off: nothing is read');
    expect(html(null)).toBe('');
  });
});
