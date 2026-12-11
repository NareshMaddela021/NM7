// The "Your login for company job sites" and "Chrome helper" cards on /me/integrations (Auto Apply v2 phase A): the
// password is never in the card's data or on the page until the person confirms it is them; the "do not reuse your
// Gmail, bank or Nm7 password" warning; the account email by default (the Nm7 address only when it is on); the
// password typed twice with the 8+ letters-and-a-number rule; the consent tick before saving; change and delete only
// after the re-check; a calm "Not available yet" without the server key; the helper's status with its version.
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { ChromeHelperCard, DONT_REUSE, NOT_THAT, SitePasswordCard, olderThan, pwIssue } from './IntegrationsSitePassword';
import { DEFAULT_CARDS, MeIntegrationsView } from './MeIntegrations';

vi.mock('../../components/ui', () => ({ useToast: () => () => {} }));

const html = (el) => renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>);
const sp = (over) => ({
  ...DEFAULT_CARDS[1], status: 'off', saved: false, source: '', sites: [], unlockedUntil: null, unlockMinutes: 5, reauth: 'password', emailConfirmed: true,
  email: 'sai@example.com', accountEmail: 'sai@example.com', addressEmail: '', emailChoice: 'account', minLength: 8, keepDays: 365,
  consent: { purpose: 'site_password', title: 'Your login', text: 'Nm7 keeps one password you choose. It is not your Nm7, Gmail, bank, Naukri or LinkedIn password.' }, ...over,
});
const helper = (over) => ({ ...DEFAULT_CARDS[2], status: 'off', devices: [], latest: '1.2.0', storeUrl: '', canPair: true, pairPath: '/me/auto-apply/v2?tab=ready', ...over });

