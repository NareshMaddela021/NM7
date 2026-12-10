// nm7 Practice, Prompt challenges: one challenge (/me/practice/prompt-challenges/:role/:id). Left: the work scenario,
// the required output shape, the 2 sample inputs and a note on the hidden inputs. Right: the prompt box with its live
// token count (lib/promptChallenges/tokenizer.js, loaded only here), the warning never to paste personal or customer
// data, Check my prompt (unlimited; scored at once in the browser, lib/promptChallenges/scoring.js, then saved to my
// account, which scores it again and gives +10 points the first time I reach 90), Run on AI (disabled: Coming later),
// the score card (checklist 75 + fewer tokens 25, each must-have met or missed with a hint), the top reference prompt
// once I reach 90, and the challenge's leaderboard in my college. Stacks on phones. No AI is called anywhere.
import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { IcAlert, IcArrowLeft, IcCheckCircle, IcInfo, IcTrophy, IcX } from '../../../components/icons';
import { LIVE } from '../../../services/http';
import { HIDDEN_NOTE, LEVEL_NAME, MAX_PROMPT, POINTS, getBoard, getResult, rolePath, saveCheck, useRole } from '../../../lib/promptChallenges';
import { CHECKLIST_MAX, PASS, TOKENS_MAX, scorePrompt } from '../../../lib/promptChallenges/scoring';
import { useTokenCount } from '../../../lib/promptChallenges/tokenizer';
import { PATH as LEADERBOARD_PATH } from '../../../lib/leaderboard';
import '../../../styles/prompt-challenges.css';

const CHIP = { easy: 'mchip-ok', medium: 'mchip-warn', hard: 'mchip-bad' };
export const WARNING = 'Never paste personal or customer data (names, phone numbers, emails, ID numbers, account details) into a prompt. Use made-up examples only.';

function Bar({ label, value, max, testid }) {
  const pct = Math.round((value / max) * 100);
  return (
    <div className="pc-part" data-testid={testid}>
      <span className="small pc-part-head"><span>{label}</span><strong>{value} / {max}</strong></span>
      <span className="px-bar" role="progressbar" aria-valuenow={value} aria-valuemin={0} aria-valuemax={max} aria-label={label}><span style={{ width: `${pct}%` }} /></span>
    </div>
  );
}

export function ScoreCard({ result, save }) {
  return (
    <section className="mcard pc-score" aria-labelledby="pc-score-h" data-testid="pc-score">
      <div className="row g12 wrap between">
        <h2 className="mcard-title" id="pc-score-h">Your score</h2>
        <span className="pc-total" data-testid="pc-total"><strong>{result.score}</strong> / 100</span>
      </div>
      <Bar label="Checklist" value={result.checklist} max={CHECKLIST_MAX} testid="pc-part-checklist" />
      <Bar label="Fewer tokens" value={result.tokenPoints} max={TOKENS_MAX} testid="pc-part-tokens" />
      <ul className="pc-must" data-testid="pc-must">
        {result.results.map((m) => (
          <li key={m.id} data-ok={m.ok || undefined} data-testid={`pc-must-${m.id}`}>
            {m.ok ? <IcCheckCircle size={18} label="Met" /> : <IcX size={18} label="Missed" />}
            <span className="stack g2">
              <span>{m.text}</span>
              {!m.ok && <span className="xs muted" data-testid={`pc-hint-${m.id}`}>{m.hint}</span>}
            </span>
          </li>
        ))}
      </ul>
      <div aria-live="polite" className="small">
        {save.state === 'saving' && <span className="muted">Saving...</span>}
        {save.state === 'saved' && save.first90 && <span className="pc-points" data-testid="pc-points">+{POINTS} points for reaching {PASS}.</span>}
        {save.state === 'saved' && !save.first90 && LIVE && <span className="muted" data-testid="pc-saved">Saved. Your best: {save.best}.</span>}
        {save.state === 'failed' && <span className="error" role="alert" data-testid="pc-save-failed">{save.message || 'Your score was worked out but not saved. Check your connection and try again.'}</span>}
      </div>
    </section>
  );
}

