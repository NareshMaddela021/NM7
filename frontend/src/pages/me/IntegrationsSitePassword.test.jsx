// The "Saved password" and "Chrome helper" cards on /me/integrations: the password is never in the card's data or on
// the page until the person confirms it is them; the "not your Naukri, LinkedIn or email password" line is always
// there; the consent tick before saving; the re-check asks for the Nm7 password (and the authenticator code), or an
// email code for accounts without a password; sites used; the helper's status with its version, or "Get the helper".
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { ChromeHelperCard, NOT_THAT, SitePasswordCard, olderThan } from './IntegrationsSitePassword';
import { DEFAULT_CARDS, MeIntegrationsView } from './MeIntegrations';

vi.mock('../../components/ui', () => ({ useToast: () => () => {} }));

const html = (el) => renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>);
const sp = (over) => ({
  ...DEFAULT_CARDS[1], status: 'off', saved: false, source: '', sites: [], unlockedUntil: null, unlockMinutes: 5, reauth: 'password', emailConfirmed: true,
  email: 'sai@example.com', minLength: 10, keepDays: 365, consent: { purpose: 'site_password', title: 'Saved password', text: 'Nm7 keeps one password for you. It is not your Naukri, LinkedIn or email password.' }, ...over,
});
const helper = (over) => ({ ...DEFAULT_CARDS[2], status: 'off', devices: [], latest: '1.2.0', storeUrl: '', canPair: true, pairPath: '/me/auto-apply/v2?tab=ready', ...over });

describe('Saved password card', () => {
  it('off: says it is not the Naukri, LinkedIn or email password, the consent tick, and Save is disabled until ticked', () => {
    const h = html(<SitePasswordCard c={sp()} onCards={vi.fn()} />);
    expect(NOT_THAT).toMatch(/not your Naukri, LinkedIn or email password/);
    expect(h).toContain(NOT_THAT);
    expect(h).toContain('data-testid="int-sp-agree"');
    expect(h).toContain('Make a strong one for me');
    expect(h).toContain('I will set my own');
    expect(h).toMatch(/<button[^>]*disabled=""[^>]*data-testid="int-sp-save"/);
  });

  it('saved and locked: no password on the page, the re-check form with the Nm7 password, sites used, new and delete', () => {
    const c = sp({ status: 'on', saved: true, source: 'nm7', updatedAt: Date.UTC(2026, 10, 30), sites: [{ host: 'acme.wd3.myworkdayjobs.com', at: Date.UTC(2026, 10, 30), via: 'helper' }] });
    const h = html(<SitePasswordCard c={c} onCards={vi.fn()} />);
    expect(h).toContain('Made by Nm7 on');
    expect(h).toContain('int-sp-nm7-password');
    expect(h).not.toContain('int-sp-totp');
    expect(h).not.toContain('int-sp-shown');
    expect(h).toContain('acme.wd3.myworkdayjobs.com');
    expect(h).toContain('filled by the helper');
    expect(h).toContain('int-sp-replace');
    expect(h).toContain('int-sp-delete');
    expect(h).toContain(NOT_THAT);
  });

  it('asks for the authenticator code too when the account has one, and an email code when it has no password', () => {
    expect(html(<SitePasswordCard c={sp({ status: 'on', saved: true, reauth: 'password_totp' })} onCards={vi.fn()} />)).toContain('int-sp-totp');
    const h = html(<SitePasswordCard c={sp({ status: 'on', saved: true, reauth: 'email' })} onCards={vi.fn()} />);
    expect(h).toContain('Email me a code');
    expect(h).not.toContain('int-sp-nm7-password');
  });

  it('unlocked: Show password and Lock now, still no password until Show', () => {
    const h = html(<SitePasswordCard c={sp({ status: 'on', saved: true, unlockedUntil: Date.now() + 120_000 })} onCards={vi.fn()} />);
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
