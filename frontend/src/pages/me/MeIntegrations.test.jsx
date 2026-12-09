// The Integrations page: five cards in order; "Coming soon" cards have no buttons; the address card's three states
// (consent tick before Turn on, the address with Copy and Turn off, confirm your email first); a verification mail's
// link is shown for the person to tap; the hard rules panel; the sidebar item next to Auto Apply.
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { AddressCard, CARD_REGISTRY, DEFAULT_CARDS, MeIntegrationsView, RULES } from './MeIntegrations';
import { ME_NAV, meGroups } from './MeLayout';

const html = (el) => renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>);
const noop = { busy: false, onOn: vi.fn(), onOff: vi.fn(), onCopy: vi.fn() };
const address = (over) => ({
  ...DEFAULT_CARDS[0], status: 'off', on: false, address: '', emailConfirmed: true, forwardTo: 'sai@example.com', keepDays: 180,
  consent: { purpose: 'apply_address', title: 'Nm7 application address', text: 'You get your own address. We keep the mails for 180 days.' }, mails: [], ...over,
});

describe('Integrations page', () => {
  it('shows the cards in order, all "Coming soon" without buttons by default, and the rules panel', () => {
    expect(DEFAULT_CARDS.map((c) => c.key)).toEqual(['address', 'site_password', 'chrome_helper', 'platforms', 'sources', 'profile_import', 'smart_reply']);
    const h = html(<MeIntegrationsView cards={DEFAULT_CARDS} {...noop} />);
    for (const c of DEFAULT_CARDS) {
      expect(h).toContain(`data-testid="int-card-${c.key}"`);
      expect(h).toContain(`data-testid="int-soon-${c.key}"`);
    }
    expect(h.match(/Coming soon/g)).toHaveLength(DEFAULT_CARDS.length);
    expect(h).not.toContain('<button');
    expect(h).toContain('What Nm7 does');
    expect(h).toContain('What Nm7 never does');
    expect(h).toContain('You can take it back');
    expect(RULES.never.join(' ')).toMatch(/password/);
    expect(RULES.never.join(' ')).toMatch(/CAPTCHA/);
    expect(RULES.never.join(' ')).toMatch(/link/);
  });

  it('a later step adds a live card through the registry; unknown or "soon" cards stay "Coming soon"', () => {
    expect(Object.keys(CARD_REGISTRY)).toEqual(['address', 'site_password', 'chrome_helper', 'platforms', 'sources', 'google', 'microsoft', 'control', 'profile_import', 'smart_reply']);
    const h = html(<MeIntegrationsView cards={[{ key: 'new_thing', title: 'New thing', line: 'x', status: 'on' }]} {...noop} />);
    expect(h).toContain('int-soon-new_thing');
  });

  it('address off: the consent text and a tick before Turn on (disabled until ticked)', () => {
    const h = html(<AddressCard c={address()} {...noop} />);
    expect(h).toContain('data-testid="int-address-agree"');
    expect(h).toContain('180 days');
    expect(h).toMatch(/<button[^>]*disabled=""[^>]*data-testid="int-address-on"/);
    expect(h).not.toContain('int-address-copy');
  });

  it('address off with an unconfirmed email: asks to confirm it first, no Turn on', () => {
    const h = html(<AddressCard c={address({ emailConfirmed: false })} {...noop} />);
    expect(h).toContain('int-address-confirm');
    expect(h).not.toContain('int-address-on');
  });

  it('address on: the address, Copy, Turn off and the mails, with a verify link to tap (never opened by Nm7)', () => {
    const mails = [
      { id: 'm1', subject: 'Please verify your email', from: 'no-reply@orbit.example', fromName: 'Orbit', at: 1, label: 'task', verifyLink: 'https://careers.orbit.example/verify?t=1', forwarded: true, snippet: 'Welcome' },
      { id: 'm2', subject: 'Interview', from: 'hr@orbit.example', fromName: '', at: 2, label: 'interview', verifyLink: '', forwarded: true, snippet: '' },
    ];
    const h = html(<AddressCard c={address({ status: 'on', on: true, address: 'sai.x7k2@apply.nm7.si', mails })} {...noop} />);
    expect(h).toContain('sai.x7k2@apply.nm7.si');
    expect(h).toContain('data-testid="int-address-copy"');
    expect(h).toContain('data-testid="int-address-off"');
    expect(h.match(/data-testid="int-mail"/g)).toHaveLength(2);
    expect(h).toContain('Open this link to verify');
    expect(h).toMatch(/href="https:\/\/careers\.orbit\.example\/verify\?t=1" target="_blank" rel="noopener noreferrer nofollow"/);
    expect(h.match(/int-mail-verify/g)).toHaveLength(1);
    expect(h).toContain('Interview');
  });

  it('a verify link that is not https is not shown', () => {
    const mails = [{ id: 'm1', subject: 'Verify', from: 'a@b.example', at: 1, label: 'task', verifyLink: 'javascript:alert(1)' }];
    const h = html(<AddressCard c={address({ status: 'on', on: true, address: 'a.b2c3@apply.nm7.si', mails })} {...noop} />);
    expect(h).not.toContain('javascript:');
    expect(h).not.toContain('int-mail-verify');
  });

  it('the sidebar has Integrations in Jobs automation, after Auto Apply and its results, for job seekers and students', () => {
    expect(ME_NAV.find(([k]) => k === 'integrations')[1]).toBe('/me/integrations');
    for (const student of [false, true]) {
      const jobs = meGroups(student).find(([g]) => g === 'Jobs automation')[1];
      expect(jobs.slice(0, 3)).toEqual(['auto', 'autoresults', 'integrations']);
    }
  });
});
