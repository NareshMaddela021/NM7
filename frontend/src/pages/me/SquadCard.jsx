// Squad invites (Help & referral): pick a ready message (college batch, old team, anyone), then "Send on WhatsApp"
// opens wa.me with the text typed in; the person picks the friend in WhatsApp. No WhatsApp API, no contacts, and we
// never see the friend's number. The message carries the person's referral link (the same code as Help & referral).
// Each send is counted (POST /api/me/squad/invites). When an invited friend makes their first purchase, both get 5
// extra Auto Apply applications a day for 7 days (taken back on a refund); each friend shows Joined / Purchased /
// Refunded. Behind Admin -> Settings -> Squad invites (OFF by default): while it is off GET /api/me/squad says
// { on: false } and nothing shows. Backend: app/me/squad.py. Strings (English only) live in src/i18n/squad.json.
import { useEffect, useState } from 'react';
import { translate, useLang } from '../../lib/i18n';
import { waShareUrl } from '../../lib/shareLink';
import { http } from '../../services/http';
import SQUAD from '../../i18n/squad.json';
import { MeCard } from './kit';
import { shortDate } from './AutoBonus';
import { IcHeart } from '../../components/icons';

export const TEMPLATES = ['college', 'team', 'general'];

/** The invite link carried by every message. */
export const inviteLink = (code) => `https://nm7.si/?ref=${encodeURIComponent(code || '')}`;

/** The ready message for a template, in the language shown. */
export const inviteText = (lang, template, code) => translate(lang, `squad.msg.${template}`, { link: inviteLink(code) }, SQUAD);

export default function SquadCard() {
  const [, lang] = useLang();
  const [s, setS] = useState(null);
  const [tpl, setTpl] = useState('college');
  useEffect(() => {
    let dead = false;
    http('/api/me/squad').then((x) => { if (!dead) setS(x); }, () => {});
    return () => { dead = true; };
  }, []);
  const onSent = () => {
    http('/api/me/squad/invites', { method: 'POST', body: { template: tpl } })
      .then((r) => setS((x) => ({ ...x, sent: r.sent })), () => {});
  };
  return <SquadView s={s} lang={lang} tpl={tpl} setTpl={setTpl} onSent={onSent} />;
}

/** The card itself (nothing while the switch is off). */
export function SquadView({ s, lang, tpl, setTpl, onSent }) {
  const t = (k, v) => translate(lang, k, v, SQUAD);
  if (!s?.on) return null;
  const text = inviteText(lang, tpl, s.code);
  return (
    <MeCard className="mcard-accent" icon={<IcHeart />} title={t('squad.title')} sub={t('squad.sub')} testid="squad-card">
      <span className="small" data-testid="squad-reward">{t('squad.reward')}</span>
      <span className="xs muted">{t('squad.paysOff')}</span>
      {s.bonus && <span className="small" data-testid="squad-bonus"><strong>{t('squad.bonus', { n: s.bonus.extra, date: shortDate(s.bonus.until) })}</strong></span>}
      <fieldset className="row g8" style={{ border: 0, padding: 0, margin: 0, flexWrap: 'wrap' }}>
        <legend className="small muted">{t('squad.pick')}</legend>
        {TEMPLATES.map((k) => (
          <label key={k} className="row g4 small">
            <input type="radio" name="squad-tpl" value={k} checked={tpl === k} onChange={() => setTpl(k)} data-testid={`squad-tpl-${k}`} />
            {t(`squad.tpl.${k}`)}
          </label>
        ))}
      </fieldset>
      <p className="small muted" style={{ overflowWrap: 'anywhere' }} data-testid="squad-text">{text}</p>
      <a className="btn btn-signal" style={{ alignSelf: 'flex-start' }} href={waShareUrl(text)} target="_blank" rel="noopener noreferrer" onClick={onSent} data-testid="squad-send">{t('squad.send')}</a>
      <span className="xs muted" data-testid="squad-counts">{t('squad.sent', { n: s.sent })} · {t('squad.joined', { n: s.friendsJoined })}</span>
      {s.friends?.length > 0 && (
        <div className="stack g4" data-testid="squad-friends">
          <strong className="small">{t('squad.friends')}</strong>
          <ul className="mlist">
            {s.friends.map((f, i) => (
              <li key={`${f.name}-${f.joinedAt}-${i}`} className="small" data-testid="squad-friend">{f.name} · {t(`squad.st.${f.status}`)}</li>
            ))}
          </ul>
        </div>
      )}
      {s.mine && <span className="xs muted" data-testid="squad-mine">{t('squad.mine', { status: t(`squad.st.${s.mine}`) })}</span>}
      <span className="xs faint">{t('squad.fine', { n: s.monthlyCap })}</span>
    </MeCard>
  );
}
