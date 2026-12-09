// Contests (/me/practice/contests; backend app/contests, lib/contests.js): the next Weekly Coding Contest with a
// countdown, free Register (open until the start) with Show as Anonymous, the site notice when a contest I registered
// for is about to start, the rules, this week's list (letter, level and points only until the start) and past
// contests with my rank. Every time comes from the server; the page only counts down between reads. Live only.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { MeCard } from '../kit';
import { LIVE } from '../../../services/http';
import { useToast } from '../../../components/ui';
import { IcArrowRight, IcBell, IcCalendar, IcClock, IcFlag, IcTrophy } from '../../../components/icons';
import { LEVEL_NAME, PHASE_NAME, contestPath, countdown, getContests, kindPage, register, setAnonymous, unregister } from '../../../lib/contests';
import { BeginnerCard } from './contests/BeginnerCard';
import { PATH as RECORD_PATH, useContestRecord } from '../../../lib/contestRecord';
import { RatingSummary } from './ContestRecord';
import '../../../lib/contestsC2'; // the Aptitude Sprint and SQL Challenge open on their own pages (registerKindPage)
import '../../../styles/contests.css';

/** Counts a number of seconds down once a second from the server's value; calls onZero once at zero. */
export function useCountdown(seconds, onZero) {
  const [left, setLeft] = useState(seconds || 0);
  useEffect(() => { setLeft(seconds || 0); }, [seconds]);
  useEffect(() => {
    if (!seconds) return undefined;
    const started = Date.now();
    let fired = false;
    const id = setInterval(() => {
      const n = Math.max(0, seconds - Math.floor((Date.now() - started) / 1000));
      setLeft(n);
      if (n === 0 && !fired) { fired = true; onZero?.(); }
    }, 1000);
    return () => clearInterval(id);
  }, [seconds]); // eslint-disable-line react-hooks/exhaustive-deps
  return left;
}

export function Rules({ rules }) {
  if (!rules?.length) return null;
  return (
    <MeCard title="Rules" icon={<IcFlag />} testid="ct-rules">
      <ol className="ct-rules small">{rules.map((r) => <li key={r}>{r}</li>)}</ol>
    </MeCard>
  );
}

export function ProblemList({ cid, problems, linked }) {
  if (!problems?.length) return <span className="small muted">The problems will be listed here.</span>;
  return (
    <ul className="ct-plist" data-testid="ct-plist">
      {problems.map((p) => {
        const inner = (
          <>
            <span className="ct-letter">{p.letter}</span>
            <span className="ct-ptitle">{p.title || `${LEVEL_NAME[p.level] || ''} problem`}</span>
            <span className={`px-lv px-lv-${p.level}`}>{LEVEL_NAME[p.level]}</span>
            <span className="small ct-pts">{p.points} points</span>
            {p.mine?.solved && <span className="px-solved small">Solved</span>}
            {!p.mine?.solved && p.mine?.practiceSolved && <span className="small muted">Solved in practice</span>}
          </>
        );
        return <li key={p.id} className="ct-prow" data-testid="ct-prow">{linked ? <Link to={`${contestPath(cid)}/${encodeURIComponent(p.id)}`} className="ct-plink">{inner}</Link> : inner}</li>;
      })}
    </ul>
  );
}

/** The next (or live) contest: countdown, Register, Show as Anonymous. */
export function NextContest({ c, problems, onChange }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const left = useCountdown(c.phase === 'live' ? c.secondsLeft : c.secondsToStart, onChange);
  const act = async (fn, ok) => {
    setBusy(true);
    try { await fn(); toast?.(ok); onChange?.(); } catch (e) { toast?.(e.message); }
    setBusy(false);
  };
  return (
    <MeCard title={c.title} sub={`${c.when} · ${c.minutes} minutes · free`} icon={<IcTrophy />} testid="ct-next">
      <div className="stack g12">
        <div className="row g12 wrap ct-countrow">
          <span className="ct-phase" data-phase={c.phase}>{PHASE_NAME[c.phase]}</span>
          {c.phase === 'upcoming' && <span className="ct-count" data-testid="ct-countdown"><IcClock size={16} />Starts in {countdown(left)}</span>}
          {c.phase === 'live' && <span className="ct-count" data-testid="ct-countdown"><IcClock size={16} />Ends in {countdown(left)}</span>}
          {c.registeredCount != null && <span className="small muted">{c.registeredCount.toLocaleString('en-IN')} registered</span>}
        </div>
        {c.registered ? (
          <div className="stack g8">
            <span className="small" data-testid="ct-registered">You are registered. We will email you an hour before and remind you here 10 minutes before.</span>
            <label className="row g8 small ct-anon">
              <input type="checkbox" checked={c.anonymous} disabled={busy} onChange={(e) => act(() => setAnonymous(c.id, e.target.checked), e.target.checked ? 'You will show as Anonymous' : 'Your name will show')} data-testid="ct-anon" />
              Show as Anonymous on this contest’s leaderboard (others see no name or college)
            </label>
            <div className="row g8 wrap">
              <Link className="btn btn-signal" to={kindPage(c.kind, c.id)} data-testid="ct-open">{c.phase === 'live' ? 'Go to the contest' : 'Open the contest page'}<IcArrowRight size={16} /></Link>
              {c.canRegister && <button type="button" className="btn btn-ghost" disabled={busy} onClick={() => act(() => unregister(c.id), 'Registration cancelled')} data-testid="ct-unregister">Cancel registration</button>}
            </div>
          </div>
        ) : c.canRegister ? (
          <div className="row g8 wrap">
            <button type="button" className="btn btn-signal" disabled={busy} onClick={() => act(() => register(c.id), 'You are registered')} data-testid="ct-register">Register free</button>
            <Link className="btn btn-outline" to={kindPage(c.kind, c.id)}>See the contest</Link>
          </div>
        ) : (
          <span className="small muted" data-testid="ct-closed">Registration closed at the start. You can practise these problems when the contest ends.</span>
        )}
        <div className="stack g8">
          <strong className="small">This week’s problems</strong>
          {c.phase === 'upcoming' && <span className="xs muted">The problems open at the start.</span>}
          <ProblemList cid={c.id} problems={problems} linked={c.phase !== 'upcoming' && c.registered} />
        </div>
      </div>
    </MeCard>
  );
}

