// Squad invites: nothing while the admin switch is off; the three ready messages carry the invite link and the new
// reward (5 extra applications a day for 7 days for both, on the friend's first purchase); Send on WhatsApp is a
// wa.me link with the text typed in (no number, no contacts); each friend's status; the running bonus.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import SQUAD from '../../i18n/squad.json';
import { SquadView, TEMPLATES, inviteLink, inviteText } from './SquadCard';
import { shortDate } from './AutoBonus';

const on = { on: true, code: 'ASHA7K2M', sent: 4, friendsJoined: 2, monthlyCap: 10, friends: [], mine: null, bonus: null };
const draw = (s, lang = 'en', tpl = 'college') => renderToStaticMarkup(<SquadView s={s} lang={lang} tpl={tpl} setTpl={() => {}} onSent={() => {}} />);
const html = (s) => s.replace(/&#x27;/g, "'").replace(/&amp;/g, '&');

describe('Squad invites card', () => {
  it('shows nothing while the switch is off', () => {
    expect(draw({ on: false })).toBe('');
    expect(draw(null)).toBe('');
  });

  it('every template has a message with the invite link and the new reward, and no expert review left', () => {
    for (const k of TEMPLATES) {
      const text = inviteText('en', k, 'ASHA7K2M');
      expect(text).toContain('https://nm7.si/?ref=ASHA7K2M');
      expect(text).toContain('5 extra Auto Apply applications a day for 7 days');
      expect(text).not.toContain('{link}');
    }
    expect(JSON.stringify(SQUAD).toLowerCase()).not.toMatch(/expert|review code|free code/);
    expect(SQUAD.te).toBeUndefined(); // English only (Telugu and Hindi are hidden on the site)
    // Telugu / Hindi fall back to English
    expect(inviteText('te', 'team', 'X')).toBe(inviteText('en', 'team', 'X'));
  });

  it('says the reward plainly, and Send on WhatsApp is a wa.me share link with the message only', () => {
    const out = draw(on, 'en', 'team');
    const text = inviteText('en', 'team', 'ASHA7K2M');
    expect(out).toContain(`href="https://wa.me/?text=${encodeURIComponent(text)}"`);
    expect(html(out)).toContain('you and your friend each get 5 extra applications a day for 7 days');
    expect(out).toContain('Rewards start once payments are live');
    expect(out).toContain('Invites sent: 4');
    expect(out).toContain('Friends joined: 2');
    expect(inviteLink('AB 1')).toBe('https://nm7.si/?ref=AB%201');
  });

  it('shows each friend as Joined / Purchased / Refunded, and a running bonus', () => {
    const friends = [
      { name: 'Ravi', joinedAt: 1, status: 'joined' },
      { name: 'Meena', joinedAt: 2, status: 'purchased' },
      { name: 'Kiran', joinedAt: 3, status: 'refunded' },
    ];
    const until = Date.UTC(2026, 11, 7, 6);
    const out = draw({ ...on, friends, bonus: { extra: 5, until } });
    expect(out).toContain('Ravi · Joined');
    expect(out).toContain('Meena · Purchased - reward given');
    expect(out).toContain('Kiran · Refunded - reward taken back');
    expect(shortDate(until)).toMatch(/7 Dec/);
    expect(out).toContain(`Auto Apply: +5 a day until ${shortDate(until)}`);
    expect(draw(on)).not.toContain('squad-bonus');
  });
});
