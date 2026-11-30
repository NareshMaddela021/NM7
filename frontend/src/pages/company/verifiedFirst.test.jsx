// p3a "Verified first" in Hire now: the optional "Verified only" filter in the query, the "Verified" chip (only when
// the server sends a label), and "Ready to join in N days" left out when the notice period is unknown; en / te / hi.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { NO_FILTERS, VerifiedChip, readyInLine, shortlistQuery } from './CompanyHire';
import { STRINGS, translate } from '../../lib/i18n';
import { en as PAGES_EN, hi as PAGES_HI, te as PAGES_TE } from '../../i18n/pages.json';

const table = { en: STRINGS.en, te: PAGES_TE, hi: PAGES_HI };
const t = (k, v) => translate('en', k, v, table);

describe('p3a Verified first', () => {
  it('sends verifiedOnly only when ticked', () => {
    expect(shortlistQuery('j1')).toBe('job=j1&size=100');
    expect(shortlistQuery('j1', { ...NO_FILTERS, verifiedOnly: true })).toBe('job=j1&size=100&verifiedOnly=true');
    expect(NO_FILTERS.verifiedOnly).toBe(false);
  });

  it('says when they can join, and nothing when it is unknown', () => {
    expect(readyInLine(null, t)).toBe('');
    expect(readyInLine(undefined, t)).toBe('');
    expect(readyInLine(0, t)).toBe('Ready to join now');
    expect(readyInLine(1, t)).toBe('Ready to join in 1 day');
    expect(readyInLine(30, t)).toBe('Ready to join in 30 days');
  });

  it('shows the Verified chip only with a label', () => {
    expect(renderToStaticMarkup(<VerifiedChip v={null} t={t} />)).toBe('');
    const html = renderToStaticMarkup(<VerifiedChip v={{ skills: ['SQL', 'Excel'] }} t={t} />);
    expect(html).toContain('Verified');
    expect(html).toContain('Shared skill badge: SQL, Excel');
  });

  it('has every string in English, Telugu and Hindi', () => {
    const keys = Object.keys(PAGES_EN).filter((k) => k.startsWith('co.hire.vf.'));
    expect(keys.length).toBe(6);
    for (const k of keys) {
      expect(PAGES_TE[k]).toBeTruthy();
      expect(PAGES_HI[k]).toBeTruthy();
      expect(PAGES_TE[k]).not.toBe(PAGES_EN[k]);
    }
    expect(translate('hi', 'co.hire.vf.in', { n: 5 }, table)).toBe('5 दिन में जॉइन करने को तैयार');
  });
});