export function ContestAlert({ alert }) {
  if (!alert) return null;
  return (
    <div className="ct-alert row g8" role="status" data-testid="ct-alert">
      <IcBell size={18} /><span className="small">{alert.text}</span>
      <Link className="btn btn-signal ct-alert-go" to={kindPage(alert.kind, alert.contest)}>Open</Link>
    </div>
  );
}

/** The site notice on Practice home: only when a contest I registered for starts within 10 minutes or is live. */
export function ContestNotice() {
  const [alert, setAlert] = useState(null);
  useEffect(() => {
    if (!LIVE) return undefined;
    let on = true;
    getContests().then((x) => { if (on) setAlert(x?.alert || null); }, () => {});
    return () => { on = false; };
  }, []);
  return <ContestAlert alert={alert} />;
}

/** Contests C3: my own rating and badges (only me: the Job Profile shows it only with "Show my contest rating" on). */
export function MyRating() {
  const [st] = useContestRecord();
  return (
    <div className="stack g8" data-testid="ct-my-rating">
      {st.data && <RatingSummary record={st.data} compact />}
      <Link to={RECORD_PATH} className="small" data-testid="ct-record-link">Past contests: your rank, rating changes and badges<IcArrowRight size={14} /></Link>
    </div>
  );
}

export default function ContestsHome() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  const [tick, setTick] = useState(0);
  useEffect(() => {
    if (!LIVE) return undefined;
    let on = true;
    getContests().then((x) => { if (on) setD(x); }, (e) => { if (on) setErr(e.message || 'Contests did not load.'); });
    return () => { on = false; };
  }, [tick]);
  const reload = () => setTick((n) => n + 1);
  return (
    <div className="stack g20">
      <MeHead title="Contests" sub="A free coding contest every Sunday, 8:00 to 9:30 pm IST, with a live leaderboard." />
      {!LIVE ? <MeCard title="Contests" icon={<IcTrophy />}><span className="small muted">Contests need your Nm7 account. Sign in on nm7.si to take part.</span></MeCard> : err ? <p className="error" role="alert">{err}</p> : !d ? <span className="small muted" role="status">Loading…</span> : (
        <>
          <ContestAlert alert={d.alert} />
          {d.next ? <NextContest c={d.next} problems={d.thisWeek} onChange={reload} /> : (
            <MeCard title="Next contest" icon={<IcCalendar />} testid="ct-none"><span className="small muted">The next contest will be announced here soon. {d.schedule}.</span></MeCard>
          )}
          <BeginnerCard />
          <MyRating />
          <Rules rules={d.rules} />
          <MeCard title="Past contests" icon={<IcCalendar />} testid="ct-past">
            {d.past.length ? (
              <ul className="ct-past">
                {d.past.map((c) => (
                  <li key={c.id} className="ct-prow">
                    <Link to={kindPage(c.kind, c.id)} className="ct-plink" data-testid="ct-past-row">
                      <span className="ct-ptitle">{c.title}</span>
                      <span className="small muted">{c.when}</span>
                      <span className="small">{c.myRank ? `Your rank: ${c.myRank}` : c.myScore != null ? 'You took part' : 'Leaderboard and solutions'}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            ) : <span className="small muted">No past contests yet.</span>}
          </MeCard>
        </>
      )}
    </div>
  );
}