describe('Your login for company job sites card', () => {
  it('is called "Your login for company job sites"', () => {
    expect(DEFAULT_CARDS[1].title).toBe('Your login for company job sites');
  });

  it('off: the account email by default, the warning, the password typed twice, the consent tick, Save disabled', () => {
    const h = html(<SitePasswordCard c={sp()} onCards={vi.fn()} />);
    expect(h).toContain(NOT_THAT);
    expect(DONT_REUSE).toMatch(/Do not reuse your Gmail, bank or Nm7 password/);
    expect(h).toContain('Do not reuse your Gmail, bank or Nm7 password');
    expect(h).toMatch(/data-testid="int-sp-email-account" checked=""/);
    expect(h).toContain('My account email (sai@example.com)');
    expect(h).toMatch(/<input type="radio"[^>]*disabled=""[^>]*data-testid="int-sp-email-address"/);
    expect(h).toContain('turn it on above to use it');
    expect(h).toContain('data-testid="int-sp-new"');
    expect(h).toContain('data-testid="int-sp-again"');
    expect(h).toContain('At least 8 characters, with letters and a number. Not your Nm7 password.');
    expect(h).toContain('data-testid="int-sp-agree"');
    expect(h).not.toContain('Make a strong one for me');
    expect(h).toMatch(/<button[^>]*disabled=""[^>]*data-testid="int-sp-save"/);
    expect(h).toContain('It never presses a button');
  });

  it('offers the Nm7 application address when it is on', () => {
    const h = html(<SitePasswordCard c={sp({ addressEmail: 'sai.x7k2@apply.nm7.si' })} onCards={vi.fn()} />);
    expect(h).toContain('My Nm7 application address (sai.x7k2@apply.nm7.si)');
    expect(h).not.toMatch(/<input type="radio"[^>]*disabled=""[^>]*data-testid="int-sp-email-address"/);
  });

  it('password rules: 8 or more, letters and a number, typed the same twice', () => {
    expect(pwIssue('abc1234', '', 8)).toMatch(/at least 8/);
    expect(pwIssue('abcdefgh', '', 8)).toMatch(/letters and at least one number/);
    expect(pwIssue('12345678', '', 8)).toMatch(/letters and at least one number/);
    expect(pwIssue(' abcdefg1', '', 8)).toMatch(/spaces/);
    expect(pwIssue('abcdefg1', 'abcdefg2', 8)).toMatch(/don.t match/);
    expect(pwIssue('abcdefg1', 'abcdefg1', 8)).toBe('');
    expect(pwIssue('', '', 8)).toBe('');
  });

  it('missing server key: a calm "Not available yet", no form, no buttons', () => {
    const h = html(<SitePasswordCard c={{ ...DEFAULT_CARDS[1], status: 'unavailable', text: 'Not available yet. Nm7 is still setting up the safe storage for this.' }} onCards={vi.fn()} />);
    expect(h).toContain('Not available yet');
    expect(h).toContain('data-testid="int-sp-unavailable"');
    expect(h).toContain('data-status="unavailable"');
    expect(h).not.toContain('int-sp-form');
    expect(h).not.toContain('<button');
    expect(html(<MeIntegrationsView cards={[{ ...DEFAULT_CARDS[1], status: 'unavailable' }]} onCards={vi.fn()} />)).toContain('int-sp-unavailable');
  });

  it('saved and locked: no password on the page, the re-check form, sites used, change and delete only after the re-check', () => {
    const c = sp({ status: 'on', saved: true, source: 'you', updatedAt: Date.UTC(2026, 10, 30), sites: [{ host: 'acme.wd3.myworkdayjobs.com', at: Date.UTC(2026, 10, 30), via: 'helper' }] });
    const h = html(<SitePasswordCard c={c} onCards={vi.fn()} />);
    expect(h).toContain('Email: sai@example.com. Password set on');
    expect(h).toContain('int-sp-nm7-password');
    expect(h).not.toContain('int-sp-totp');
    expect(h).not.toContain('int-sp-shown');
    expect(h).toContain('acme.wd3.myworkdayjobs.com');
    expect(h).toContain('filled by the helper');
    expect(h).not.toContain('int-sp-replace');
    expect(h).not.toContain('int-sp-delete');
    expect(h).toContain('To change or delete it, confirm it is you first.');
    expect(h).toContain(NOT_THAT);
  });

  it('asks for the authenticator code too when the account has one, and an email code when it has no password', () => {
    expect(html(<SitePasswordCard c={sp({ status: 'on', saved: true, reauth: 'password_totp' })} onCards={vi.fn()} />)).toContain('int-sp-totp');
    const h = html(<SitePasswordCard c={sp({ status: 'on', saved: true, reauth: 'email' })} onCards={vi.fn()} />);
    expect(h).toContain('Email me a code');
    expect(h).not.toContain('int-sp-nm7-password');
  });

  it('unlocked: Show password, Lock now, change the email or the password, delete; still no password until Show', () => {
    const h = html(<SitePasswordCard c={sp({ status: 'on', saved: true, unlockedUntil: Date.now() + 120_000 })} onCards={vi.fn()} />);
    expect(h).toContain('int-sp-replace');
    expect(h).toContain('int-sp-delete');
    expect(h).toContain('int-sp-email-choice');
    expect(h).toContain('int-sp-reveal');
    expect(h).toContain('int-sp-lock');
    expect(h).toContain('The Chrome helper can fill it now');
    expect(h).not.toContain('int-sp-shown');
  });

  it('is drawn by the page from the registry', () => {
    const h = html(<MeIntegrationsView cards={[sp(), helper()]} onCards={vi.fn()} />);
    expect(h).toContain('data-testid="int-card-site_password"');
    expect(h).toContain('data-testid="int-card-chrome_helper"');
    expect(h).not.toContain('int-soon-site_password');
  });
});

describe('Chrome helper card', () => {
  it('not connected: Get the helper (the store link once there is one, else the Jobs ready page)', () => {
    expect(html(<ChromeHelperCard c={helper()} />)).toMatch(/data-testid="int-helper-get" href="\/me\/auto-apply\/v2\?tab=ready"/);
    const s = html(<ChromeHelperCard c={helper({ storeUrl: 'https://chromewebstore.google.com/detail/nm7-apply/abc' })} />);
    expect(s).toContain('https://chromewebstore.google.com/detail/nm7-apply/abc');
    expect(s).toContain('Get the helper');
    expect(html(<ChromeHelperCard c={helper({ canPair: false })} />)).toContain('works with Auto Apply 2.0');
  });

  it('connected: each browser with its version, and a note when an older version is connected', () => {
    const h = html(<ChromeHelperCard c={helper({ status: 'on', devices: [{ device: 'Chrome', version: '1.1.0', lastUsed: 1 }, { device: 'Chrome on Android', version: '', lastUsed: 0 }] })} />);
    expect(h).toContain('Chrome · version 1.1.0');
    expect(h).toContain('version not known yet');
    expect(h).toContain('int-helper-old');
    expect(html(<ChromeHelperCard c={helper({ status: 'on', devices: [{ device: 'Chrome', version: '1.2.0' }] })} />)).not.toContain('int-helper-old');
    expect(olderThan('1.1.0', '1.2.0')).toBe(true);
    expect(olderThan('1.10.0', '1.2.0')).toBe(false);
    expect(olderThan('1.2.0', '1.2.0')).toBe(false);
  });
});
