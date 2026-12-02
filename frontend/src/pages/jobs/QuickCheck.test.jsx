// The 10-minute check on the job page: the optional prompt (never in the way of applying), the unticked
// "Add my Verified tag" box once passed, "with our team" while a person looks, nothing for jobs that apply on the
// company's own site; and the company's Verified chip with its check link. English, Telugu and Hindi strings exist.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { QuickCheck, VerifiedTagChip } from './QuickCheck';
import QUICK from '../../i18n/quick.json';

const job = (tag, method = 'nm7') => ({
  slug: 'junior-data-analyst-acme', company: { name: 'Acme' }, apply: { method },
  quickCheck: { test: 'SQL', slug: 'sql', role: 'Data analyst', questions: 10, minutes: 10, tag },
});
const draw = (j, share = false) => renderToStaticMarkup(<MemoryRouter><QuickCheck job={j} share={share} onShare={() => {}} /></MemoryRouter>);

describe('10-minute check on the job page', () => {
  it('offers the check with a link back to this job, and says it is optional', () => {
    const out = draw(job(null));
    expect(out).toContain('Take a 10-minute check to add a Verified tag');
    expect(out).toContain('you can apply without it');
    expect(out).toContain('href="/me/skill-checks?quick=sql&amp;next=%2Fjobs%2Fjunior-data-analyst-acme"');
  });
  it('once passed: the share box, unticked unless the person ticks it', () => {
    const out = draw(job({ status: 'verified', score: 90 }));
    expect(out).toContain('Add my Verified tag to this application');
    expect(out).toContain('Acme sees that you passed the 10-minute Data analyst check (90/100)');
    expect(out).not.toContain('checked=""');
    expect(draw(job({ status: 'verified', score: 90 }), true)).toContain('checked=""');
  });
  it('while a person looks, and for other jobs, no prompt', () => {
    expect(draw(job({ status: 'review' }))).toContain('A person looks at it');
    expect(draw(job(null, 'link'))).toBe('');
    expect(draw({ ...job(null), quickCheck: undefined })).toBe('');
  });
  it('the company sees the tag and a link to check it', () => {
    const out = renderToStaticMarkup(<VerifiedTagChip v={{ role: 'Data analyst', score: 80, url: 'https://nm7.si/verified/abc' }} />);
    expect(out).toContain('Verified: 10-minute Data analyst check · 80/100');
    expect(out).toContain('href="https://nm7.si/verified/abc"');
    expect(renderToStaticMarkup(<VerifiedTagChip v={null} />)).toBe('');
  });
  it('every new string is in English, Telugu and Hindi', () => {
    const keys = Object.keys(QUICK.en);
    expect(keys.length).toBeGreaterThan(20);
    for (const k of keys) { expect(QUICK.te[k]).toBeTruthy(); expect(QUICK.hi[k]).toBeTruthy(); }
  });
});
