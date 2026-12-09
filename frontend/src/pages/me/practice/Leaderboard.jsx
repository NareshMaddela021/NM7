// Leaderboard (/me/practice/leaderboard; backend app/social/leaderboards.py, lib/leaderboard.js): my college's board
// with This week / This month / All time tabs, branch and year filters and my own row pinned on top; last week's top
// 3 from the weekly snapshot; the all-colleges ranking (average points per active student over 30 days, 20 active
// students at least); and the "Hide me from leaderboards" setting with its consent line (on until I turn it off).
// Rows show only name, college, branch and year, with the rank and points. Live only (the preview has no API).
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { MeCard } from '../kit';
import { LIVE } from '../../../services/http';
import { useToast } from '../../../components/ui';
import { IcBuilding, IcEyeOff, IcTrophy, IcUsers } from '../../../components/icons';
import { PATH, PERIODS, average, branchYear, collegeLine, getBoard, getColleges, getSettings, pinnedLine, points, saveSettings } from '../../../lib/leaderboard';
import '../../../styles/leaderboard.css';

function Row({ r, pinned = false }) {
  return (
    <li className="lb-row" data-me={r.me || undefined} data-pinned={pinned || undefined} data-testid={pinned ? 'lb-pinned' : 'lb-row'}>
      <span className="lb-rank" aria-label={r.rank == null ? 'Not ranked' : `Rank ${r.rank}`}>{r.rank == null ? '-' : r.rank}</span>
      <span className="lb-who">
        <strong className="lb-name">{r.name}{r.me && <span className="lb-you">You</span>}</strong>
        <span className="xs muted">{[r.college, branchYear(r)].filter(Boolean).join(' · ')}</span>
      </span>
      <span className="lb-pts">{points(r.points)}</span>
    </li>
  );
}

/** "Hide me from leaderboards": a tick that is on until I agree to be shown (the consent words are shown with it). */
export function HideMe({ hidden, consentText, onChange, busy }) {
  return (
    <div className="lb-hide stack g8" data-testid="lb-hide">
      <label className="row g8 lb-hide-label">
        <input type="checkbox" checked={!!hidden} disabled={busy} onChange={(e) => onChange(e.target.checked)} data-testid="lb-hide-toggle" />
        <strong>Hide me from leaderboards</strong>
      </label>
      <span className="xs muted" data-testid="lb-consent">
        {hidden ? 'You are hidden: nobody sees you on a leaderboard, and you are not counted in the ranks others see. Untick to agree: ' : 'You agreed: '}
        {consentText}
      </span>
    </div>
  );
}

/** Settings -> Privacy: the same setting, on its own (live only). */
export function HideMeCard() {
  const toast = useToast();
  const [s, setS] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { getSettings().then(setS, () => {}); }, []);
  if (!s) return null;
  const change = async (hidden) => {
    setBusy(true);
    try { setS(await saveSettings(hidden)); } catch (e) { toast?.(e.message); }
    setBusy(false);
  };
  return (
    <MeCard as="section" id="s-leaderboard" className="acc-sec" title="Leaderboards" sub="Your college's leaderboard and the all-colleges ranking." icon={<IcTrophy />} testid="lb-settings">
      <HideMe hidden={s.hidden} consentText={s.consentText} onChange={change} busy={busy} />
      <Link className="small" to={PATH}>Open the leaderboard</Link>
    </MeCard>
  );
}

