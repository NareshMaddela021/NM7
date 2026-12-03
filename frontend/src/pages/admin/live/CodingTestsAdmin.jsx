// Admin -> Coding tests (pg-hij). Two tabs:
//  - Rounds (h): every coding test round, read only: company tests (Hire now), college practice sets and drive-day
//    rounds, with status, owner and counts (invited, started, finished, average score). Filters by kind and status,
//    20 a page. No code, no candidate names.
//  - Company challenges (i): challenges companies wrote. A new or edited one is "In review" and can't be used in a
//    test until it is approved here. Approve, or send it back with a note (both go to the audit log). The switch
//    "Companies can add challenges" is OFF until it is turned on.
import { useState } from 'react';
import { useToast } from '../../../components/ui';
import { PageHead } from '../AdminUI';
import { Loading, day, http, useAction, useApi } from './common';
import '../../../styles/me-kit.css';
import '../../../styles/admin-jobs.css';

export const KIND = { company: 'Company test', college: 'Practice set', drive: 'Drive-day round' };
export const STATUS = { draft: 'Draft (not sent)', scheduled: 'Scheduled', live: 'Live', closed: 'Closed' };
export const CH_STATUS = { review: 'In review', approved: 'Approved', sent_back: 'Sent back' };

/** The query string for the rounds list. */
export const roundsQuery = (kind, status, page) => new URLSearchParams({ kind, status, page: String(page) }).toString();

function Pager({ page, size, total, onPage }) {
  const last = Math.max(1, Math.ceil(total / size));
  return (
    <div className="row g8" style={{ alignItems: 'center' }}>
      <button type="button" className="btn btn-outline btn-sm" disabled={page <= 1} onClick={() => onPage(page - 1)}>Previous</button>
      <span className="small" data-testid="ad-ct-page">Page {page} of {last} · {total} in all</span>
      <button type="button" className="btn btn-outline btn-sm" disabled={page >= last} onClick={() => onPage(page + 1)}>Next</button>
    </div>
  );
}