function Board({ id, refresh }) {
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  useEffect(() => {
    if (!LIVE) return undefined;
    let on = true;
    getBoard(id).then((x) => on && setD(x), (e) => on && setErr(e?.message || 'The leaderboard did not load.'));
    return () => { on = false; };
  }, [id, refresh]);
  let body;
  if (!LIVE) body = <p className="small muted">Sign in on nm7 to see how you rank in your college.</p>;
  else if (err) body = <p className="small error" role="alert">{err}</p>;
  else if (!d) body = <p className="small muted" role="status">Loading the leaderboard...</p>;
  else if (d.state === 'no_college') body = <p className="small muted" data-testid="pc-board-none">Join your college on nm7 to see its leaderboard for this challenge.</p>;
  else if (d.state === 'unverified') body = <p className="small muted">Your college membership is not verified yet. The leaderboard shows names, so it opens once you are verified.</p>;
  else {
    body = (
      <>
        {!d.rows.length ? <p className="small muted">Nobody in {d.college?.name || 'your college'} has a score here yet. Be the first.</p> : (
          <ol className="pc-board" data-testid="pc-board">
            {d.rows.map((r) => (
              <li key={`${r.rank}-${r.name}`} data-me={r.me || undefined}>
                <span className="pc-rank">{r.rank}</span>
                <span className="pc-name">{r.me ? `${r.name} (you)` : r.name}</span>
                <span className="pc-num">{r.score}</span>
                <span className="pc-num muted">{r.tokens} tokens</span>
              </li>
            ))}
          </ol>
        )}
        {d.me && !d.rows.some((r) => r.me) && <p className="small" data-testid="pc-board-me">You: rank {d.me.rank}, {d.me.score} with {d.me.tokens} tokens.</p>}
        {d.hidden && <p className="xs muted" data-testid="pc-board-hidden">You are hidden from leaderboards. <Link to={LEADERBOARD_PATH}>Change this on the leaderboard page</Link>.</p>}
      </>
    );
  }
  return (
    <section className="mcard" aria-labelledby="pc-board-h" data-testid="pc-leaderboard">
      <div className="row g8"><IcTrophy size={18} /><h2 className="mcard-title" id="pc-board-h">Leaderboard</h2></div>
      <p className="xs muted">Best score first, then fewest tokens. Only students of your college who agreed to be shown.</p>
      {body}
    </section>
  );
}

