// The dashboard's status pill: hidden while every number is 0, each part links to its list, Telugu and Hindi strings.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { translate } from '../../lib/i18n';
import pages from '../../i18n/pages.json';
import { PillView, pillLinks, pillShown } from './StatusPill';

const D = { ready: 3, needYou: 1, needsAnswer: 1, sent: 12, minutes: 72, perApp: 6, v2: false };
const tr = (lang) => (k, v) => translate(lang, k, v, pages);
const html = (d, lang = 'en') => renderToStaticMarkup(<MemoryRouter><PillView d={d} t={tr(lang)} /></MemoryRouter>);

describe('StatusPill', () => {
  it('is hidden for a new account with nothing to count', () => {
    expect(pillShown(null)).toBe(false);
    expect(html({ ready: 0, needYou: 0, needsAnswer: 0, sent: 0, minutes: 0, perApp: 6, v2: false })).toBe('');
    expect(pillShown({ ...D, ready: 0, needYou: 0, sent: 1 })).toBe(true);
  });

  it('shows the four parts with their links', () => {
    const out = html(D);
    expect(out).toContain('3 ready');
    expect(out).toContain('1 needs you');
    expect(out).toContain('12 sent');
    expect(out).toContain('72 min saved');
    expect(out).toContain('href="/me/auto-apply/v2?tab=applied#ready"');
    expect(out).toContain('href="/me/auto-apply/v2?tab=applied#needs"');
    expect(out).toContain('href="/me/jobs"');
    expect(out).toContain('aria-label="Your Auto Apply status"');
    expect(html({ ...D, needYou: 2 })).toContain('2 need you');
  });

  it('opens Auto Apply 2.0 tabs for people who use it', () => {
    expect(pillLinks({ ...D, v2: true })).toEqual({ ready: '/me/auto-apply/v2?tab=ready', needYou: '/me/auto-apply/v2?tab=waiting', sent: '/me/jobs', minutes: '/me/jobs' });
    expect(pillLinks({ ...D, v2: true, needsAnswer: 0, needYou: 2 }).needYou).toBe('/me/auto-apply/v2?tab=approve');
  });

  it('has Telugu and Hindi strings', () => {
    for (const lang of ['te', 'hi']) {
      for (const k of ['pill.label', 'pill.ready', 'pill.needYou', 'pill.needYou.one', 'pill.sent', 'pill.saved']) {
        expect(pages[lang][k], `${lang} ${k}`).toBeTruthy();
        expect(pages[lang][k]).not.toBe(pages.en[k]);
      }
    }
    expect(html(D, 'hi')).toContain('3 तैयार');
    expect(html(D, 'te')).toContain('12 పంపినవి');
  });
});