function Rounds() {
  const [kind, setKind] = useState('all');
  const [status, setStatus] = useState('all');
  const [page, setPage] = useState(1);
  const st = useApi(`/api/admin/playground/tests?${roundsQuery(kind, status, page)}`);
  const pick = (set) => (e) => { set(e.target.value); setPage(1); };
  return (
    <div className="stack g12">
      <div className="row g8" style={{ flexWrap: 'wrap' }}>
        <label className="small row g4">Kind
          <select className="input" style={{ height: 36, width: 'auto' }} value={kind} onChange={pick(setKind)} data-testid="ad-ct-kind">
            <option value="all">All</option>{Object.entries(KIND).map(([k, l]) => <option key={k} value={k}>{l}</option>)}
          </select>
        </label>
        <label className="small row g4">Status
          <select className="input" style={{ height: 36, width: 'auto' }} value={status} onChange={pick(setStatus)} data-testid="ad-ct-status">
            <option value="all">All</option>{Object.entries(STATUS).map(([k, l]) => <option key={k} value={k}>{l}</option>)}
          </select>
        </label>
      </div>
      <Loading st={st}>{(d) => (
        <div className="stack g8">
          {!d.items.length && <p className="small muted">No coding tests match.</p>}
          {d.items.length > 0 && (
            <div style={{ overflowX: 'auto' }}>
              <table className="table" data-testid="ad-ct-table">
                <thead><tr><th scope="col">Name</th><th scope="col">Kind</th><th scope="col">Owner</th><th scope="col">Status</th><th scope="col">Invited</th><th scope="col">Started</th><th scope="col">Finished</th><th scope="col">Average</th><th scope="col">Made</th></tr></thead>
                <tbody>{d.items.map((r) => (
                  <tr key={r.id} data-testid="ad-ct-row">
                    <td>{r.title}<div className="xs muted">{r.problem}{r.ownChallenge ? ' · the company’s own challenge' : ''} · {r.minutes} min</div></td>
                    <td>{KIND[r.kind] || r.kind}</td>
                    <td>{r.owner}<div className="xs muted">{r.ownerType === 'company' ? 'Company' : 'College'}</div></td>
                    <td>{STATUS[r.status] || r.status}{r.kind === 'drive' && r.opensAt ? <div className="xs muted">{day(r.opensAt)}</div> : null}</td>
                    <td>{r.invited}</td><td>{r.started}</td><td>{r.finished}</td><td>{r.average ?? '—'}</td><td>{day(r.createdAt)}</td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          )}
          <Pager page={d.page} size={d.size} total={d.total} onPage={setPage} />
        </div>
      )}</Loading>
    </div>
  );
}

function Tests({ label, rows }) {
  return (
    <details>
      <summary className="small">{label} ({rows.length})</summary>
      <ul className="stack g4" style={{ paddingLeft: 16 }}>{rows.map((t) => <li key={t.name} className="xs"><strong>{t.name}</strong><pre className="xs" style={{ whiteSpace: 'pre-wrap', margin: 0 }}>{`Input:\n${t.stdin}\nExpected:\n${t.expected}`}</pre></li>)}</ul>
    </details>
  );
}

function Challenge({ ch, busy, onApprove, onSendBack }) {
  const [note, setNote] = useState('');
  return (
    <li className="card-sm stack g8 adx-row" data-status={ch.status === 'review' ? 'held' : 'closed'} data-testid="ad-ch-row">
      <strong className="small">{ch.title} · {ch.company} · {CH_STATUS[ch.status] || ch.status} · version {ch.version}</strong>
      <span className="xs muted">{ch.languages.join(', ')} · {ch.minutes} min{ch.note ? ` · note: ${ch.note}` : ''}</span>
      <p className="small" style={{ whiteSpace: 'pre-wrap', margin: 0 }}>{ch.statement}</p>
      <Tests label="Visible tests" rows={ch.samples} />
      <Tests label="Hidden tests (never shown to candidates)" rows={ch.hidden} />
      {ch.status === 'review' && (
        <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'flex-end' }}>
          <button type="button" className="btn btn-signal btn-sm" disabled={busy} onClick={() => onApprove(ch.id)} data-testid="ad-ch-approve">Approve</button>
          <label className="small stack g4" style={{ flex: '1 1 240px' }}>Note for the company
            <input className="input" maxLength={1000} value={note} onChange={(e) => setNote(e.target.value)} />
          </label>
          <button type="button" className="btn btn-outline btn-sm" disabled={busy || note.trim().length < 3} onClick={() => onSendBack(ch.id, note)} data-testid="ad-ch-back">Send back</button>
        </div>
      )}
    </li>
  );
}

function Challenges() {
  const [status, setStatus] = useState('review');
  const [page, setPage] = useState(1);
  const st = useApi(`/api/admin/playground/challenges?status=${status}&page=${page}`);
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const approve = (id) => run(async () => { await http(`/api/admin/playground/challenges/${encodeURIComponent(id)}/approve`, { method: 'POST' }); st.reload(); }, 'Approved');
  const back = (id, note) => run(async () => { await http(`/api/admin/playground/challenges/${encodeURIComponent(id)}/send-back`, { method: 'POST', body: { note } }); st.reload(); }, 'Sent back');
  const toggle = (on) => run(async () => { await http('/api/admin/playground/challenges/switch', { method: 'PUT', body: { on } }); st.reload(); }, on ? 'Companies can add challenges' : 'Turned off');
  return (
    <div className="stack g12">
      <Loading st={st}>{(d) => (
        <div className="stack g12">
          <label className="small row g8" style={{ alignItems: 'center' }}>
            <input type="checkbox" checked={d.on} disabled={busy} onChange={(e) => toggle(e.target.checked)} data-testid="ad-ch-switch" />
            Companies can add their own coding challenges in Hire now (off: the screen is hidden and challenges can’t be used in new tests)
          </label>
          <label className="small row g4">Show
            <select className="input" style={{ height: 36, width: 'auto' }} value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
              {Object.entries(CH_STATUS).map(([k, l]) => <option key={k} value={k}>{l}</option>)}<option value="all">All</option>
            </select>
          </label>
          <ul className="stack g8" style={{ listStyle: 'none', padding: 0, margin: 0 }}>
            {!d.items.length && <li className="small muted adx-empty-li">Nothing here.</li>}
            {d.items.map((ch) => <Challenge key={`${ch.id}-${ch.version}`} ch={ch} busy={busy} onApprove={approve} onSendBack={back} />)}
          </ul>
          <Pager page={d.page} size={d.size} total={d.total} onPage={setPage} />
        </div>
      )}</Loading>
    </div>
  );
}

export function LiveCodingTests() {
  const [tab, setTab] = useState('rounds');
  return (
    <div className="adx stack g16">
      <PageHead title="Coding tests" sub="Company coding tests, college practice sets and drive-day rounds. Company challenges wait here for review before they can be used." />
      <div className="row g8" role="tablist" aria-label="Coding tests">
        <button type="button" role="tab" aria-selected={tab === 'rounds'} className={`btn btn-sm ${tab === 'rounds' ? 'btn-signal' : 'btn-outline'}`} onClick={() => setTab('rounds')}>Rounds</button>
        <button type="button" role="tab" aria-selected={tab === 'challenges'} className={`btn btn-sm ${tab === 'challenges' ? 'btn-signal' : 'btn-outline'}`} onClick={() => setTab('challenges')} data-testid="ad-ct-tab-ch">Company challenges</button>
      </div>
      {tab === 'rounds' ? <Rounds /> : <Challenges />}
    </div>
  );
}