export default function PromptChallenge() {
  const { role, id } = useParams();
  const { file, error } = useRole(role);
  const [prompt, setPrompt] = useState('');
  const [result, setResult] = useState(null);
  const [save, setSave] = useState({ state: 'idle' });
  const [kept, setKept] = useState(null); // my saved result: { best, tokens, prompt, reached90 }
  const [refresh, setRefresh] = useState(0);
  const count = useTokenCount(prompt);
  const challenge = file?.challenges.find((c) => c.id === id) || null;

  useEffect(() => {
    let on = true;
    setResult(null); setSave({ state: 'idle' }); setKept(null); setPrompt('');
    getResult(id).then((r) => { if (on && r) { setKept(r); if (r.prompt) setPrompt(r.prompt); } }, () => {});
    return () => { on = false; };
  }, [id]);

  const back = <Link className="px-back" to={rolePath(role)} data-testid="pc-back"><IcArrowLeft size={16} />{file?.title || 'Prompt challenges'}</Link>;
  if (file === undefined && !error) return <div className="stack g12">{back}<p className="muted" role="status">Loading the challenge...</p></div>;
  if (!challenge) return <div className="stack g12">{back}<p className="mcard mcard-tight" role="alert">{error || 'This challenge isn\'t here.'}</p></div>;

  const check = async () => {
    const r = scorePrompt(challenge, prompt, count.tokens);
    setResult(r);
    setSave({ state: 'saving' });
    try {
      const s = await saveCheck(challenge.id, { prompt, tokens: count.tokens, score: r.score });
      setSave({ state: 'saved', first90: !!s.first90 && s.points > 0, best: s.best });
      setKept((k) => ({ ...(k || {}), best: s.best, reached90: !!s.reached90 || !!k?.reached90 }));
      setRefresh((n) => n + 1);
    } catch (e) {
      setSave({ state: 'failed', message: e?.message });
    }
  };
  const passed = (result && result.score >= PASS) || !!kept?.reached90;
  const empty = !prompt.trim();

  return (
    <div className="stack g16" data-testid="pc-page">
      {back}
      <header className="stack g8">
        <h1 className="display me-h1">{challenge.title}</h1>
        <div className="row g8 wrap">
          <span className={`mchip ${CHIP[challenge.level]}`}>{LEVEL_NAME[challenge.level]}</span>
          <span className="small muted">{challenge.company}</span>
          {kept?.reached90 && <span className="mchip mchip-ok" data-testid="pc-passed"><IcCheckCircle size={14} />Reached {PASS}</span>}
        </div>
      </header>
      <div className="pc-grid">
        <div className="stack g16 pc-brief">
          <section className="mcard" aria-labelledby="pc-scn-h">
            <h2 className="mcard-title" id="pc-scn-h">The task</h2>
            <p className="small" data-testid="pc-scenario">{challenge.scenario}</p>
            <h3 className="pc-h3">Required output</h3>
            <p className="small" data-testid="pc-output">{challenge.output}</p>
            {challenge.outputExample && <pre className="pc-pre" aria-label="Example output">{challenge.outputExample}</pre>}
          </section>
          <section className="mcard" aria-labelledby="pc-in-h">
            <h2 className="mcard-title" id="pc-in-h">Sample inputs</h2>
            <p className="xs muted">Your prompt should work for inputs like these.</p>
            {challenge.samples.map((s, k) => (
              <div key={k} className="stack g4">
                <span className="xs muted">Input {k + 1}</span>
                <pre className="pc-pre" data-testid={`pc-sample-${k}`}>{s}</pre>
              </div>
            ))}
            <p className="small pc-hidden" data-testid="pc-hidden"><IcInfo size={16} />{HIDDEN_NOTE(challenge.hidden.length)}</p>
          </section>
        </div>
        <div className="stack g16 pc-work">
          <section className="mcard" aria-labelledby="pc-prompt-h">
            <h2 className="mcard-title" id="pc-prompt-h"><label htmlFor="pc-prompt">Your prompt</label></h2>
            <p className="pc-warn" role="note" data-testid="pc-warning"><IcAlert size={16} /><span>{WARNING}</span></p>
            <textarea id="pc-prompt" className="input pc-textarea" value={prompt} maxLength={MAX_PROMPT} onChange={(e) => setPrompt(e.target.value)}
              placeholder="Write the instructions you would give an AI for this task." rows={8} data-testid="pc-prompt" spellCheck />
            <div className="row g8 wrap between small">
              <span aria-live="polite" data-testid="pc-tokens">{count.exact ? `${count.tokens} tokens` : `About ${count.tokens} tokens${count.ready ? ' (estimate)' : ''}`}</span>
              <span className="muted" data-testid="pc-ref-tokens">Full token points at {challenge.refTokens} tokens or fewer</span>
            </div>
            <div className="row g8 wrap">
              <button type="button" className="btn btn-signal" onClick={check} disabled={empty} data-testid="pc-check">Check my prompt</button>
              <button type="button" className="btn btn-outline" disabled aria-describedby="pc-later" data-testid="pc-run">Run on AI</button>
              <span className="small muted" id="pc-later">Coming later</span>
            </div>
            <p className="xs muted">Checks are free and unlimited. A checklist scores your prompt on nm7: 75 for the 5 must-haves, 25 for using fewer tokens.</p>
          </section>
          {result && <ScoreCard result={result} save={save} />}
          {passed && (
            <section className="mcard" aria-labelledby="pc-ref-h" data-testid="pc-reference">
              <h2 className="mcard-title" id="pc-ref-h">A top prompt for this challenge</h2>
              <p className="xs muted">You reached {PASS}. Compare it with yours: {challenge.refTokens} tokens.</p>
              <pre className="pc-pre">{challenge.reference}</pre>
            </section>
          )}
          <Board id={challenge.id} refresh={refresh} />
        </div>
      </div>
    </div>
  );
}
