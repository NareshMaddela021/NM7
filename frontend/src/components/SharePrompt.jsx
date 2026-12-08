// The Share prompts (live only): after a solve, after the Daily practice set, after a mock test and on the dashboard
// ("Share my streak"). Each also asks the server for a milestone reached and not offered yet (7/30/100-day streak,
// first Hard, a new best mock score, top 10 in college this week: GET /api/me/shares/prompt offers each one once)
// and offers a card for it. After a solve: "Challenge a friend" makes a challenge link to the same problem.
import '../styles/social.css';
import { Suspense, lazy, useEffect, useState } from 'react';
import { Dialog, useToast } from './ui';
import { IcShare, IcSpark, IcUsers } from './icons';
import { LIVE } from '../services/http';
import { getFriends, makeChallenge, nextMilestone, sendMessage } from '../lib/shareCards';

const ShareCardSheet = lazy(() => import('./ShareCardSheet'));

/** The milestone the server says was just reached (once), or null. */
export function useMilestone(on = true) {
  const [m, setM] = useState(null);
  useEffect(() => {
    if (!LIVE || !on) return undefined;
    let alive = true;
    nextMilestone().then((r) => { if (alive) setM(r?.milestone || null); }, () => {});
    return () => { alive = false; };
  }, [on]);
  return m;
}

/** A challenge link for a problem I solved, then: copy it, or send it to a friend in Messages. */
function ChallengeDialog({ problemId, title, onClose }) {
  const toast = useToast();
  const [c, setC] = useState(null);
  const [friends, setFriends] = useState([]);
  const [err, setErr] = useState('');
  useEffect(() => {
    makeChallenge(problemId, title).then(setC, (e) => setErr(e.message));
    getFriends().then((d) => setFriends(d.friends || []), () => {});
  }, [problemId, title]);
  const send = async (f) => {
    try { await sendMessage(f.id, { kind: 'challenge', challenge: c.code }); toast?.(`Challenge sent to ${f.name}`); } catch (e) { toast?.(e.message); }
  };
  const copy = async () => {
    try { await navigator.clipboard.writeText(c.url); toast?.('Link copied'); } catch { toast?.('Could not copy. Select the link and copy it.'); }
  };
  return (
    <Dialog title="Challenge a friend" showTitle onClose={onClose}>
      <div className="stack g12" data-testid="challenge-dialog">
        {err && <span className="error small" role="alert">{err}</span>}
        {c && <>
          <span className="small">Your friend signs in, lands on this problem, and when they solve it you both see your time and tests passed side by side. Accepting makes you friends.</span>
          <span className="mono xs muted" style={{ overflowWrap: 'anywhere' }} data-testid="challenge-url">{c.url.replace(/^https:\/\//, '')}</span>
          <button type="button" className="btn btn-outline" onClick={copy}>Copy link</button>
          {friends.length > 0 && <ul className="stack g4 sc-plain">{friends.map((f) => <li key={f.id} className="row between g8"><span className="small">{f.name}</span><button type="button" className="btn btn-outline" style={{ minHeight: 32 }} onClick={() => send(f)} data-testid="challenge-send">Send</button></li>)}</ul>}
        </>}
      </div>
    </Dialog>
  );
}

/** `what`: { kind, item?, title? } for the card; `label`: the button; `challenge`: a problem id to challenge with. */
export default function SharePrompt({ what, label = 'Share', text, challenge, title, testid = 'share-prompt' }) {
  const milestone = useMilestone(LIVE);
  const [open, setOpen] = useState(null);
  const [chal, setChal] = useState(false);
  if (!LIVE) return null;
  return (
    <div className="sc-prompt" data-testid={testid}>
      {milestone && (
        <span className="row g8 wrap sc-milestone" data-testid="share-milestone">
          <IcSpark size={16} /><strong className="small">{milestone.text}</strong>
          <button type="button" className="btn btn-signal sc-btn" onClick={() => setOpen({ kind: 'milestone', item: milestone.key })}>Share it</button>
        </span>
      )}
      <span className="row g8 wrap">
        {text && <span className="small muted">{text}</span>}
        <button type="button" className="btn btn-outline sc-btn" onClick={() => setOpen(what)} data-testid={`${testid}-btn`}><IcShare size={16} />{label}</button>
        {challenge && <button type="button" className="btn btn-outline sc-btn" onClick={() => setChal(true)} data-testid={`${testid}-challenge`}><IcUsers size={16} />Challenge a friend</button>}
      </span>
      {open && <Suspense fallback={null}><ShareCardSheet what={open} onClose={() => setOpen(null)} /></Suspense>}
      {chal && <ChallengeDialog problemId={challenge} title={title} onClose={() => setChal(false)} />}
    </div>
  );
}
