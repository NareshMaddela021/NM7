// Integrations, step E2: the Profile import card (three ways in, the consent tick first, a preview with one tick per
// change and nothing written before "Add the ticked changes") and "Draft a reply" (only on email replies while it is
// on; the draft is editable and only the Send tap sends it; no auto-send anywhere).
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { ProfileImportView } from './ProfileImportCard';
import { SmartReplyBox, SmartReplyCard, canDraft } from './SmartReply';
import { Entry } from './AutoApplyReplies';
import { IntegrationCard } from './MeIntegrations';

const html = (el) => renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>);
const card = (over) => ({ key: 'profile_import', title: 'Profile import', line: 'x', status: 'on', hasConsent: false, consent: { text: 'You can fill your resume. Kept 1 day. Nm7 never asks for your passwords.' }, ...over });
const fns = { setAgree: vi.fn(), onFile: vi.fn(), onGithub: vi.fn(), onTick: vi.fn(), onApply: vi.fn(), onDiscard: vi.fn() };
const view = (over) => html(<ProfileImportView c={card()} agree={false} busy={false} error="" preview={null} ticked={[]} done="" {...fns} {...over} />);

describe('Profile import card', () => {
  it('first time: the consent text with a tick, and the three ways in are disabled until it is ticked', () => {
    const h = view();
    expect(h).toContain('data-testid="pi-agree"');
    expect(h).toContain('passwords');
    expect(h).toMatch(/<input type="file"[^>]*disabled=""[^>]*data-testid="pi-linkedin-input"/);
    expect(h).toMatch(/<input type="file"[^>]*disabled=""[^>]*data-testid="pi-naukri-input"/);
    expect(h).toMatch(/<button type="submit"[^>]*disabled=""[^>]*data-testid="pi-github"/);
    expect(h).not.toMatch(/password"/); // never a password field
    expect(h).not.toMatch(/type="password"/);
  });

  it('after the consent: LinkedIn PDF, Naukri file (pdf, doc, docx, text) and a GitHub username', () => {
    const h = view({ c: card({ hasConsent: true }) });
    expect(h).not.toContain('pi-agree');
    expect(h).toMatch(/accept="application\/pdf,.pdf"[^>]*data-testid="pi-linkedin-input"/);
    expect(h).toMatch(/accept="[^"]*\.doc,\.docx,\.txt[^"]*"/);
    expect(h).toContain('data-testid="pi-github-user"');
    expect(h).toContain('Only your public profile and public repositories');
  });

  it('the preview: one tick per change, what is there now for a replacement, and nothing written before confirm', () => {
    const preview = { id: 'p1', sourceText: 'GitHub', resume: { title: 'Main' }, changes: [
      { key: 'headline', label: 'Headline', kind: 'set', current: 'Old headline', proposed: 'New headline', replaces: true },
      { key: 'skills', label: 'Skills', kind: 'add', items: ['Go', 'Rust'] },
    ] };
    const h = view({ c: card({ hasConsent: true }), preview, ticked: ['skills'] });
    expect(h.match(/data-testid="pi-change"/g)).toHaveLength(2);
    expect(h).toContain('Now: Old headline');
    expect(h).toContain('Change to: New headline');
    expect(h).toContain('Add 2 skills: Go, Rust');
    expect(h).toMatch(/<input type="checkbox"[^>]*data-testid="pi-tick-skills"/);
    expect(h).toContain('data-testid="pi-tick-headline"/>'); // not ticked
    expect(h).toContain('data-testid="pi-tick-skills" checked=""');
    expect(h).toContain('Nothing changes until you confirm');
    expect(h).toContain('data-testid="pi-apply"');
    expect(view({ c: card({ hasConsent: true }), preview, ticked: [] })).toMatch(/disabled=""[^>]*data-testid="pi-apply"/);
  });

  it('is drawn through the integrations registry when live', () => {
    expect(html(<IntegrationCard c={card({ hasConsent: true })} />)).toContain('data-testid="int-card-profile_import"');
    expect(html(<IntegrationCard c={card({ status: 'soon' })} />)).toContain('int-soon-profile_import');
  });
});

const smart = (over) => ({ status: 'on', hasConsent: true, perDay: 10, sentToday: 0, consent: { text: 'Nothing is sent until you check it and tap Send.' }, ...over });
const mail = (over) => ({ id: 'r:m1', source: 'email', company: 'Orbit', subject: 'Your application', from: 'priya@orbit.example', fromName: 'Priya', text: 'Hi', at: 1, replyLabel: 'conversation', kind: 'question', kindText: 'A question for you', ...over });

describe('Draft a reply', () => {
  it('shows only on email replies while it is on (never on status updates, never while "soon")', () => {
    expect(canDraft(smart(), mail())).toBe(true);
    expect(canDraft(smart(), mail({ source: 'status' }))).toBe(false);
    expect(canDraft(smart({ status: 'soon' }), mail())).toBe(false);
    expect(canDraft(null, mail())).toBe(false);
    const row = (s, e) => html(<ul><Entry e={e} smart={s} onSmart={vi.fn()} onOpen={vi.fn()} onRead={vi.fn()} onLabel={vi.fn()} onNotSelected={vi.fn()} /></ul>);
    expect(row(smart(), mail())).toContain('data-testid="sr-open"');
    expect(row(smart(), mail())).toContain('Draft a reply');
    expect(row(null, mail())).not.toContain('sr-open');
    expect(row(smart(), mail({ source: 'status', status: 'viewed' }))).not.toContain('sr-open');
    expect(row(smart(), mail({ answered: true }))).toContain('You answered this mail from Nm7.');
  });

  it('the draft is editable and only the Send button sends it; it says where it goes', () => {
    const draft = { id: 'm1', to: 'priya@orbit.example', toName: 'Priya', subject: 'Re: Your application', body: 'Dear Priya,\n\nThank you.\n\nKind regards,\nSai', source: 'ai', note: '' };
    const h = html(<SmartReplyBox e={mail()} smart={smart()} initial={draft} />);
    expect(h).toMatch(/<textarea[^>]*data-testid="sr-body"[^>]*>Dear Priya,/);
    expect(h).toContain('Nothing is sent until you tap Send');
    expect(h).toContain('to priya@orbit.example only');
    expect(h).toContain('data-testid="sr-send"');
    expect(h).toContain('Re: Your application');
    expect(h).not.toMatch(/auto.?send/i);
  });

  it('the card: what it does, today\'s count, and turning it off; no auto-send setting', () => {
    const c = { key: 'smart_reply', title: 'Draft replies', line: 'x', ...smart({ sentToday: 2, keepDays: 180 }) };
    const h = html(<SmartReplyCard c={c} />);
    expect(h).toContain('Sent today: 2 of 10');
    expect(h).toContain('data-testid="sr-off"');
    expect(h).toContain('never writes to a company that didn’t write to you first');
    expect(h).not.toMatch(/auto.?send|type="checkbox"/i);
    expect(html(<SmartReplyCard c={{ ...c, status: 'off', hasConsent: false }} />)).toContain('sr-first');
  });
});
