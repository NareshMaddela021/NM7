// PR D1: the dashboard Home's own parts. Placement readiness (block 2): one headline score from the college readiness
// engine (GET /api/me/readiness, backend app/college/readiness.py, the same numbers a college sees when the student
// shares), its five parts (Coding, SQL, Aptitude, Resume, Interview) and the weakest part as the next step; "See
// details" holds Level, Resume health, Job match, Skill check and Points (they load only when opened). The full card
// (where points came from, plans from the college, sharing) is on My progress. Also "What do the scores mean?" (on My
// progress now). Links to a page Admin switched Off are left out (menuContext.js).
import { Suspense, lazy, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { activeResume, openInBuilder, useMe } from '../../lib/customerStore';
import { atsScore } from '../../lib/atsScore';
import { useJobProfile } from '../../lib/profileStore';
import { profileCompleteness } from '../../lib/jobProfile';
import { LIVE } from '../../lib/auth';
import { http } from '../../services/http';
import { useLang } from '../../lib/i18n';
import { IcArrowRight, IcTarget } from '../../components/icons';
import { useLinkOff } from './menuContext';
import { rt } from './readinessStrings';

const LevelCard = lazy(() => import('./LevelCard'));
const HealthCard = lazy(() => import('./HealthCard'));

/** The five parts in the order they are shown, and where each one's next step opens. */
export const PARTS = ['coding', 'sql', 'aptitude', 'resume', 'interview'];
export const PART_NAME = { coding: 'Coding', sql: 'SQL', aptitude: 'Aptitude', resume: 'Resume', interview: 'Interview' };
export const NEXT_STEP = {
  coding: '/me/practice/coding',
  sql: '/me/practice/sql',
  aptitude: '/me/practice/aptitude',
  resume: '/me/ats',
  interview: '/me/interviews',
};

/** The five parts from the readiness answer, in PARTS order: [{ key, name, score }] (score null: not enough data). */
export function partsOf(d) {
  const byKey = Object.fromEntries((d?.skills || []).map((s) => [s.key, s]));
  return PARTS.map((k) => ({ key: k, name: PART_NAME[k], score: Number.isFinite(byKey[k]?.score) ? byKey[k].score : null }));
}

/** The weakest part: one with no score yet comes first (it needs practice to get one), else the lowest score; ties
 * go by PARTS order. `skip(key)`: parts whose next step can't be opened (Admin switched that page Off). */
export function weakestPart(parts, skip = () => false) {
  const open = parts.filter((p) => !skip(p.key));
  if (!open.length) return null;
  return open.reduce((w, p) => {
    if (w.score === null) return w;
    if (p.score === null) return p;
    return p.score < w.score ? p : w;
  });
}

/** The block (pure, so tests can draw every state). d: GET /api/me/readiness (null: loading or not live). */
export function PlacementReadinessView({ d, lang = 'en', details = null, onOpen }) {
  const t = rt(lang);
  const linkOff = useLinkOff();
  const parts = partsOf(d);
  const overall = Number.isFinite(d?.overall?.score) ? d.overall.score : null;
  const weak = weakestPart(parts, (k) => linkOff(NEXT_STEP[k]));
  return (
    <section className="mcard stack g12" aria-labelledby="home-rd-h" data-testid="home-readiness">
      <header className="mcard-h">
        <span className="mcard-ic" aria-hidden="true"><IcTarget /></span>
        <span className="mcard-ht">
          <h2 id="home-rd-h" className="mcard-title">{t('rd.title')}</h2>
          <span className="mcard-sub">{t('rd.home.sub')}</span>
        </span>
      </header>
      <div className="row g16 home-rd-top">
        <span className="stack g2">
          <strong className="home-rd-score" data-testid="home-rd-score" aria-label={t('rd.home.score')}>{overall === null ? '-' : overall}</strong>
          {overall !== null && d?.overall?.label && <span className="xs muted" data-testid="home-rd-band">{d.overall.label}</span>}
        </span>
        <ul className="home-rd-parts" aria-label={t('rd.title')}>
          {parts.map((p) => (
            <li key={p.key} className="home-rd-part" data-testid={`home-rd-${p.key}`} data-weak={weak?.key === p.key || undefined}>
              <span className="xs muted">{p.name}</span>
              <strong>{p.score === null ? '-' : p.score}</strong>
              <span className="home-rd-bar" aria-hidden="true"><span style={{ width: `${p.score || 0}%` }} /></span>
            </li>
          ))}
        </ul>
      </div>
      {overall === null && <span className="xs muted">{t('rd.home.noScore')}</span>}
      {weak && (
        <div className="row between g8 home-rd-next" data-testid="home-rd-next">
          <span className="small">{t('rd.home.weakest', { part: weak.name })}</span>
          <Link className="btn btn-signal btn-sm" style={{ minHeight: 44 }} to={NEXT_STEP[weak.key]} data-testid="home-rd-next-go">{t('rd.home.next', { thing: t(`rd.next.${weak.key}`) })}<IcArrowRight size={16} /></Link>
        </div>
      )}
      <details className="small" data-testid="home-rd-details" onToggle={(e) => onOpen?.(e.currentTarget.open)}>
        <summary><strong>{t('rd.home.details')}</strong></summary>
        {details}
      </details>
    </section>
  );
}

/** "See details": Level, Resume health, Job match, Skill check and Points. */
export function ReadinessDetails({ d, sk, lang = 'en' }) {
  const t = rt(lang);
  const linkOff = useLinkOff();
  const n = sk?.verified?.length || 0;
  return (
    <div className="stack g12 home-rd-more" style={{ marginTop: 12 }} data-testid="home-rd-more">
      <div className="stack g4" data-testid="home-rd-level"><strong>{t('rd.home.level')}</strong><Suspense fallback={null}><LevelCard /></Suspense></div>
      <div className="stack g4" data-testid="home-rd-health"><strong>{t('rd.home.health')}</strong><Suspense fallback={null}><HealthCard /></Suspense></div>
      {!linkOff('/me/ats') && (
        <div className="stack g4" data-testid="home-rd-match">
          <strong>{t('rd.home.match')}</strong>
          <span>{t('rd.home.matchLine')} <Link to="/me/ats">{t('rd.home.matchGo')}</Link></span>
        </div>
      )}
      <div className="stack g4" data-testid="home-rd-skill">
        <strong>{t('rd.home.skill')}</strong>
        <span>
          {sk?.v2 && n ? `Skill verified: ${sk.verified.join(', ')}.` : sk && !sk.failed && sk.taken ? `${sk.taken} taken${sk.best != null ? `, best score ${sk.best}` : ''}.` : 'A 15-minute test and a short real-work task. Pass both and companies hiring now see a Skill verified badge.'}
          {!linkOff('/me/skill-checks') && <> <Link to="/me/skill-checks">{n ? 'Verify another skill' : 'Get skill verified'}</Link></>}
        </span>
      </div>
      <div className="stack g4" data-testid="home-rd-points">
        <strong>{t('rd.home.points')}</strong>
        <span>{t('rd.points')}: {d?.points?.total ?? 0} · {t('rd.week')}: {d?.points?.week ?? 0} · {t('rd.streak')}: {t('rd.days', { n: d?.streak?.current ?? 0 })}</span>
      </div>
      {!linkOff('/me/progress') && <Link to="/me/progress" data-testid="home-rd-all">{t('rd.home.more')}</Link>}
    </div>
  );
}

/** Skill checks taken, the best score and the "Skill verified" badges, from the person's own results (Vetting V2);
 * nothing until it has loaded (and only once asked for). */
export function useSkillChecks(on = true) {
  const [d, setD] = useState(null);
  useEffect(() => {
    if (!on || !LIVE) return;
    http('/api/me/skill-checks').then((x) => {
      const v2 = Array.isArray(x?.roles); // the old catalog ({ skills }) while vetting is hidden from this person
      const roles = (v2 ? x.roles : x?.skills) || [];
      const done = roles.map((k) => k.last).filter((l) => l?.done);
      const verified = v2 ? roles.filter((k) => k.verified && !k.verified.expired).map((k) => k.role) : [];
      setD({ v2, taken: done.length, best: done.length ? Math.max(...done.map((l) => l.score || 0)) : null, verified });
    }, () => setD({ failed: true }));
  }, [on]);
  return d;
}

/** Block 2 on Home: the student's Placement readiness (live only; the preview build shows the empty block). */
export function PlacementReadiness() {
  const [, lang] = useLang();
  const [d, setD] = useState(null);
  const [open, setOpen] = useState(false);
  const sk = useSkillChecks(open);
  useEffect(() => {
    if (!LIVE) return undefined;
    let live = true;
    http('/api/me/readiness').then((x) => live && setD(x), () => live && setD(null));
    return () => { live = false; };
  }, []);
  return <PlacementReadinessView d={d} lang={lang} onOpen={setOpen} details={open ? <ReadinessDetails d={d} sk={sk} lang={lang} /> : null} />;
}

/** The scores explained, with their numbers when known (Batch C item 20; PR D1: on My progress). The Job Profile's
 * "Profile complete" is the only profile number: the builder calls its meter "Sections filled". */
export function ScoresExplained({ score, profilePct }) {
  return (
    <details className="card-sm" data-testid="scores-explained">
      <summary className="small"><strong>What do the scores mean?</strong></summary>
      <ul className="small stack g4" style={{ margin: '8px 0 0', paddingLeft: 18 }}>
        <li><strong>Placement readiness</strong> (the main score on Home): Coding, SQL, Aptitude, Resume and Interview, from what you do on Nm7. Work from the last 60 days counts more.</li>
        <li><strong>Resume score (ATS){score != null && <>: {score}/100</>}</strong>: how well hiring systems can read your current resume. 60 and up is ready to send; 80 and up is strong. <Link to="/me/ats">See the tips</Link></li>
        <li><strong>Profile complete{profilePct != null && <>: {profilePct}%</>}</strong>: how much of your Job Profile is filled in. The builder’s “Sections filled” is the same idea for one resume. A full resume can still score low if hiring systems can’t read it well.</li>
      </ul>
    </details>
  );
}

/** Block 1's first step for a new person (no orders, resume under 60): set up the Job Profile (while under 40%
 * filled), else build or upload a resume. Nothing for anyone further on: their next step is on My resumes. */
export function GetStarted() {
  const me = useMe();
  const nav = useNavigate();
  const jp = useJobProfile();
  const linkOff = useLinkOff();
  const r = activeResume(me);
  if (me.orders.length > 0 || !r || atsScore(r.data).score >= 60) return null;
  const edit = () => { openInBuilder(r.id); nav('/me/builder', { state: { open: 'build' } }); };
  const setUp = jp.available && jp.data && profileCompleteness(jp.data).pct < 40 && !linkOff('/me/profile');
  const kicker = <span className="mono" style={{ opacity: 0.75, fontSize: 12 }}>GET STARTED</span>;
  const big = { fontFamily: 'var(--font-display)', fontSize: 22, fontWeight: 600 };
  return setUp ? (
    <div className="card-ink row between g16" data-testid="home-start" data-state="profile">
      <div className="stack g4">{kicker}<strong style={big}>Set up your Job Profile (3 min)</strong><span className="small" style={{ opacity: 0.8 }}>Fill it once: every resume and cover letter starts from it.</span></div>
      <span className="row g8"><Link to="/me/profile" className="btn btn-signal btn-lg">Set up my Job Profile</Link><button type="button" className="btn btn-outline btn-lg" style={{ background: 'transparent', color: 'inherit' }} onClick={edit}>Open the builder</button></span>
    </div>
  ) : (
    <div className="card-ink row between g16" data-testid="home-start" data-state="resume">
      <div className="stack g4">{kicker}<strong style={big}>Build your resume, or upload your old one and we will rebuild it</strong></div>
      <span className="row g8"><button type="button" className="btn btn-signal btn-lg" onClick={edit}>Open the builder</button><Link to="/" className="btn btn-outline btn-lg" style={{ background: 'transparent', color: 'inherit' }}>Free scan</Link></span>
    </div>
  );
}
