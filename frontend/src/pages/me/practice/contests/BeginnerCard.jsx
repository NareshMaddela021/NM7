// The Beginner Contest's card on C1's Contests page (ContestsHome) and at the top of its own page (BeginnerContest.jsx).
// The server decides everything shown (lib/contests/beginner.js, /api/contests/beginner): this file holds no problem
// content. Kept apart from BeginnerContest.jsx so the Contests page does not pull in the Practice page.
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowRight, IcCalendar, IcCheck, IcClock, IcInfo } from '../../../../components/icons';
import { BEGINNER_BASE, LEVEL_POINTS, NOTE, PHASE_NAME, SLOT, countdown, istText, registerBeginner, standing, useBeginner, useTicker } from '../../../../lib/contests/beginner';
import '../../../../styles/practice.css';

/** The card for the Contests page: when, how long until it starts, and Register or the friendly note. */
export function BeginnerCardView({ c, onRegister, busy = false, error = '', left, link = true }) {
  const secs = left ?? (c?.phase === 'live' ? c.secondsLeft : c?.secondsToStart);
  return (
    <section className="px-card" data-testid="bc-card">
      <span className="row g8 small muted"><IcCalendar size={16} />Beginner Contest · {SLOT}</span>
      <strong className="px-card-title" data-testid="bc-title">{c ? c.title : 'Beginner Contest'}</strong>
      {c && (
        <span className="row g8 small" data-testid="bc-when">
          <IcClock size={16} />{istText(c.startAt)} · {c.minutes} min · <span className="px-tag" data-testid="bc-phase">{PHASE_NAME[c.phase] || c.phase}</span>
          {c.phase === 'upcoming' && <span data-testid="bc-countdown">Starts in {countdown(secs)}</span>}
          {c.phase === 'live' && <span data-testid="bc-countdown">{countdown(secs)} left</span>}
        </span>
      )}
      <span className="xs muted">4 problems: {LEVEL_POINTS.map(([l, p]) => `${l} ${p}`).join(', ')} points. Not rated.</span>
      {c && !c.eligible && c.phase !== 'ended' && c.phase !== 'final'
        ? <p className="px-note" data-testid="bc-note"><IcInfo size={16} /> {NOTE}</p>
        : <span className="small" data-testid="bc-standing">{standing(c)}</span>}
      {c?.canRegister && (
        <button type="button" className="btn btn-signal" disabled={busy} onClick={onRegister} data-testid="bc-register">
          {busy ? 'Registering...' : 'Register (free)'}
        </button>
      )}
      {c?.registered && c.phase === 'upcoming' && <span className="px-solved" data-testid="bc-registered"><IcCheck size={14} />Registered</span>}
      {error && <p className="px-note bad" role="alert" data-testid="bc-error">{error}</p>}
      {link && c && <Link className="lp-go row g4 small" to={BEGINNER_BASE} data-testid="bc-open">Open the contest<IcArrowRight size={14} /></Link>}
    </section>
  );
}

/** The card with its data: the current or next Beginner Contest, Register, and a link to its page. */
export function BeginnerCard() {
  const { loading, contest: c, preview, reload } = useBeginner();
  const [busy, setBusy] = useState(false);
  const [why, setWhy] = useState('');
  const left = useTicker(c?.phase === 'live' ? c.secondsLeft : c?.secondsToStart);
  if (loading || preview) return null;
  const register = async () => {
    setBusy(true);
    setWhy('');
    try { await registerBeginner(c.id); await reload(); } catch (e) { setWhy(e.message); }
    setBusy(false);
  };
  return <BeginnerCardView c={c} onRegister={register} busy={busy} error={why} left={left} />;
}
