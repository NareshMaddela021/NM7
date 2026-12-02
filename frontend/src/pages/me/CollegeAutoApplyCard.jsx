// The college default on the student's dashboard (Drive and Campus colleges): Auto Apply 2.0 set up in "Approve
// each", and a skill-check prompt. Nothing is turned on for the student: until they consent, the card shows the
// consent words and one button, "Turn on Auto Apply (you approve each)"; their own tap is the consent. Nothing shows
// while Auto Apply 2.0 is hidden from this person (the launch switch), or when their college turned the default off.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useLang } from '../../lib/i18n';
import { LIVE } from '../../lib/auth';
import { http } from '../../services/http';
import { IcCheckCircle, IcCap } from '../../components/icons';
import { ct, splitRoles } from './collegeAutoStrings';

/** The card from GET /api/me/college-auto-apply (pure, so tests can draw every state). */
export function CollegeAutoApplyView({ d, lang = 'en', roles = '', setRoles = () => {}, busy = false, err = '', onTurnOn = () => {} }) {
  const t = ct(lang);
  if (!d?.show) return null;
  const needRoles = !d.roles?.length;
  const ready = !needRoles || splitRoles(roles).length > 0;
  return (
    <div className="row g16" style={{ alignItems: 'stretch' }}>
    <section className="mcard" style={{ flex: '1 1 300px' }} aria-labelledby="ca-h" data-testid="college-auto-apply">
      <header className="mcard-h">
        <span className="mcard-ic" aria-hidden="true"><IcCap /></span>
        <span className="mcard-ht">
          <h2 id="ca-h" className="mcard-title">{d.on ? t('ca.onTitle') : t('ca.title', { college: d.college })}</h2>
          <span className="mcard-sub">{d.on ? t('ca.onSub') : t('ca.sub')}</span>
        </span>
      </header>
      {d.on ? (
        <Link to="/me/auto-apply/v2" className="btn btn-outline btn-sm" style={{ alignSelf: 'flex-start', minHeight: 44 }} data-testid="ca-open"><IcCheckCircle size={16} /> {t('ca.open')}</Link>
      ) : !d.gate?.ok ? (
        <div className="stack g8">
          <span className="small" data-testid="ca-gate">{t('ca.gate', { score: d.gate?.score ?? 0, need: d.gate?.need ?? 60 })}</span>
          <Link to="/me/ats" className="btn btn-outline btn-sm" style={{ alignSelf: 'flex-start', minHeight: 44 }}>{t('ca.fix')}</Link>
        </div>
      ) : (
        <form className="stack g8" onSubmit={(e) => { e.preventDefault(); if (ready && !busy) onTurnOn(); }}>
          {needRoles && (
            <label className="stack g4 small">
              <span>{t('ca.roles')}</span>
              <input className="input" value={roles} onChange={(e) => setRoles(e.target.value)} placeholder={t('ca.rolesPh')} maxLength={300} data-testid="ca-roles" />
            </label>
          )}
          <span className="small" data-testid="ca-consent"><strong>{t('ca.consentLead')}</strong> {d.consentText}</span>
          <button type="submit" className="btn btn-signal" style={{ alignSelf: 'flex-start', minHeight: 44 }} disabled={busy || !ready} data-testid="ca-turn-on">{busy ? t('ca.turning') : t('ca.turnOn')}</button>
          {err && <span className="small" role="alert" style={{ color: 'var(--danger, #b42318)' }}>{err}</span>}
        </form>
      )}
      <div className="stack g4" style={{ borderTop: '1px solid var(--border)', paddingTop: 12 }} data-testid="ca-skills">
        <strong className="small">{t('ca.skillsTitle')}</strong>
        <span className="small">{d.skills?.passed ? t('ca.skillsSome', { n: d.skills.passed }) : t('ca.skillsNone')}</span>
        <Link to="/me/skill-checks" className="btn btn-outline btn-sm" style={{ alignSelf: 'flex-start', minHeight: 44 }}>{t('ca.skillsGo')}</Link>
      </div>
      <span className="xs muted">{t('ca.privacy')}</span>
    </section>
    </div>
  );
}

export default function CollegeAutoApplyCard() {
  const [, lang] = useLang();
  const [d, setD] = useState(null);
  const [roles, setRoles] = useState('');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  useEffect(() => { if (LIVE) http('/api/me/college-auto-apply').then(setD, () => {}); }, []);
  const onTurnOn = async () => {
    setBusy(true); setErr('');
    try {
      setD(await http('/api/me/college-auto-apply/turn-on', { method: 'POST', body: { agree: true, roles: splitRoles(roles) } }));
    } catch (e) {
      setErr(e?.message || ct(lang)('ca.err'));
    } finally { setBusy(false); }
  };
  return <CollegeAutoApplyView d={d} lang={lang} roles={roles} setRoles={setRoles} busy={busy} err={err} onTurnOn={onTurnOn} />;
}
