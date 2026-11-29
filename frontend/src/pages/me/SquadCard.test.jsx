// Squad invites: nothing while the admin switch is off; the three ready messages carry the invite link in English,
// Telugu and Hindi; Send on WhatsApp is a wa.me link with the text typed in (no number, no contacts); codes earned.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import SQUAD from '../../i18n/squad.json';
import { SquadView, TEMPLATES, inviteLink, inviteText } from './SquadCard';

const on = { on: true, code: 'ASHA7K2M', sent: 4, friendsJoined: 2, monthlyCap: 10, codes: [] };
const draw = (s, lang = 'en', tpl = 'college') => renderToStaticMarkup(<SquadView s={s} lang={lang} tpl={tpl} setTpl={() => {}} onSent={() => {}} />);

describe('Squad invites card', () => {
  it('shows nothing while the switch is off', () => {
    expect(draw({ on: false })).toBe('');
    expect(draw(null)).toBe('');
  });

  it('every template has a message in all three languages, with the invite link', () => {
    for (const lang of ['en', 'te', 'hi']) {
      for (const k of TEMPLATES) {
        expect(SQUAD[lang][`squad.msg.${k}`], `${lang} ${k}`).toBeTruthy();
        const text = inviteText(lang, k, 'ASHA7K2M');
        expect(text).toContain('https://nm7.si/?ref=ASHA7K2M');
        expect(text).not.toContain('{link}');
      }
      expect(Object.keys(SQUAD[lang]).sort()).toEqual(Object.keys(SQUAD.en).sort());
    }
  });

  it('Send on WhatsApp is a wa.me share link with the message only', () => {
    const out = draw(on, 'en', 'team');
    const text = inviteText('en', 'team', 'ASHA7K2M');
    expect(out).toContain(`href="https://wa.me/?text=${encodeURIComponent(text)}"`);
    expect(out).toContain('Invites sent: 4');
    expect(out).toContain('Friends joined: 2');
    expect(inviteLink('AB 1')).toBe('https://nm7.si/?ref=AB%201');
  });

  it('shows the earned codes, and Telugu / Hindi words', () => {
    const out = draw({ ...on, codes: [{ code: 'SQUAD-ABC234', why: 'friend', used: true }] }, 'hi');
    expect(out).toContain('SQUAD-ABC234');
    expect(out).toContain(SQUAD.hi['squad.code.used']);
    expect(out).toContain(SQUAD.hi['squad.send']);
    expect(draw(on, 'te')).toContain(SQUAD.te['squad.title']);
  });
});
