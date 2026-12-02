// Admin -> Auto Apply -> Weekly report email: the sent counts per week and one person's preview.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { WeeklyCounts, WeeklyPreview } from './WeeklyReportAdmin';

describe('Admin: weekly report email', () => {
  it('shows the counts per week', () => {
    const d = { optedIn: 3, minutesPerApplication: 6, weeks: [{ week: '2026-W48', sent: 12, autoApply: 4, empty: 2, failed: 0 }] };
    const html = renderToStaticMarkup(<WeeklyCounts d={d} />);
    for (const t of ['3 job seekers opted in', 'x 6 minutes', '2026-W48', '>12<', '>4<']) expect(html).toContain(t);
    expect(renderToStaticMarkup(<WeeklyCounts d={{ ...d, optedIn: 1, weeks: [] }} />)).toContain('None sent yet.');
  });
  it('shows a preview and why it would not go', () => {
    const p = { email: 'sai@example.com', lang: 'te', wouldSend: false, why: ['nothing to report this week'], subject: 'S', html: '<p>Hi</p>',
      numbers: { applied: 0, replies: 0, interviews: 0, minutesSaved: 0 } };
    const html = renderToStaticMarkup(<WeeklyPreview p={p} />);
    expect(html).toContain('sai@example.com · Telugu');
    expect(html).toContain('Would not be sent: nothing to report this week.');
    expect(html).toContain('sandbox=""');
    expect(renderToStaticMarkup(<WeeklyPreview p={{ ...p, wouldSend: true, lang: 'en' }} />)).toContain('Would be sent this week.');
  });
});
