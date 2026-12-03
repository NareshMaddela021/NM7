// Integrations step E1: the Google / Microsoft cards (consent tick before Connect, read-only and job-mail-only words,
// connected state with last sync, Sync now and Disconnect, paused, the Microsoft removal link) and the control centre
// (what is connected, settings, "not selected" mails the person decides on, interviews added only by a tap, the
// activity downloads, Delete all behind a typed confirm). No emoji anywhere.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { readFileSync } from 'node:fs';
import { BACK_ERRORS, ControlCard, E1_CARDS, InterviewRow, ProviderCard } from './IntegrationsConnect';
import { CARD_REGISTRY, IntegrationCard } from './MeIntegrations';

const html = (el) => renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>);
const consents = {
  mail: { purpose: 'gmail_read', title: 'Gmail', text: 'Nm7 connects to your Gmail with read-only access. We keep job mails for 180 days.' },
  calendar: { purpose: 'google_calendar', title: 'Google Calendar', text: 'When you tap Add to calendar, Nm7 adds one event.' },
};
const google = (over) => ({
  key: 'google', title: 'Gmail and Google Calendar', line: 'Read-only, job mail only.', status: 'off', paused: false,
  names: { mail: 'Gmail', calendar: 'Google Calendar' }, consents, keepDays: 180, removeAccessLink: '',
  connections: { mail: { connected: false }, calendar: { connected: false } }, ...over,
});
const control = (over) => ({
  key: 'control', title: 'Control centre', line: 'What is connected.', status: 'on',
  connected: [{ provider: 'google', kind: 'mail', name: 'Gmail', connected: true, account: 'me@gmail.com', status: 'ok', lastSyncAt: 1764500000000 }],
  address: { on: false, address: '' }, settings: { trackerSync: true, calendarAuto: false }, calendars: [], mails: 3,
  suggestions: [], interviews: [], ...over,
});
const iv = { id: 'm:1', company: 'Acme', subject: 'Interview invitation', from: 'hr@acme.com', at: 1764500000000, when: 1764740000000, prepLink: 'https://nm7.si/me/practice', added: {} };

describe('Integrations step E1 cards', () => {
  it('registers the Google, Microsoft and control centre cards; "soon" stays Coming soon with no buttons', () => {
    for (const k of ['google', 'microsoft', 'control']) expect(CARD_REGISTRY[k]).toBe(E1_CARDS[k]);
    const h = html(<IntegrationCard c={{ key: 'google', title: 'Gmail and Google Calendar', line: 'x', status: 'soon' }} />);
    expect(h).toContain('Coming soon');
    expect(h).not.toContain('<button');
  });

  it('off: each connection shows its own consent text, and Connect is disabled until it is ticked', () => {
    const h = html(<ProviderCard c={google()} />);
    expect(h).toContain('data-testid="int-google-mail-agree"');
    expect(h).toContain('data-testid="int-google-calendar-agree"');
    expect(h).toContain('read-only access');
    expect(h).toContain('Read-only. Job mail only.');
    expect(h).toMatch(/<button[^>]*disabled=""[^>]*data-testid="int-google-mail-connect"/);
    expect(h).toContain('Job mails are kept 180 days.');
  });

  it('connected: the account, the last sync with kept / skipped counts, Sync now and Disconnect', () => {
    const c = google({ status: 'on', connections: {
      mail: { connected: true, account: 'me@gmail.com', status: 'ok', lastSyncAt: 1764500000000, lastSync: { stored: 2, skipped: 9, moved: 1 } },
      calendar: { connected: false } } });
    const h = html(<ProviderCard c={c} />);
    expect(h).toContain('me@gmail.com');
    expect(h).toContain('2 job mails kept, 9 other mails skipped');
    expect(h).toContain('data-testid="int-google-mail-sync"');
    expect(h).toContain('data-testid="int-google-mail-off"');
    expect(h).toContain('data-testid="int-google-calendar-agree"');
  });

  it('expired: Reconnect; paused: only Disconnect; Microsoft: the link to remove access', () => {
    const exp = html(<ProviderCard c={google({ status: 'on', connections: { mail: { connected: true, status: 'expired' }, calendar: { connected: false } } })} />);
    expect(exp).toContain('Reconnect needed');
    expect(exp).toContain('int-google-mail-reconnect');
    const paused = html(<ProviderCard c={google({ status: 'on', paused: true, connections: { mail: { connected: true, status: 'ok' }, calendar: { connected: false } } })} />);
    expect(paused).toContain('int-google-paused');
    expect(paused).not.toContain('int-google-mail-sync');
    expect(paused).not.toContain('int-google-calendar-connect');
    expect(paused).toContain('int-google-mail-off');
    const ms = html(<ProviderCard c={google({ key: 'microsoft', removeAccessLink: 'https://account.live.com/consent/Manage' })} />);
    expect(ms).toContain('https://account.live.com/consent/Manage');
  });

  it('control centre: what is connected with last sync and one-tap disconnect, settings, downloads, delete all', () => {
    const h = html(<ControlCard c={control()} />);
    expect(h).toContain('data-testid="int-connected-google-mail"');
    expect(h).toContain('me@gmail.com');
    expect(h).toContain('Last sync');
    expect(h).toContain('data-testid="int-disconnect-google-mail"');
    expect(h).toContain('data-testid="int-tracker-sync" checked=""');
    expect(h).toContain('is never marked for you');
    expect(h).toMatch(/href="[^"]*\/api\/me\/integrations\/activity\?format=csv"/);
    expect(h).toMatch(/href="[^"]*\/api\/me\/integrations\/activity\?format=json"/);
    expect(h).toContain('data-testid="int-delete-all"');
    expect(h).not.toContain('int-delete-all-yes'); // the confirm (type DELETE) only after the first tap
  });

  it('"not selected" mails wait for the person; interviews are added only by a tap on a connected calendar', () => {
    const h = html(<ControlCard c={control({ suggestions: [{ key: 'a1', company: 'Acme', role: 'Analyst', subject: 'Your application' }], interviews: [iv] })} />);
    expect(h).toContain('Mark as not selected');
    expect(h).toContain('Connect Google Calendar or Outlook calendar');
    expect(h).not.toContain('int-interview-add-');
    const row = html(<InterviewRow iv={iv} calendars={['google', 'microsoft']} busy={false} onAdd={() => {}} />);
    expect(row).toContain('Add to Google Calendar');
    expect(row).toContain('Add to Outlook calendar');
    expect(row).toContain('Prepare for it');
    const added = html(<InterviewRow iv={{ ...iv, added: { google: { link: 'https://calendar.google.com/x' } } }} calendars={['google']} busy={false} onAdd={() => {}} />);
    expect(added).toContain('Added to Google Calendar');
    expect(added).not.toContain('int-interview-add-google');
  });

  it('errors coming back from Google / Microsoft are plain words; no emoji in the file', () => {
    expect(BACK_ERRORS.cancelled).toMatch(/Nothing was connected/);
    const src = readFileSync(new URL('./IntegrationsConnect.jsx', import.meta.url), 'utf8');
    expect(src).not.toMatch(/\p{Extended_Pictographic}/u);
  });
});
