// Auto Apply 2.0 > Email > WhatsApp updates: the consent and code steps, on / stopped states, and the three languages.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { WhatsAppUpdatesView } from './WhatsAppUpdates';
import { WA_STRINGS } from './waStrings';

const base = {
  on: false, consent: 'not_given', consentText: 'Nm7 sends WhatsApp messages to the number you proved with a code.', phone: '', pending: '',
  profilePhone: '+91 •••••12345', verifiedAt: null, optedOutAt: null, lang: 'en',
  langs: [{ key: 'en', label: 'English' }, { key: 'hi', label: 'Hindi' }, { key: 'te', label: 'Telugu' }],
  quiet: { from: '21:00', to: '09:00' }, perDay: 3,
};
const f0 = { phone: '', lang: 'en', agree: false, code: '' };
const noop = () => {};
const draw = (d, extra = {}) => renderToStaticMarkup(
  <WhatsAppUpdatesView d={{ ...base, ...d }} f={f0} setF={noop} busy={false} err="" onSend={noop} onVerify={noop} onToggle={noop} onWithdraw={noop} {...extra} />,
);

describe('WhatsApp updates card', () => {
  it('asks for consent first: the text, the box, and Send stays off until ticked', () => {
    const out = draw({});
    expect(out).toContain('number you proved with a code');
    expect(out).toContain('data-testid="wa-agree"');
    expect(out).toMatch(/<button[^>]*disabled=""[^>]*data-testid="wa-send"/);
    expect(out).toContain('9 PM');
    expect(out).toContain('Nothing is sent to a company until you tap Approve');
    expect(out).not.toContain('data-testid="wa-withdraw"');
  });
  it('after the code was sent: the code box', () => {
    const out = draw({ consent: 'granted', pending: '+91 •••••12345' });
    expect(out).toContain('data-testid="wa-code"');
    expect(out).toContain('6-digit code to +91 •••••12345');
    expect(out).toContain('data-testid="wa-withdraw"');
  });
  it('on, and stopped with STOP', () => {
    expect(draw({ consent: 'granted', on: true, phone: '+91 •••••12345', verifiedAt: 1 })).toContain('On for +91 •••••12345');
    const out = draw({ consent: 'granted', verifiedAt: 1, optedOutAt: Date.UTC(2026, 10, 2) });
    expect(out).toContain('You said STOP');
    expect(out).toContain('data-testid="wa-on-again"');
  });
  it('Telugu and Hindi have every English string, and the error shows', () => {
    for (const l of ['te', 'hi']) expect(Object.keys(WA_STRINGS[l]).sort()).toEqual(Object.keys(WA_STRINGS.en).sort());
    expect(draw({}, { lang: 'te' })).toContain('WhatsApp అప్‌డేట్‌లు');
    expect(draw({}, { lang: 'hi' })).toContain('WhatsApp अपडेट');
    expect(draw({}, { err: 'That code is wrong or expired.' })).toContain('role="alert"');
  });
});
