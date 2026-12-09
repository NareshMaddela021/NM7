// The Beginner Contest (/me/practice/contests/beginner) and its card for the Contests page (BeginnerCard): Saturdays
// 6:00 to 7:00 pm IST, 4 Programming basics problems, not rated, for students new to coding. The server decides who
// may register and what may be seen (lib/contests/beginner.js): before the start only the letters, levels and points;
// while live the problems for registered students; after the end the problems and solutions for everyone (practise,
// no rank). Students who already code see the contest with a friendly note instead of the Register button.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { MeHead } from '../../MeLayout';
import { IcArrowRight, IcCalendar, IcCheck, IcClock, IcInfo, IcTrophy } from '../../../../components/icons';
import {
  BEGINNER_BASE, LEVEL_POINTS, NOTE, PHASE_NAME, RULES, SLOT, boardBeginner, clock, countdown, istText, registerBeginner,
  standing, useBeginner, useTicker,
} from '../../../../lib/contests/beginner';
import { Level } from '../PracticeHome';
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

/** The problem list: the outline before the start (letter, level, points), the problems once they can be seen. */
export function ProblemList({ c }) {
  if (!c) return null;
  if (!c.problems?.length && !c.outline?.length) {
    return <span className="small muted" data-testid="bc-no-problems">The problems for this contest have not been added yet.</span>;
  }
  if (!c.problems?.length) {
    return (
      <ol className="dp-items" data-testid="bc-outline">
        {c.outline.map((o) => (
          <li key={o.id} className="px-row"><span className="px-id">{o.letter}</span><span className="muted small">Opens at the start</span><Level level={o.level} /><span className="small">{o.points} pts</span></li>
        ))}
      </ol>
    );
  }
  return (
    <ol className="dp-items" data-testid="bc-problems">
      {c.problems.map((p) => (
        <li key={p.id}>
          <Link className="px-row dp-item" to={`${BEGINNER_BASE}/${encodeURIComponent(p.id)}`} data-testid={`bc-problem-${p.letter}`}>
            <span className="px-id">{p.letter}</span><span style={{ minWidth: 0 }}>{p.title}</span><Level level={p.level} /><span className="small">{p.points} pts</span>
          </Link>
        </li>
      ))}
    </ol>
  );
}

export function Board({ board }) {
  if (!board?.rows?.length && !board?.me) return <span className="small muted" data-testid="bc-board-empty">No one on the board yet.</span>;
  const rows = board.me && !board.rows.some((r) => r.me) ? [board.me, ...board.rows] : board.rows;
  return (
    <table className="px-table" data-testid="bc-board">
      <thead><tr><th>Rank</th><th>Name</th><th>College</th><th>Score</th><th>Solved</th><th>Time</th></tr></thead>
      <tbody>
        {rows.map((r, k) => (
          <tr key={`${r.rank}-${k}`} data-me={r.me || undefined}><td>{r.rank}</td><td>{r.name}{r.me ? ' (you)' : ''}</td><td>{r.college}</td><td>{r.score}</td><td>{r.solved}</td><td>{clock(r.time)}</td></tr>
        ))}
      </tbody>
    </table>
  );
}

export default function BeginnerContest() {
  const { loading, contest: c, error, preview, reload } = useBeginner();
  const [busy, setBusy] = useState(false);
  const [why, setWhy] = useState('');
  const [board, setBoard] = useState(null);
  const left = useTicker(c?.phase === 'live' ? c.secondsLeft : c?.secondsToStart);
  const started = c && c.phase !== 'upcoming';
  useEffect(() => {
    if (!started) return undefined;
    let on = true;
    const load = () => boardBeginner(c.id).then((b) => on && setBoard(b), () => {});
    load();
    const id = c.phase === 'live' ? setInterval(load, 30_000) : null; // the live board refreshes every 30 s
    return () => { on = false; if (id) clearInterval(id); };
  }, [started, c?.id, c?.phase]);
  const register = async () => {
    setBusy(true);
    setWhy('');
    try { await registerBeginner(c.id); await reload(); } catch (e) { setWhy(e.message); }
    setBusy(false);
  };
  return (
    <div className="stack g16" data-testid="bc-page">
      <MeHead title="Beginner Contest" sub="A friendly one-hour contest for students new to coding, every Saturday." />
      {preview && <p className="px-note" data-testid="bc-preview">Sign in to see this week's Beginner Contest.</p>}
      {loading && <span className="small muted">Loading...</span>}
      {error && <p className="px-note bad" role="alert">{error}</p>}
      {!loading && !preview && <BeginnerCardView c={c} onRegister={register} busy={busy} error={why} left={left} link={false} />}
      {c && <section className="px-card"><strong>Problems</strong><ProblemList c={c} /></section>}
      {started && <section className="px-card"><span className="row g8"><IcTrophy size={16} /><strong>Leaderboard</strong></span><Board board={board} /></section>}
      <section className="px-card" data-testid="bc-rules">
        <strong>Rules</strong>
        <ul className="stack g4 small">{RULES.map((r) => <li key={r}>{r}</li>)}</ul>
      </section>
    </div>
  );
}
