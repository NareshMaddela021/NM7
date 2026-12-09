// One contest (/me/practice/contests/:cid; backend app/contests): the countdown or time left (the server's clock),
// Register until the start, the problem list (letter, level and points until the start; titles once it starts), the
// live leaderboard (rank, name, college, score, solved, time; refreshed every 30 s; my own row pinned on top), my
// final result with "Rank N of M" to share (the share card sheet, with Send to nm7 friends) and the rules. After the
// end the problems stay open in practise-after mode (no rank, no points) with their solutions.
import { Suspense, lazy, useCallback, useEffect, useState } from 'react';
import { Link, useLocation, useParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { MeCard } from '../kit';
import { LIVE } from '../../../services/http';
import { useToast } from '../../../components/ui';
import { IcArrowLeft, IcClock, IcShare, IcTrophy, IcUsers } from '../../../components/icons';
import { PATH, PHASE_NAME, REFRESH_SECONDS, clock, countdown, getBoard, getContest, rankLine, register, timeText } from '../../../lib/contests';
import { ProblemList, Rules, useCountdown } from './ContestsHome';
import '../../../styles/contests.css';
import '../../../styles/leaderboard.css';

const ShareCardSheet = lazy(() => import('../../../components/ShareCardSheet'));

function BoardRow({ r, pinned = false }) {
  return (
    <li className="lb-row ct-brow" data-me={r.me || undefined} data-pinned={pinned || undefined} data-testid={pinned ? 'ct-pinned' : 'ct-brow'}>
      <span className="lb-rank" aria-label={r.rank == null ? 'Not ranked' : `Rank ${r.rank}`}>{r.rank == null ? '-' : r.rank}</span>
      <span className="lb-who">
        <strong className="lb-name">{r.name}{r.me && <span className="lb-you">You</span>}</strong>
        {r.college && <span className="xs muted">{r.college}</span>}
      </span>
      <span className="ct-bnums small"><strong>{r.score}</strong> pts · {r.solved} solved · {timeText(r.time)}</span>
    </li>
  );
}

/** The live leaderboard: asks the server every REFRESH_SECONDS while the contest runs; my own row pinned. */
export function ContestBoard({ cid, phase }) {
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  useEffect(() => {
    let on = true;
    const load = () => getBoard(cid).then((x) => { if (on) { setD(x); setErr(''); } }, (e) => { if (on) setErr(e.message || 'The leaderboard did not load.'); });
    load();
    const id = phase === 'live' || phase === 'ended' ? setInterval(load, REFRESH_SECONDS * 1000) : null;
    return () => { on = false; if (id) clearInterval(id); };
  }, [cid, phase]);
  let body;
  if (err) body = <p className="error small" role="alert">{err}</p>;
  else if (!d) body = <span className="small muted" role="status">Loading…</span>;
  else if (phase === 'upcoming') body = <span className="small muted">The leaderboard starts with the contest.</span>;
  else {
    body = (
      <div className="stack g8">
        {d.me && <ul className="lb-list" aria-label="Your row"><BoardRow r={d.me} pinned /></ul>}
        {d.me && <span className="xs muted" data-testid="ct-rankline">{rankLine(d.me.rank, d.total)}</span>}
        {d.rows.length ? (
          <ol className="lb-list" data-testid="ct-board-rows">{d.rows.map((r, i) => <BoardRow key={`${r.rank}-${i}`} r={r} />)}</ol>
        ) : <span className="small muted">Nobody has submitted yet.</span>}
      </div>
    );
  }
  const sub = phase === 'live' ? `Updated every ${REFRESH_SECONDS} seconds. Ties go to less total time.` : d?.final ? 'Final results.' : 'Results become final about 15 minutes after the end.';
  return <MeCard title="Leaderboard" sub={sub} icon={<IcUsers />} testid="ct-board" id="leaderboard">{body}</MeCard>;
}

/** My final result and "Rank N of M" to share (a card, or Send to nm7 friends inside the same sheet). */
export function MyResult({ cid, result }) {
  const [open, setOpen] = useState(null);
  if (!result) return null;
  const line = result.disqualified ? 'Your entry was removed from the final results after a review.' : result.underReview ? 'Your result is being checked by our team before it is final.' : rankLine(result.rank, result.total);
  return (
    <MeCard title="Your result" icon={<IcTrophy />} testid="ct-result">
      <div className="stack g8">
        <strong className="ct-big" data-testid="ct-result-line">{line}</strong>
        {!result.disqualified && <span className="small">{result.score} points · {result.solved} solved · {timeText(result.time)}{result.points ? ` · +${result.points} activity points` : ''}</span>}
        {result.rank && !result.disqualified && !result.underReview && (
          <div className="row g8 wrap">
            <button type="button" className="btn btn-signal" onClick={() => setOpen({ start: undefined })} data-testid="ct-share"><IcShare size={16} />Share my rank</button>
            <button type="button" className="btn btn-outline" onClick={() => setOpen({ start: 'friends' })} data-testid="ct-send-friends"><IcUsers size={16} />Send to nm7 friends</button>
          </div>
        )}
      </div>
      {open && <Suspense fallback={null}><ShareCardSheet what={{ kind: 'contest', item: cid }} start={open.start} onClose={() => setOpen(null)} /></Suspense>}
    </MeCard>
  );
}

export default function ContestPage() {
  const { cid } = useParams();
  const toast = useToast();
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  const [tick, setTick] = useState(0);
  const reload = useCallback(() => setTick((n) => n + 1), []);
  useEffect(() => {
    if (!LIVE) return undefined;
    let on = true;
    getContest(cid).then((x) => { if (on) setD(x); }, (e) => { if (on) setErr(e.message || 'This contest did not load.'); });
    return () => { on = false; };
  }, [cid, tick]);
  const c = d?.contest;
  const { hash } = useLocation();
  useEffect(() => { // #leaderboard or #problems (links from Past contests): scroll there once the contest is shown
    if (!c || !hash) return;
    const el = document.getElementById(hash.slice(1));
    if (el && typeof el.scrollIntoView === 'function') el.scrollIntoView({ block: 'start' });
  }, [c?.id, hash]); // eslint-disable-line react-hooks/exhaustive-deps
  const left = useCountdown(c ? (c.phase === 'live' ? c.secondsLeft : c.secondsToStart) : 0, reload);
  const back = <Link className="px-back" to={PATH}><IcArrowLeft size={16} />Contests</Link>;
  if (!LIVE) return <div className="stack g16">{back}<MeHead title="Contest" sub="Contests need your Nm7 account." /></div>;
  if (err) return <div className="stack g16">{back}<p className="error" role="alert">{err}</p></div>;
  if (!c) return <div className="stack g16">{back}<span className="small muted" role="status">Loading…</span></div>;
  const join = async () => { try { await register(cid); toast?.('You are registered'); reload(); } catch (e) { toast?.(e.message); } };
  return (
    <div className="stack g16">
      {back}
      <MeHead title={c.title} sub={`${c.when} · ${c.minutes} minutes`} />
      <div className="row g12 wrap ct-countrow" data-testid="ct-status">
        <span className="ct-phase" data-phase={c.phase}>{PHASE_NAME[c.phase]}</span>
        {c.phase === 'upcoming' && <span className="ct-count" data-testid="ct-countdown"><IcClock size={16} />Starts in {countdown(left)}</span>}
        {c.phase === 'live' && <span className="ct-count" data-testid="ct-timeleft"><IcClock size={16} />Time left {clock(left)}</span>}
        {c.phase === 'live' && !c.registered && <span className="small muted">You did not register for this contest. You can practise it when it ends.</span>}
        {c.canRegister && !c.registered && <button type="button" className="btn btn-signal" onClick={join} data-testid="ct-register">Register free</button>}
        {c.registered && c.phase === 'upcoming' && <span className="small">You are registered.</span>}
      </div>
      {d.practice && <p className="small ct-practice" data-testid="ct-practice">The contest has ended. Practise the problems and read the solutions: nothing you submit now changes ranks or points.</p>}
      <MyResult cid={cid} result={d.result} />
      <MeCard title="Problems" icon={<IcTrophy />} testid="ct-problems" id="problems">
        <ProblemList cid={cid} problems={d.problems} linked={c.phase !== 'upcoming' && (c.registered || d.practice)} />
      </MeCard>
      <ContestBoard cid={cid} phase={c.phase} />
      <Rules rules={d.rules} />
    </div>
  );
}
