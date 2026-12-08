// Admin > Team and access (PR U2), and "Make team member" on a user page. Only Owners see these; the server checks
// every rule again (backend/app/admin/team.py): the Owner's own authenticator code for adding someone and for a role
// change, at least one active Owner, access ending on the "access until" date, the audit log and the owner email.
// The invited person sets their own admin password and authenticator on /admin/invite: nobody hands one over.
import { useEffect, useState } from 'react';
import { Dialog, useToast } from '../../../components/ui';
import { useAuth } from '../../../lib/auth';
import { actionWords } from '../../../lib/activityWords';
import { Chip } from '../../me/kit';
import { CUSTOM_SECTIONS, ROLES, SECTION_LABELS, roleText } from '../roles';
import { auditText } from './auditText';
import { Loading, day, emptyIf, http, useAction, useApi, when } from './common';
import { Hero, Initial } from './SetupKit';
import { IcCheckCircle, IcFile, IcLock, IcMail, IcShield, IcUsers } from '../../../components/icons';

export const ROLE_ORDER = ['owner', 'ops', 'finance', 'support', 'quality', 'jobs_companies', 'colleges', 'content', 'practice', 'custom'];
export const INVITE_HOURS = 48;

/** Tomorrow in India (IST) as YYYY-MM-DD: the earliest "access until" date. */
export function tomorrowIst(at = Date.now()) {
  return new Date(at + 5.5 * 3600e3 + 86400e3).toISOString().slice(0, 10);
}
/** 'YYYY-MM-DD' -> '20 Dec 2026' (the date as picked, whatever the browser's time zone); none: 'No end date'. */
export function untilText(v) {
  return v ? new Date(`${v}T00:00:00Z`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' }) : 'No end date';
}
/** Whether a role choice can be sent: Custom needs a tick; an Owner has no end date. */
export function choiceIssue({ role, sections = [], accessUntil = '' }) {
  if (!ROLES[role]) return 'Pick a role.';
  if (role === 'custom' && !sections.length) return 'Tick at least one section.';
  if (role === 'owner' && accessUntil) return 'Owners have no end date.';
  return '';
}
export const codeReady = (code) => /^\d{6}$/.test(code);

export const STATUS = {
  active: ['Active', 'ok'], invited: ['Invite sent', 'warn'], off: ['Switched off', 'bad'], ended: ['Access ended', 'neutral'],
};

/** Role, Custom ticks and the optional "access until" date (step 1, and the Change role dialog). */
export function RolePicker({ value, onChange, idp = 'rp' }) {
  const set = (patch) => onChange({ ...value, ...patch });
  const issue = choiceIssue(value);
  return (
    <div className="stack g12">
      <div className="field"><label className="label" htmlFor={`${idp}-role`}>Role</label>
        <select id={`${idp}-role`} className="input" value={value.role} onChange={(e) => set({ role: e.target.value, ...(e.target.value === 'owner' ? { accessUntil: '' } : {}) })}>
          {ROLE_ORDER.map((k) => <option key={k} value={k}>{ROLES[k].label}</option>)}
        </select>
        {value.role !== 'custom' && <span className="xs faint">Opens: {ROLES[value.role]?.can.map((s) => SECTION_LABELS[s] || s).join('; ') || 'nothing'}</span>}
      </div>
      {value.role === 'custom' && (
        <fieldset className="stack g4" style={{ border: 0, padding: 0, margin: 0 }} data-testid="custom-ticks">
          <legend className="label">Sections they can open</legend>
          {CUSTOM_SECTIONS.map((s) => (
            <label key={s} className="row g8 small">
              <input type="checkbox" checked={value.sections.includes(s)} onChange={(e) => set({ sections: e.target.checked ? [...value.sections, s].sort() : value.sections.filter((x) => x !== s) })} />
              {SECTION_LABELS[s]}
            </label>
          ))}
          <span className="xs faint">Team and access is for Owners only.</span>
        </fieldset>
      )}
      <div className="field"><label className="label" htmlFor={`${idp}-until`}>Access until (optional)</label>
        <input id={`${idp}-until`} type="date" className="input" min={tomorrowIst()} value={value.accessUntil} disabled={value.role === 'owner'} onChange={(e) => set({ accessUntil: e.target.value })} />
        <span className="xs faint">{value.role === 'owner' ? 'Owners have no end date.' : 'Access ends at the start of this day (India time). Leave empty for no end date.'}</span>
      </div>
      {issue && <span className="xs" role="status" style={{ color: 'var(--danger)' }}>{issue}</span>}
    </div>
  );
}

/** The Owner's own 6-digit authenticator code. */
export function OwnerCode({ value, onChange, id = 'owner-code' }) {
  return (
    <div className="field"><label className="label" htmlFor={id}>Your authenticator code</label>
      <input id={id} className="input mono" inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={value} onChange={(e) => onChange(e.target.value.replace(/\D/g, '').slice(0, 6))} placeholder="6 digits" />
      <span className="xs faint">The code from your own authenticator app, to confirm it is you.</span>
    </div>
  );
}

/** "Make team member" on a user page: 1 role and date, 2 the Owner's code, 3 the emailed invite (48 hours). */
export function MakeTeamMember({ person, onClose, onDone, send = (body) => http('/api/admin/team/invite', { method: 'POST', body }) }) {
  const [step, setStep] = useState(1);
  const [choice, setChoice] = useState({ role: 'support', sections: [], accessUntil: '' });
  const [code, setCode] = useState('');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const [done, setDone] = useState(null);
  const go = async (e) => {
    e.preventDefault();
    if (busy || !codeReady(code)) return;
    setBusy(true); setErr('');
    try {
      const r = await send({ userId: person.id, role: choice.role, sections: choice.role === 'custom' ? choice.sections : [], accessUntil: choice.accessUntil || null, code });
      setDone(r); setStep(3); onDone?.(r);
    } catch (x) { setErr(x?.message || 'That didn’t work. Please try again.'); setCode(''); } finally { setBusy(false); }
  };
  return (
    <Dialog title="Make team member" onClose={onClose} showTitle>
      <div className="stack g12" data-testid="make-team-member">
        <span className="xs faint">Step {step} of 3 · {person.name} ({person.email})</span>
        {step === 1 && (
          <form className="stack g12" onSubmit={(e) => { e.preventDefault(); if (!choiceIssue(choice)) setStep(2); }}>
            <RolePicker value={choice} onChange={setChoice} idp="mtm" />
            <div className="row g8"><button type="submit" className="btn btn-signal" style={{ minHeight: 44 }} disabled={!!choiceIssue(choice)}>Next</button>
              <button type="button" className="btn btn-ghost" style={{ minHeight: 44 }} onClick={onClose}>Cancel</button></div>
          </form>
        )}
        {step === 2 && (
          <form className="stack g12" onSubmit={go}>
            <p className="small">Adding <strong>{person.name}</strong> as <strong>{roleText(choice.role, choice.sections)}</strong>, access until {untilText(choice.accessUntil)}.</p>
            <OwnerCode value={code} onChange={setCode} id="mtm-code" />
            {err && <span className="small" role="alert" style={{ color: 'var(--danger)' }}>{err}</span>}
            <div className="row g8"><button type="submit" className="btn btn-signal" style={{ minHeight: 44 }} disabled={busy || !codeReady(code)}>{busy ? 'Sending…' : 'Send invite'}</button>
              <button type="button" className="btn btn-ghost" style={{ minHeight: 44 }} onClick={() => setStep(1)} disabled={busy}>Back</button></div>
          </form>
        )}
        {step === 3 && done && (
          <div className="stack g12" role="status">
            <span className="row g8"><IcMail /><strong>Invite emailed to {person.email}</strong></span>
            <span className="small">It works once, for {INVITE_HOURS} hours (until {when(done.inviteExpiresAt)}). Signed in to their own Nm7 account, they set their own admin password and authenticator app. Nobody else sees the password.</span>
            <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start', minHeight: 44 }} onClick={onClose}>Done</button>
          </div>
        )}
      </div>
    </Dialog>
  );
}

/** The user page badge: Team member, role, added by, date. */
export function TeamBadge({ m }) {
  if (!m) return null;
  const [label, tone] = STATUS[m.status] || [m.status, 'neutral'];
  return (
    <span className="row g8 small" data-testid="team-badge" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
      <Chip tone="accent"><IcShield size={12} /> Team member</Chip>
      <span>{m.roleLabel}</span>
      <span className="xs faint">Added by {m.addedBy || 'the CLI'} · {day(m.addedAt)}</span>
      {m.status !== 'active' && <Chip tone={tone}>{label}</Chip>}
    </span>
  );
}

/** Change role (and access until): needs the Owner's code and signs that admin out. */
export function ChangeRoleDialog({ member, onClose, onSave }) {
  const [choice, setChoice] = useState({ role: member.role, sections: member.sections || [], accessUntil: member.accessUntil || '' });
  const [code, setCode] = useState('');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const ready = !choiceIssue(choice) && codeReady(code);
  const go = async (e) => {
    e.preventDefault();
    if (!ready || busy) return;
    setBusy(true); setErr('');
    try { await onSave({ role: choice.role, sections: choice.role === 'custom' ? choice.sections : [], accessUntil: choice.accessUntil || null, code }); } catch (x) { setErr(x?.message || 'That didn’t work. Please try again.'); setCode(''); setBusy(false); }
  };
  return (
    <Dialog title={`Change role: ${member.name}`} onClose={onClose} showTitle>
      <form className="stack g12" onSubmit={go} data-testid="change-role">
        <RolePicker value={choice} onChange={setChoice} idp="cr" />
        <span className="small">They are signed out and sign in again with the new role.</span>
        <OwnerCode value={code} onChange={setCode} id="cr-code" />
        {err && <span className="small" role="alert" style={{ color: 'var(--danger)' }}>{err}</span>}
        <div className="row g8"><button type="submit" className="btn btn-signal" style={{ minHeight: 44 }} disabled={!ready || busy}>{busy ? 'Saving…' : 'Change role'}</button>
          <button type="button" className="btn btn-ghost" style={{ minHeight: 44 }} onClick={onClose}>Cancel</button></div>
      </form>
    </Dialog>
  );
}

/** The team table: role, two-step status, access until, last sign-in, added by; change role, switch off, remove. */
export function TeamTable({ team, meId, busy, onChangeRole, onSwitch, onRemove }) {
  return (
    <div className="table-wrap" tabIndex={0} role="region" aria-label="Team. Scroll sideways to see all columns">
      <table className="table" data-testid="team-table">
        <thead><tr><th>Name</th><th>Role</th><th>Two-step</th><th>Access until</th><th>Last sign-in</th><th>Added by</th><th>Actions</th></tr></thead>
        <tbody>{team.map((t) => {
          const [label, tone] = STATUS[t.status] || [t.status, 'neutral'];
          const me = t.id === meId;
          return (
            <tr key={t.id} data-testid="team-row" className={t.disabled ? 'is-off' : ''}>
              <td><span className="as-name"><Initial name={t.name} /><span className="small"><strong>{t.name}</strong>{me ? ' (you)' : ''}<div className="xs faint">{t.email}{t.nm7Id ? ` · ${t.nm7Id}` : ''}</div></span></span></td>
              <td className="small">{t.roleLabel}{t.status !== 'active' && <div><Chip tone={tone}>{label}</Chip>{t.inviteExpiresAt ? <span className="xs faint"> until {when(t.inviteExpiresAt)}</span> : null}</div>}</td>
              <td><Chip tone={t.twoStep ? 'ok' : 'warn'}>{t.twoStep ? 'Set up' : 'Not set up'}</Chip></td>
              <td className="small">{untilText(t.accessUntil)}</td>
              <td className="small">{when(t.lastLogin)}</td>
              <td className="small">{t.addedBy || '—'}{t.addedAt ? <div className="xs faint">{day(t.addedAt)}</div> : null}</td>
              <td><span className="row g8" style={{ flexWrap: 'wrap' }}>
                <button type="button" className="link-btn small" disabled={busy} onClick={() => onChangeRole(t)}>Change role</button>
                {!me && <button type="button" className="link-btn small" disabled={busy} onClick={() => onSwitch(t, !t.disabled)}>{t.disabled ? 'Switch on' : 'Switch off'}</button>}
                {!me && <button type="button" className="link-btn small" style={{ color: 'var(--danger)' }} disabled={busy} onClick={() => onRemove(t)}>Remove</button>}
              </span></td>
            </tr>
          );
        })}</tbody>
      </table>
    </div>
  );
}

function RemoveDialog({ member, onClose, onRemove }) {
  const [busy, setBusy] = useState(false);
  return (
    <Dialog title={`Remove ${member.name}?`} onClose={onClose} showTitle>
      <div className="stack g12" data-testid="remove-member">
        <p className="small">Their admin sign-in stops working for good and they are signed out. Their own Nm7 account is not changed. The audit log keeps what they did. To add them again later, use Make team member on their user page.</p>
        <div className="row g8"><button type="button" className="btn btn-signal" style={{ minHeight: 44, background: 'var(--danger)' }} disabled={busy} onClick={async () => { setBusy(true); try { await onRemove(); } finally { setBusy(false); } }}>Remove</button>
          <button type="button" className="btn btn-ghost" style={{ minHeight: 44 }} onClick={onClose}>Cancel</button></div>
      </div>
    </Dialog>
  );
}

export function LiveTeam() {
  const toast = useToast();
  const { user } = useAuth();
  const st = useApi('/api/admin/team');
  const [busy, run] = useAction(toast);
  const [changing, setChanging] = useState(null);
  const [removing, setRemoving] = useState(null);
  const [action, setAction] = useState(''); // what's typed
  const [filter, setFilter] = useState(''); // what's asked for: 300 ms after typing stops, not on every key
  useEffect(() => { const t = setTimeout(() => setFilter(action.trim()), 300); return () => clearTimeout(t); }, [action]);
  const log = useApi(`/api/admin/audit-log?limit=100${filter ? `&action=${encodeURIComponent(filter)}` : ''}`);
  const after = () => { st.reload(); log.reload(); };
  return (
    <>
      <Hero icon={<IcLock />} title="Team and access" sub="Add people from their user page (Make team member). They set their own password and authenticator. Role changes need your code and sign that person out."
        stats={st.data ? [['Team members', st.data.length], ['Two-step set up', st.data.filter((t) => t.twoStep).length, 'ok'], ['Invites waiting', st.data.filter((t) => t.status === 'invited').length], ['Switched off', st.data.filter((t) => t.disabled).length]] : null} />
      <section className="mcard stack g12" aria-label="Team">
        <span className="as-name"><span className="mcard-ic violet" aria-hidden="true"><IcUsers /></span><h2 className="mcard-title">Team</h2></span>
        <Loading st={st} empty={emptyIf((d) => !d.length, 'No team members.')}>{(team) => (
          <TeamTable team={team} meId={user?.id} busy={busy} onChangeRole={setChanging}
            onSwitch={(t, off) => run(async () => { await http(`/api/admin/team/${t.id}/switch`, { method: 'POST', body: { off } }); after(); }, off ? 'Switched off and signed out' : 'Switched on')}
            onRemove={setRemoving} />
        )}</Loading>
        <span className="xs faint row g8"><IcCheckCircle size={14} /> There is always at least one active Owner. Access ends by itself on the “access until” date. Every change is in the audit log below and emailed to the owner.</span>
      </section>
      {changing && <ChangeRoleDialog member={changing} onClose={() => setChanging(null)} onSave={async (body) => { await http(`/api/admin/team/${changing.id}`, { method: 'PATCH', body }); setChanging(null); toast('Role changed. They were signed out.'); after(); }} />}
      {removing && <RemoveDialog member={removing} onClose={() => setRemoving(null)} onRemove={() => run(async () => { await http(`/api/admin/team/${removing.id}`, { method: 'DELETE' }); setRemoving(null); after(); }, 'Removed from the team')} />}

      <section className="mcard as-audit" aria-label="Audit log">
        <div className="row between g8" style={{ flexWrap: 'wrap' }}><span className="as-name"><span className="mcard-ic violet" aria-hidden="true"><IcFile /></span><h2 className="mcard-title">Audit log</h2></span>
          <label className="row g8 small">Action <input className="input" style={{ height: 36, width: 200 }} placeholder="e.g. team.role_changed" value={action} onChange={(e) => setAction(e.target.value)} /></label></div>
        {filter && log.data?.length === 0 ? (
          <div className="well row between g8 small" role="status" style={{ padding: 16 }}>
            <span>No entries match “{filter}”.</span>
            <button type="button" className="btn btn-outline" style={{ minHeight: 34 }} onClick={() => { setAction(''); setFilter(''); }}>Clear</button>
          </div>
        ) : <Loading st={log} empty={emptyIf((d) => !d.length, 'Nothing logged yet.')}>{(rows) => (
          <div className="table-wrap" tabIndex={0} role="region" aria-label="Table — scroll sideways to see all columns"><table className="table"><thead><tr><th>#</th><th>When</th><th>Who</th><th>Action</th><th>Target</th><th>Details</th></tr></thead>
            <tbody>{rows.map((a) => <tr key={a.id}><td className="xs mono">{a.id}</td><td className="small">{when(a.at)}</td><td className="small">{a.actorName || 'System / customer'}</td><td className="small" title={a.action}>{actionWords(a.action)}</td><td className="small mono">{a.target || '—'}</td><td className="xs" style={{ maxWidth: 320, overflowWrap: 'anywhere' }}>{auditText(a.data)}</td></tr>)}</tbody></table></div>
        )}</Loading>}
      </section>
    </>
  );
}
