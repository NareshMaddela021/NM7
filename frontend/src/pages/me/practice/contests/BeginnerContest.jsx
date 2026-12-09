// The Beginner Contest (/me/practice/contests/beginner); its card for the Contests page is BeginnerCard.jsx. Saturdays
// 6:00 to 7:00 pm IST, 4 Programming basics problems, not rated, for students new to coding. The server decides who
// may register and what may be seen (lib/contests/beginner.js): before the start only the letters, levels and points;
// while live the problems for registered students; after the end the problems and solutions for everyone (practise,
// no rank). Students who already code see the contest with a friendly note instead of the Register button.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { MeHead } from '../../MeLayout';
import { IcTrophy } from '../../../../components/icons';
import { BEGINNER_BASE, RULES, boardBeginner, clock, registerBeginner, useBeginner, useTicker } from '../../../../lib/contests/beginner';
import { BeginnerCardView } from './BeginnerCard';
import { Level } from '../PracticeHome';
import '../../../../styles/practice.css';

export { BeginnerCardView };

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
