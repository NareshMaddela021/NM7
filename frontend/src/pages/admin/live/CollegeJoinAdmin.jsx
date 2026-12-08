// College joining check (PR C), the admin side, inside Admin -> Organizations:
//   CollegeJoining  on a college's page: its email domains (public mail services refused), the college code (rotate:
//                   the old code stops working) and the group students join through.
//   CollegeRequests on the Organizations list: students' "My college isn't listed" requests. Approve by creating the
//                   college (from the request) or linking it to one already on Nm7; reject with a reason the student
//                   is emailed. Every change goes to the organization's Activity log (server side).
import { useState } from 'react';
import { Dialog, useToast } from '../../../components/ui';
import { Chip, MeCard } from '../../me/kit';
import { parseDomains } from '../../../lib/collegeJoin';
import { IcBuilding, IcCopy, IcKey, IcRefresh } from '../../../components/icons';
import { Loading, day, emptyIf, http, useAction, useApi } from './common';

/** The college's settings, as a view (tests render it with made-up data). */
export function CollegeJoiningView({ s, groups, text, setText, group, setGroup, problem, busy, onSave, onRotate, onCopy }) {
  return (
    <MeCard title="College joining" icon={<IcKey />} className="ao-card" id="ao-college" testid="ao-college"
      sub="How students find and join this college. The college email or the college code makes a student verified; picking it from the list doesn’t.">
      <form className="stack g12" aria-label="College email domains" onSubmit={(e) => { e.preventDefault(); onSave(); }}>
        <div className="field">
          <label className="label" htmlFor="ao-cd">College email domains</label>
          <textarea id="ao-cd" className="input" rows={3} value={text} onChange={(e) => setText(e.target.value)} placeholder={'jntua.ac.in\nstudent.jntua.ac.in'} aria-describedby="ao-cd-h" />
          <span id="ao-cd-h" className="xs faint">One per line. Addresses on a subdomain match too (21a01@student.jntua.ac.in matches jntua.ac.in). Gmail, Yahoo, Outlook and other public mail services are refused.</span>
        </div>
        <div className="field">
          <label className="label" htmlFor="ao-cg">Students join through</label>
          <select id="ao-cg" className="input" value={group} onChange={(e) => setGroup(e.target.value)}>
            <option value="">{s.joinGroupId ? 'Keep the current group' : 'A “Students” group (made on the first join)'}</option>
            {groups.map((g) => <option key={g.id} value={g.id}>{g.name} ({g.code}){g.id === s.joinGroupId ? ' · current' : ''}</option>)}
          </select>
        </div>
        {problem && <p className="small" role="alert" style={{ color: 'var(--danger)' }}>{problem}</p>}
        <button type="submit" className="btn btn-signal" style={{ alignSelf: 'flex-start' }} disabled={busy || !!problem}>Save</button>
      </form>
      <div className="well stack g8" data-testid="ao-college-code">
        <strong className="small">College code</strong>
        {s.code ? (
          <span className="row g8" style={{ alignItems: 'center', flexWrap: 'wrap' }}>
            <span className="mono" style={{ fontSize: 20, letterSpacing: 2 }} data-testid="college-code">{s.code}</span>
            <button type="button" className="btn btn-outline og-btn-sm" onClick={onCopy}><IcCopy size={14} /> Copy</button>
            <span className="xs faint">Made {day(s.codeRotatedAt)}</span>
          </span>
        ) : <span className="small muted">No code yet. Make one and give it to the college’s placement office.</span>}
        <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} disabled={busy} onClick={onRotate}><IcRefresh size={14} /> {s.code ? 'Make a new code' : 'Make a code'}</button>
        {s.code && <span className="xs faint">A new code replaces this one at once: students can’t use the old code any more (students already verified stay verified).</span>}
      </div>
    </MeCard>
  );
}

export function CollegeJoining({ o }) {
  const toast = useToast();
  const st = useApi(`/api/admin/orgs/${o.id}/college`);
  const [busy, run] = useAction(toast);
  const [text, setText] = useState(null);
  const [group, setGroup] = useState('');
  return (
    <Loading st={st}>{(s) => {
      const shown = text ?? (s.emailDomains || []).join('\n');
      const { domains, problem } = parseDomains(shown);
      const save = () => run(async () => { await http(`/api/admin/orgs/${o.id}/college`, { method: 'PUT', body: { emailDomains: domains, joinGroupId: group || null } }); setText(null); setGroup(''); st.reload(); }, 'Saved');
      const rotate = () => {
        if (s.code && !window.confirm('Make a new college code? The current code stops working at once.')) return;
        run(async () => { await http(`/api/admin/orgs/${o.id}/college/code`, { method: 'POST', body: {} }); st.reload(); }, 'New code made');
      };
      const copy = () => { navigator.clipboard?.writeText(s.code).then(() => toast('Code copied'), () => toast(s.code)); };
      return <CollegeJoiningView s={s} groups={o.groupList || []} text={shown} setText={setText} group={group} setGroup={setGroup} problem={problem} busy={busy} onSave={save} onRotate={rotate} onCopy={copy} />;
    }}</Loading>
  );
}

