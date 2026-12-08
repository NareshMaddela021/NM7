// Admin -> Settings -> Friend reports (backend app/social/friends.py): students' reports about a friend in Messages,
// with the reason, their note and the reported person's last few messages to them. "Dismiss" or "Done" with a note
// (written to the audit log). Nothing happens to an account automatically.
import { useState } from 'react';
import { useToast } from '../../../components/ui';
import { IcFlag } from '../../../components/icons';
import { Loading, http, useAction, useApi } from './common';

const REASON = { spam: 'Spam', harassment: 'Bullying or harassment', inappropriate: 'Something inappropriate', fake: 'Fake account', other: 'Something else' };
const REACTION = { fire: 'Fire', clap: 'Clap', muscle: 'Strong' };

function Row({ r, open, onDone }) {
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const [note, setNote] = useState('');
  const resolve = (action) => run(async () => { await http(`/api/admin/friend-reports/${r.id}/resolve`, { method: 'POST', body: { action, note } }); onDone(); }, action === 'done' ? 'Marked done' : 'Report dismissed');
  return (
    <li className="card stack g8" data-testid="friend-report">
      <strong className="small">{r.about.name || 'Deleted account'} · reported by {r.from.name}</strong>
      <span className="xs muted">{REASON[r.reason] || r.reason} · {new Date(r.at).toLocaleDateString('en-IN')}</span>
      {r.note && <span className="small" style={{ whiteSpace: 'pre-line' }}>{r.note}</span>}
      {r.messages.length > 0 && <ul className="stack g4" style={{ margin: 0, paddingLeft: 18 }}>{r.messages.map((m, i) => <li key={i} className="small">{m.kind === 'note' ? m.text : m.kind === 'reaction' ? `Reaction: ${REACTION[m.reaction] || m.reaction}` : m.kind}</li>)}</ul>}
      {open ? (
        <div className="row g8 wrap">
          <input className="input" style={{ maxWidth: 320 }} maxLength={300} placeholder="Note (optional)" value={note} onChange={(e) => setNote(e.target.value)} />
          <button type="button" className="btn btn-outline" disabled={busy} onClick={() => resolve('dismiss')}>Dismiss</button>
          <button type="button" className="btn btn-signal" disabled={busy} onClick={() => resolve('done')} data-testid="friend-report-done">Done</button>
        </div>
      ) : <span className="xs muted">{r.resolution === 'done' ? 'Done' : 'Dismissed'}{r.resolvedNote ? `: ${r.resolvedNote}` : ''}</span>}
    </li>
  );
}

export function FriendReports() {
  const [state, setState] = useState('open');
  const st = useApi(`/api/admin/friend-reports?state=${state}`);
  return (
    <section className="mcard as-sec" id="set-friend-reports" aria-label="Friend reports" data-testid="friend-reports">
      <header className="mcard-h"><span className="mcard-ic violet" aria-hidden="true"><IcFlag /></span><span className="mcard-ht"><h2 className="mcard-title">Friend reports</h2><span className="mcard-sub">Students’ reports about a friend in Messages. The reporter can also block; nothing else happens automatically.</span></span></header>
      <div className="row g8">
        <button type="button" className="chip" aria-pressed={state === 'open'} onClick={() => setState('open')}>To check</button>
        <button type="button" className="chip" aria-pressed={state === 'done'} onClick={() => setState('done')}>Done</button>
      </div>
      <Loading st={st}>{(rows) => rows.length === 0 ? <span className="small muted">{state === 'open' ? 'No reports to check.' : 'No checked reports yet.'}</span> : (
        <ul className="stack g8" style={{ listStyle: 'none', margin: 0, padding: 0 }}>{rows.map((r) => <Row key={r.id} r={r} open={state === 'open'} onDone={() => st.reload()} />)}</ul>
      )}</Loading>
    </section>
  );
}
