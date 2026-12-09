// Practice > College contests (C4): the timed contests a student's own college made for them. The list, and one
// contest's room: register (free, until the start, optionally Anonymous on the board), the countdown, then the
// problems with Run (visible samples only) and Submit (hidden tests on the server), the live board, and after the
// end the solutions and practise-after mode. The server (app/college/contests.py) decides everything: only the
// college's verified, consenting students ever see a contest; problems stay on the server until the start; the
// timer is the server's; nothing counts after the end. Paste is off in the editor; tab switches and leaving full
// screen are counted, as in mock tests (lib/mock watchHonesty).
import { useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { Empty, MeCard } from '../kit';
import { http } from '../../../services/http';
import { useToast } from '../../../components/ui';
import { Loading, useAction, useApi } from '../../admin/live/common';
import { watchHonesty } from '../../../lib/mock';
import { IcArrowLeft, IcArrowRight, IcClock, IcLock, IcTrophy } from '../../../components/icons';
import { ME_BASE, ME_PATH, PHASE_LABEL, RULES, STUDENT_PRIVACY, clock, timeText } from '../../../lib/collegeContests';

export function ContestCards({ contests }) {
  if (!contests.length) return <Empty compact title="No college contests yet.">When your college makes a contest for you, it shows here.</Empty>;
  return (
    <ul className="stack g12" data-testid="ccs-list">
      {contests.map((c) => (
        <li key={c.id} className="px-card" data-testid="ccs-card">
          <span className="row g8 small muted"><IcTrophy size={16} />{c.college} · {PHASE_LABEL[c.phase] || c.phase}</span>
          <strong className="px-card-title">{c.title}</strong>
          <span className="small muted">{c.when} · {c.minutes} min · {c.problems} problem{c.problems === 1 ? '' : 's'} · {c.formatLabel}{c.registered ? ' · You registered' : ''}</span>
          <Link className="btn btn-outline px-go" to={`${ME_PATH}/${encodeURIComponent(c.id)}`} style={{ alignSelf: 'flex-start' }}>Open<IcArrowRight size={16} /></Link>
        </li>
      ))}
    </ul>
  );
}

export default function CollegeContestsPage() {
  const st = useApi(ME_BASE);
  return (
    <div className="stack g20">
      <MeHead title="College contests" sub="Timed contests your college made for its students. Free." />
      <Loading st={st}>{(d) => <ContestCards contests={d.contests} />}</Loading>
    </div>
  );
}

/** The live board: rank, name, college, score, solved, time; my row pinned on top. */
export function Board({ board }) {
  if (!board) return null;
  const rows = board.me && !board.rows.some((r) => r.me) ? [board.me, ...board.rows] : board.rows;
  return (
    <MeCard title="Leaderboard" icon={<IcTrophy />} sub={`${board.total} taking part`} testid="ccs-board">
      {!rows.length ? <p className="small muted">No submits yet.</p> : (
        <div className="table-wrap mtable-wrap" tabIndex={0} role="region" aria-label="Contest leaderboard"><table className="table mtable">
          <thead><tr><th>Rank</th><th>Name</th><th>Score</th><th>Solved</th><th>Time</th></tr></thead>
          <tbody>{rows.map((r, i) => (
            <tr key={`${r.rank}-${i}`} className={r.me ? 'is-me' : ''} data-testid={r.me ? 'ccs-me' : 'ccs-row'}>
              <td className="small" data-label="Rank">{r.rank}</td><td className="small" data-label="Name">{r.name}{r.me ? ' (you)' : ''}</td>
              <td className="small" data-label="Score">{r.score}</td><td className="small" data-label="Solved">{r.solved}</td><td className="small" data-label="Time">{timeText(r.time)}</td>
            </tr>
          ))}</tbody>
        </table></div>
      )}
    </MeCard>
  );
}

/** One problem: statement, samples, the editor (paste off) with Run and Submit. */
export function ProblemPane({ cid, p, live, over, toast, codes = {}, setCodes }) {
  const [lang, setLang] = useState(p.languages?.[0]?.key || 'python');
  // the code lives in the room (codes[pid][lang]), so a reload at the start or the end never loses it
  const code = { ...Object.fromEntries((p.languages || []).map((l) => [l.key, l.starter])), ...(codes[p.id] || {}) };
  const setCode = (fn) => setCodes((all) => ({ ...all, [p.id]: fn({ ...code, ...(all[p.id] || {}) }) }));
  const [out, setOut] = useState(null);
  const [busy, run] = useAction(toast);
  const send = (kind) => run(async () => setOut({ kind, ...(await http(`${ME_BASE}/${encodeURIComponent(cid)}/${kind}`, { method: 'POST', body: { pid: p.id, language: lang, code: code[lang] || '' } })) }), null);
  return (
    <div className="stack g12" data-testid="ccs-problem">
      <strong>{p.letter}. {p.title} <span className="xs muted">{p.level} · {p.points} points</span></strong>
      <p className="small" style={{ whiteSpace: 'pre-wrap' }}>{p.statement}</p>
      {p.inputFormat && <p className="small"><strong>Input.</strong> {p.inputFormat}</p>}
      {p.outputFormat && <p className="small"><strong>Output.</strong> {p.outputFormat}</p>}
      {(p.samples || []).map((s, i) => (
        <div key={i} className="row g8 small"><pre className="mono well" style={{ flex: 1 }}>{s.stdin}</pre><pre className="mono well" style={{ flex: 1 }}>{s.expected}</pre></div>
      ))}
      <label className="field"><span className="label">Language</span><select className="input" value={lang} onChange={(e) => setLang(e.target.value)} data-testid="ccs-lang">{(p.languages || []).map((l) => <option key={l.key} value={l.key}>{l.label}</option>)}</select></label>
      <textarea className="input mono" rows={14} spellCheck={false} value={code[lang] || ''} aria-label="Your code"
        onChange={(e) => setCode((c) => ({ ...c, [lang]: e.target.value }))}
        onPaste={(e) => { if (live) { e.preventDefault(); toast('Paste is off during the contest.'); } }} data-testid="ccs-code" />
      <div className="row g8">
        <button type="button" className="btn btn-outline" disabled={busy} onClick={() => send('run')} data-testid="ccs-run">Run samples</button>
        <button type="button" className="btn btn-primary" disabled={busy} onClick={() => send('submit')} data-testid="ccs-submit">{over ? 'Submit for practice' : 'Submit'}</button>
      </div>
      {out && (
        <p className="small" role="status" data-testid="ccs-verdict">
          {out.verdict === 'accepted' ? 'Accepted' : 'Not accepted'}: {out.passed} of {out.total} tests passed{out.kind === 'submit' && out.counted === false ? ' (practice, not counted)' : ''}.
          {out.error ? ` ${out.error}` : ''}
        </p>
      )}
      {over && p.explanation && <div className="well small" data-testid="ccs-explanation"><strong>Explanation.</strong> {p.explanation}</div>}
    </div>
  );
}

export function CollegeContestRoom() {
  const { id } = useParams();
  const toast = useToast();
  const st = useApi(`${ME_BASE}/${encodeURIComponent(id)}`);
  const [busy, run] = useAction(toast);
  const [anon, setAnon] = useState(false);
  const [tab, setTab] = useState(0);
  const [left, setLeft] = useState(null);
  const [codes, setCodes] = useState({});
  const [board, setBoard] = useState(null);
  const d = st.data;
  const live = d?.phase === 'live';
  const taking = live && d?.registered;
  const reload = useRef(st.reload);
  reload.current = st.reload;
  // the countdown runs from the server's seconds; the page reloads at the start and at the end
  useEffect(() => {
    if (!d) return undefined;
    const target = Date.now() + 1000 * (d.phase === 'live' ? d.secondsLeft : d.secondsToStart);
    setLeft(Math.max(0, Math.round((target - Date.now()) / 1000)));
    const t = setInterval(() => {
      const s = Math.max(0, Math.round((target - Date.now()) / 1000));
      setLeft(s);
      if (s === 0 && (d.phase === 'live' || d.phase === 'upcoming')) { clearInterval(t); setTimeout(() => reload.current(), 1500); }
    }, 1000);
    // the board refreshes on its own every 30 s while live (the editor is left alone)
    const r = d.phase === 'live' ? setInterval(() => { http(`${ME_BASE}/${encodeURIComponent(d.id)}`).then((x) => setBoard(x?.board || null), () => {}); }, 30000) : null;
    setBoard(null);
    return () => { clearInterval(t); if (r) clearInterval(r); };
  }, [d]);
  useEffect(() => {
    if (!taking) return undefined;
    return watchHonesty(document, (event) => { http(`${ME_BASE}/${encodeURIComponent(id)}/honesty`, { method: 'POST', body: { event } }).catch(() => {}); });
  }, [taking, id]);
  return (
    <div className="stack g20">
      <Link to={ME_PATH} className="row g8 small"><IcArrowLeft size={16} /> College contests</Link>
      <Loading st={st}>{(c) => (
        <>
          <MeHead title={c.title} sub={`${c.college} · ${c.when} · ${c.minutes} min · ${c.formatLabel}`} />
          <p className="small muted" data-testid="ccs-privacy"><IcLock size={14} /> {STUDENT_PRIVACY}</p>
          {c.phase === 'upcoming' && (
            <MeCard title={`Starts in ${clock(left ?? c.secondsToStart)}`} icon={<IcClock />} testid="ccs-upcoming">
              <ul className="small stack g4">{RULES.map((r) => <li key={r}>{r}</li>)}</ul>
              <p className="small muted">{c.outline.length} problem{c.outline.length === 1 ? '' : 's'}: {c.outline.map((o) => `${o.letter} (${o.level}, ${o.points} points)`).join(', ')}</p>
              {c.registered ? <p className="small" data-testid="ccs-registered">You’re registered{c.anonymous ? ' as Anonymous on the board' : ''}. Come back at the start.</p> : c.canRegister && (
                <div className="stack g8">
                  <label className="row g8 small"><input type="checkbox" checked={anon} onChange={(e) => setAnon(e.target.checked)} /> Show me as Anonymous on the board</label>
                  <button type="button" className="btn btn-primary" style={{ alignSelf: 'flex-start' }} disabled={busy} onClick={() => run(async () => { await http(`${ME_BASE}/${encodeURIComponent(id)}/register`, { method: 'POST', body: { anonymous: anon } }); st.reload(); }, 'Registered')} data-testid="ccs-register">Register, free</button>
                </div>
              )}
            </MeCard>
          )}
          {live && <p className="row g8" data-testid="ccs-timer"><IcClock size={16} /> <strong>{clock(left ?? c.secondsLeft)}</strong> left</p>}
          {live && !c.registered && <p className="small muted" data-testid="ccs-closed">Registration closed when the contest started. You can practise its problems after it ends.</p>}
          {['ended', 'final'].includes(c.phase) && <p className="small muted" data-testid="ccs-over">The contest has ended. Solutions are open; submits now are practice and don’t count.</p>}
          {c.problemList.length > 0 && (
            <MeCard title="Problems" testid="ccs-problems">
              <div className="row g8" role="tablist" style={{ flexWrap: 'wrap' }}>
                {c.problemList.map((p, i) => <button key={p.id} type="button" role="tab" aria-selected={tab === i} className={`btn og-btn-sm ${tab === i ? 'btn-primary' : 'btn-outline'}`} onClick={() => setTab(i)}>{p.letter}</button>)}
              </div>
              {c.problemList[tab] && <ProblemPane key={c.problemList[tab].id} cid={id} p={c.problemList[tab]} live={live} over={!live} toast={toast} codes={codes} setCodes={setCodes} />}
            </MeCard>
          )}
          <Board board={board || c.board} />
        </>
      )}</Loading>
    </div>
  );
}