/** One request in the queue, as a view. */
export function RequestRow({ r, busy, onApprove, onLink, onReject }) {
  return (
    <li className="mitem" data-testid="college-request" style={{ alignItems: 'flex-start', flexWrap: 'wrap' }}>
      <span className="mitem-main" style={{ minWidth: 0 }}>
        <span className="mitem-title">{r.name}</span>
        <span className="mitem-meta">{[r.city, r.state].filter(Boolean).join(', ')}{r.website ? ` · ${r.website}` : ''}{r.domain ? ` · email domain ${r.domain}` : ''}</span>
        <span className="xs faint">Asked by {r.student?.name || 'a student'} on {day(r.createdAt)}</span>
        {r.similar?.length > 0 && <span className="xs">Already on Nm7: {r.similar.map((x) => <button key={x.id} type="button" className="btn btn-ghost og-btn-sm" disabled={busy} onClick={() => onLink(x)}>Link to {x.name}{x.city ? `, ${x.city}` : ''}</button>)}</span>}
      </span>
      <span className="row g8">
        <button type="button" className="btn btn-signal og-btn-sm" disabled={busy} onClick={onApprove}>Add this college</button>
        <button type="button" className="btn btn-outline og-btn-sm" disabled={busy} onClick={onReject}>Reject</button>
      </span>
    </li>
  );
}

export function CollegeRequests() {
  const toast = useToast();
  const [status, setStatus] = useState('pending');
  const st = useApi(`/api/admin/college-requests?status=${status}`);
  const [busy, run] = useAction(toast);
  const [rejecting, setRejecting] = useState(null);
  const [reason, setReason] = useState('');
  const done = (r) => { if (r?.problem) toast(`Approved, but the student isn’t joined yet: ${r.problem}`); st.reload(); };
  const approve = (r, org) => run(async () => done(await http(`/api/admin/college-requests/${r.id}/approve`, { method: 'POST', body: org ? { orgId: org.id } : {} })), org ? `Linked to ${org.name}` : 'College added');
  return (
    <MeCard title="College requests" icon={<IcBuilding />} className="ao-card" testid="ao-college-requests"
      sub="Students ask for a college that isn’t on Nm7. Add it (the student joins, not verified) or link it to one already here."
      actions={<select aria-label="Show" className="input" value={status} onChange={(e) => setStatus(e.target.value)}><option value="pending">Waiting</option><option value="approved">Added</option><option value="rejected">Rejected</option></select>}>
      <Loading st={st} empty={emptyIf((d) => !d.length, status === 'pending' ? 'No requests waiting.' : 'Nothing here yet.')}>{(rows) => (
        <ul className="mlist">
          {rows.map((r) => (status === 'pending'
            ? <RequestRow key={r.id} r={r} busy={busy} onApprove={() => approve(r)} onLink={(o) => approve(r, o)} onReject={() => { setRejecting(r); setReason(''); }} />
            : <li key={r.id} className="mitem"><span className="mitem-main"><span className="mitem-title">{r.name}</span><span className="mitem-meta">{[r.city, r.state].filter(Boolean).join(', ')}{r.orgName ? ` · ${r.orgName}` : ''}{r.reason ? ` · ${r.reason}` : ''}</span></span><Chip tone={r.status === 'approved' ? 'ok' : 'bad'}>{r.status === 'approved' ? (r.joined ? 'Added, joined' : 'Added') : 'Rejected'}</Chip></li>))}
        </ul>
      )}</Loading>
      {rejecting && (
        <Dialog title={`Reject “${rejecting.name}”`} onClose={() => setRejecting(null)}>
          <form className="stack g12" onSubmit={(e) => { e.preventDefault(); run(async () => { await http(`/api/admin/college-requests/${rejecting.id}/reject`, { method: 'POST', body: { reason } }); setRejecting(null); st.reload(); }, 'Rejected; the student is emailed'); }}>
            <div className="field"><label className="label" htmlFor="cr-why">Why (the student sees this)</label><textarea id="cr-why" className="input" rows={3} maxLength={300} value={reason} onChange={(e) => setReason(e.target.value)} /></div>
            <button type="submit" className="btn btn-signal" style={{ alignSelf: 'flex-start' }} disabled={busy || reason.trim().length < 3}>Reject and tell the student</button>
          </form>
        </Dialog>
      )}
    </MeCard>
  );
}
