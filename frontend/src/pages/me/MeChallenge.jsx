// A friend challenge, nm7.si/me/challenge/<code> (signed in; backend app/social/friends.py). The friend accepts: both
// become friends (the link was the sender's yes) and the friend lands on the problem. Once they solve it, both see
// "You vs friend": time and tests passed.
import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { MeHead } from './MeLayout';
import { Spinner } from '../../components/ui';
import { acceptChallenge, getChallenge, resultText } from '../../lib/shareCards';
import '../../styles/social.css';

const LEVEL = { easy: 'Easy', medium: 'Medium', hard: 'Hard' };

/** "You vs friend" rows. */
export function VsTable({ rows }) {
  if (!rows?.length) return null;
  return (
    <div className="table-wrap" data-testid="vs-table">
      <table className="table mtable">
        <thead><tr><th>Friend</th><th>You</th><th>Them</th></tr></thead>
        <tbody>{rows.map((r) => (
          <tr key={r.friend.id}><th scope="row" className="small">You vs {r.friend.name}</th><td className="small">{resultText(r.you)}</td><td className="small">{resultText(r.them)}</td></tr>
        ))}</tbody>
      </table>
    </div>
  );
}

export default function ChallengePage() {
  const { code } = useParams();
  const go = useNavigate();
  const [c, setC] = useState(null);
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => { getChallenge(code).then(setC, (e) => setErr(e.message || 'This challenge didn’t load.')); }, [code]);
  const accept = async () => {
    setBusy(true);
    try { const r = await acceptChallenge(code); go(r.path); } catch (e) { setErr(e.message); setBusy(false); }
  };
  if (err) return <div className="stack g12"><MeHead title="Friend challenge" /><p className="px-note bad" role="alert">{err}</p><Link to="/me/messages?tab=friends">Friends</Link></div>;
  if (!c) return <Spinner />;
  const p = c.problem;
  const name = `${p.title || 'A practice problem'}${LEVEL[p.level] ? ` (${LEVEL[p.level]})` : ''}`;
  return (
    <div className="stack g16" data-testid="challenge-page">
      <MeHead title="Friend challenge" sub={c.mine ? 'Your challenge. Send the link to a friend.' : `${c.from.name} challenged you.`} />
      <section className="mcard stack g12">
        <strong>{name}</strong>
        {c.mine || c.accepted
          ? <Link className="btn btn-outline" to={p.path} style={{ alignSelf: 'flex-start' }}>Open the problem</Link>
          : <>
              <span className="small muted">Accepting makes you and {c.from.name} friends on Nm7. Then solve it: you both see your time and tests passed.</span>
              <button type="button" className="btn btn-signal" onClick={accept} disabled={busy} style={{ alignSelf: 'flex-start' }} data-testid="challenge-accept">Accept and solve</button>
            </>}
        <VsTable rows={c.vs} />
      </section>
    </div>
  );
}