function CollegeBoard({ settings, setSettings }) {
  const toast = useToast();
  const [period, setPeriod] = useState('week');
  const [branch, setBranch] = useState('');
  const [year, setYear] = useState('');
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);
  const [tick, setTick] = useState(0);
  useEffect(() => {
    let on = true;
    setErr('');
    getBoard({ period, branch, year }).then((x) => { if (on) setD(x); }, (e) => { if (on) setErr(e.message || 'The leaderboard did not load.'); });
    return () => { on = false; };
  }, [period, branch, year, tick]);
  const label = (PERIODS.find(([k]) => k === period)?.[1] || 'This week').toLowerCase();
  const hide = async (hidden) => {
    setBusy(true);
    try {
      const s = await saveSettings(hidden);
      setSettings(s);
      setTick((n) => n + 1);
      toast?.(hidden ? 'You are hidden from leaderboards' : 'You are on the leaderboard');
    } catch (e) { toast?.(e.message); }
    setBusy(false);
  };
  const tabs = (
    <div className="segmented lb-tabs" role="tablist" aria-label="Period">
      {PERIODS.map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={period === k} onClick={() => setPeriod(k)} data-testid={`lb-tab-${k}`}>{l}</button>)}
    </div>
  );
  let body;
  if (err) body = <p className="error small" role="alert">{err}</p>;
  else if (!d) body = <span className="small muted" role="status">Loading…</span>;
  else if (d.state === 'no_college') {
    body = <p className="small" data-testid="lb-no-college">Join your college on Nm7 to see its leaderboard. <Link to="/me/profile">Join my college</Link></p>;
  } else if (d.state === 'unverified') {
    body = <p className="small" data-testid="lb-unverified">Verify that you study at {d.college?.name} (with your college email or college code) to see its leaderboard. <Link to="/me/profile">Verify my college</Link></p>;
  } else {
    body = (
      <>
        <div className="row g8 wrap lb-filters">
          <label className="stack g4 xs">Branch
            <select className="input" value={branch} onChange={(e) => setBranch(e.target.value)} data-testid="lb-branch">
              <option value="">All branches</option>
              {d.branches.map((b) => <option key={b} value={b}>{b}</option>)}
            </select>
          </label>
          <label className="stack g4 xs">Year of passing
            <select className="input" value={year} onChange={(e) => setYear(e.target.value)} data-testid="lb-year">
              <option value="">All years</option>
              {d.years.map((y) => <option key={y} value={String(y)}>{y}</option>)}
            </select>
          </label>
        </div>
        {d.me && (
          <div className="stack g4" aria-label="Your row">
            <ul className="lb-list"><Row r={d.me} pinned /></ul>
            <span className="xs muted" data-testid="lb-pinned-line">{pinnedLine(d, label)}</span>
          </div>
        )}
        {d.rows.length ? (
          <ol className="lb-list" data-testid="lb-rows" aria-label={`${d.college?.name} leaderboard, ${label}`}>
            {d.rows.map((r, i) => <Row key={`${r.rank}-${r.name}-${i}`} r={r} />)}
          </ol>
        ) : <span className="small muted" data-testid="lb-empty">Nobody is on the board {label} yet{branch || year ? ' in this filter' : ''}.</span>}
        {d.lastWeek?.rows?.length > 0 && (
          <div className="stack g4" data-testid="lb-last-week">
            <strong className="small">Last week’s top {d.lastWeek.rows.length}</strong>
            <ol className="lb-list lb-list-small">{d.lastWeek.rows.map((r, i) => <Row key={`lw-${i}`} r={r} />)}</ol>
          </div>
        )}
      </>
    );
  }
  return (
    <MeCard title={d?.college?.name || 'My college'} sub="Verified students of your college who chose to be shown. Points from practice, counted in India time." icon={<IcUsers />} testid="lb-college">
      <div className="stack g12">
        {tabs}
        {body}
        {settings && <HideMe hidden={settings.hidden} consentText={settings.consentText} onChange={hide} busy={busy} />}
      </div>
    </MeCard>
  );
}

function AllColleges() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  useEffect(() => { getColleges().then(setD, (e) => setErr(e.message || 'The ranking did not load.')); }, []);
  return (
    <MeCard title="All colleges" sub="Average points per active student over the last 30 days. A college needs 20 active students to be ranked." icon={<IcBuilding />} testid="lb-colleges">
      {err ? <p className="error small" role="alert">{err}</p> : !d ? <span className="small muted" role="status">Loading…</span> : (
        <div className="stack g8">
          {d.mine && <span className="small" data-testid="lb-my-college">{collegeLine(d.mine, d.minActive)}</span>}
          {d.rows.length ? (
            <ol className="lb-list" data-testid="lb-college-rows">
              {d.rows.map((r) => (
                <li key={`${r.rank}-${r.college}`} className="lb-row" data-me={d.mine?.college === r.college || undefined}>
                  <span className="lb-rank">{r.rank}</span>
                  <span className="lb-who"><strong className="lb-name">{r.college}</strong><span className="xs muted">{r.active} active students</span></span>
                  <span className="lb-pts">{average(r.average)} avg</span>
                </li>
              ))}
            </ol>
          ) : <span className="small muted">No college has 20 active students yet.</span>}
        </div>
      )}
    </MeCard>
  );
}

export default function Leaderboard() {
  const [settings, setSettings] = useState(null);
  useEffect(() => { if (LIVE) getSettings().then(setSettings, () => {}); }, []);
  return (
    <div className="stack g20">
      <MeHead title="Leaderboard" sub="See how you rank in your college this week, this month and all time. Free." />
      {!LIVE ? (
        <MeCard title="Leaderboard" icon={<IcTrophy />}><span className="small muted">Leaderboards need your Nm7 account. Sign in on nm7.si to see yours.</span></MeCard>
      ) : (
        <>
          <CollegeBoard settings={settings} setSettings={setSettings} />
          <AllColleges />
          <p className="xs muted row g4"><IcEyeOff size={14} />Only your name, college, branch and year are shown. Change it any time with Hide me from leaderboards.</p>
        </>
      )}
    </div>
  );
}
