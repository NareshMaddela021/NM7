// Admin > Users (PR U1): the Users list (was Customers in Customers & support; /admin/customers still opens it) with
// search and filters, and the user page /admin/users/<id> with its tabs, actions and internal notes.
// The server decides everything: which tabs and actions a role gets (roles.py USER_TABS / USER_ACTIONS), and every
// page view, phone Show, expert-messages open and action is logged there. Nothing here is trusted for access.
import { useState } from 'react';
import { Link, Navigate, useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import ActivityGrid from '../../../components/ActivityGrid';
import Nm7Id from '../../../components/Nm7Id';
import { Dialog, useToast } from '../../../components/ui';
import { Tabs } from '../AdminUI';
import { USER_TAB_LABELS } from '../roles';
import { Chip } from '../../me/kit';
import { Hero, Initial } from './SetupKit';
import { Loading, day, emptyIf, http, rupees, useAction, useApi, when } from './common';
import { Deletions, Tickets, ViewAsUser } from './PeoplePages';
import { MakeTeamMember, TeamBadge } from './TeamAccess';
import { IcLock, IcPhone, IcUsers } from '../../../components/icons';

export const STATUS = { active: ['Active', 'ok'], paused: ['Paused', 'bad'], unverified: ['Email not confirmed', 'warn'], deleting: ['Deletion in 7 days', 'warn'] };
export const PLAN = { free: 'Free', paid: 'Paid', pass: 'Annual pass' };
export const ACTIONS = {
  resend_verification: ['Resend verification email', 'Emails a new code to confirm their address.'],
  pause: ['Pause account', 'They are signed out everywhere and can’t sign in until you unpause.'],
  unpause: ['Unpause account', 'They can sign in again.'],
  sign_out: ['Sign out of all devices', 'Every signed-in browser and phone is signed out.'],
  open_ticket: ['Open a support ticket', 'A ticket on their account, for the team to follow up.'],
  export: ['Start data export', 'Emails them how to download all their data (Profile & settings > Download my data). No copy comes to you.'],
  delete: ['Start deletion', 'Erases the account in 7 days under the usual rules; they can sign in and undo it until then.'],
};
export const MIN_REASON = 5;

/** The list's API path from the search box and filters (empty values left out). */
export function usersPath({ q = '', plan = '', joined = '', college = '', activity = '' } = {}) {
  const p = new URLSearchParams({ limit: '100' });
  for (const [k, v] of Object.entries({ q: q.trim(), plan, joined, college, activity })) if (v) p.set(k, v);
  return `/api/admin/users?${p}`;
}

/** Where an old /admin/customers link goes: ?id=X opens that user's page; anything else keeps its query. */
export function oldCustomersTarget(search = '') {
  const id = new URLSearchParams(search).get('id');
  return id ? `/admin/users/${encodeURIComponent(id)}` : `/admin/users${search || ''}`;
}

export function OldCustomersRedirect() {
  const { search } = useLocation();
  return <Navigate to={oldCustomersTarget(search)} replace />;
}

/* ---------- the list ---------- */

export function LiveUsers() {
  const [params, setParams] = useSearchParams();
  const tab = params.get('tab') || 'users';
  return (
    <>
      <Hero icon={<IcUsers />} title="Users" sub="Every account: search by name, email, phone, user ID, nm7 ID or college roll number. Support tickets and deletion requests too." />
      <div className="as-bar"><Tabs label="View" tabs={[['users', 'Users'], ['tickets', 'Support tickets'], ['deletions', 'Deletion requests']]} value={tab} onChange={(v) => setParams({ tab: v })} /></div>
      {tab === 'users' ? <UsersList /> : tab === 'tickets' ? <Tickets /> : <Deletions />}
    </>
  );
}

const sel = (id, label, value, onChange, options) => (
  <label className="row g4 small" htmlFor={id}><span className="sr-only">{label}</span>
    <select id={id} className="input" aria-label={label} style={{ height: 40, width: 'auto' }} value={value} onChange={(e) => onChange(e.target.value)}>
      {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
    </select>
  </label>
);

export function UsersFilters({ f, setF, colleges = [] }) {
  const set = (k) => (v) => setF({ ...f, [k]: v });
  return (
    <div className="row g8" role="group" aria-label="Filters" style={{ flexWrap: 'wrap' }}>
      {sel('u-plan', 'Plan', f.plan, set('plan'), [['', 'Any plan'], ['free', 'Free'], ['paid', 'Paid'], ['pass', 'Annual pass']])}
      {sel('u-joined', 'Joined', f.joined, set('joined'), [['', 'Joined any time'], ['7', 'Joined in 7 days'], ['30', 'Joined in 30 days'], ['90', 'Joined in 90 days'], ['365', 'Joined in a year']])}
      {sel('u-college', 'College', f.college, set('college'), [['', 'Any college'], ...colleges.map((c) => [c.id, c.name])])}
      {sel('u-activity', 'Activity', f.activity, set('activity'), [['', 'Any activity'], ['active7', 'Active in 7 days'], ['inactive30', 'Inactive 30+ days']])}
    </div>
  );
}

function UsersList() {
  const navigate = useNavigate();
  const [q, setQ] = useState('');
  const [f, setF] = useState({ q: '', plan: '', joined: '', college: '', activity: '' });
  const st = useApi(usersPath(f));
  const colleges = useApi('/api/admin/users/colleges');
  return (
    <>
      <form className="as-bar" role="search" onSubmit={(e) => { e.preventDefault(); setF({ ...f, q }); }}>
        <label htmlFor="u-q" className="sr-only">Search users</label>
        <input id="u-q" className="input" style={{ height: 40, width: 320, maxWidth: '100%' }} placeholder="Name, email, phone, user ID, nm7 ID or roll no." value={q} onChange={(e) => setQ(e.target.value)} />
        <button type="submit" className="btn btn-outline" style={{ minHeight: 40 }}>Search</button>
        {f.q && <span className="xs muted">Showing results for “{f.q}”</span>}
      </form>
      <UsersFilters f={f} setF={setF} colleges={colleges.data || []} />
      <Loading st={st} failText={f.q ? 'Search couldn’t run. Try different words.' : undefined} empty={emptyIf((d) => !d.items.length, f.q ? 'No users match.' : 'No users yet.')}>{(d) => (
        <div className="mcard as-tcard">
          <div className="table-wrap" tabIndex={0} role="region" aria-label="Table, scroll sideways to see all columns">
            <UsersTable items={d.items} onOpen={(id) => navigate(`/admin/users/${id}`)} />
          </div>
          <div className="xs faint as-tcard-f">{d.total} user(s)</div>
        </div>
      )}</Loading>
    </>
  );
}

export function UsersTable({ items, onOpen }) {
  return (
    <table className="table mtable" data-testid="users-table">
      <thead><tr><th scope="col">Name</th><th scope="col">Joined</th><th scope="col">Last active</th><th scope="col">College</th><th scope="col">Plan</th><th scope="col">Points</th><th scope="col">Orders</th><th scope="col">Status</th></tr></thead>
      <tbody>{items.map((u) => {
        const [label, tone] = STATUS[u.status] || [u.status, 'neutral'];
        return (
          <tr key={u.id} onClick={() => onOpen(u.id)} style={{ cursor: 'pointer' }} data-testid="user-row">
            <td className="small"><span className="as-name"><Initial name={u.name} /><span>
              <Link to={`/admin/users/${u.id}`} className="link-btn small" onClick={(e) => e.stopPropagation()}>{u.name || '(no name)'}</Link>
              <div className="xs faint">{u.email}</div>
              {u.nm7Id && <div className="xs faint mono">{u.nm7Id}</div>}
              {u.match && <div className="xs"><Chip>Roll {u.match.roll} · {u.match.college}</Chip></div>}
            </span></span></td>
            <td className="small" data-label="Joined">{day(u.joined)}</td>
            <td className="small" data-label="Last active">{day(u.lastActive)}</td>
            <td className="small" data-label="College">{u.college || '—'}</td>
            <td className="small" data-label="Plan">{PLAN[u.plan] || u.plan}</td>
            <td className="small as-num" data-label="Points">{u.points}</td>
            <td className="small as-num" data-label="Orders">{u.orders}</td>
            <td data-label="Status"><Chip tone={tone}>{label}</Chip></td>
          </tr>
        );
      })}</tbody>
    </table>
  );
}

/* ---------- dialogs ---------- */

/** Asks for a reason (at least MIN_REASON letters) before a reveal or an action; `children` adds more fields. */
export function ReasonDialog({ title, sub, cta = 'Continue', onSubmit, onClose, children, ready = true }) {
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const ok = reason.trim().length >= MIN_REASON && ready;
  const go = async (e) => {
    e.preventDefault();
    if (!ok || busy) return;
    setBusy(true); setErr('');
    try { await onSubmit(reason.trim()); } catch (x) { setErr(x?.message || 'That didn’t work. Please try again.'); setBusy(false); }
  };
  return (
    <Dialog title={title} onClose={onClose} showTitle>
      <form className="stack g12" onSubmit={go} data-testid="reason-dialog">
        {sub && <p className="small muted">{sub}</p>}
        {children}
        <div className="field"><label className="label" htmlFor="rd-reason">Reason</label>
          <textarea id="rd-reason" className="input" rows={2} maxLength={300} required value={reason} onChange={(e) => setReason(e.target.value)} placeholder="For example: ticket T-1041, asked to call back" aria-describedby="rd-reason-h" />
          <span id="rd-reason-h" className="xs faint">Saved in the audit log with your name and the time.</span></div>
        {err && <span className="small" role="alert" style={{ color: 'var(--danger)' }}>{err}</span>}
        <div className="row g8"><button type="submit" className="btn btn-signal" style={{ minHeight: 44 }} disabled={!ok || busy}>{busy ? 'Working…' : cta}</button>
          <button type="button" className="btn btn-ghost" style={{ minHeight: 44 }} onClick={onClose}>Cancel</button></div>
      </form>
    </Dialog>
  );
}

/** The masked phone and its Show button (a reason first; the server logs it). */
export function PhoneField({ masked, hasPhone, onShow }) {
  const [open, setOpen] = useState(false);
  const [full, setFull] = useState('');
  if (!hasPhone) return <span className="small muted">No phone number</span>;
  return (
    <span className="row g8" style={{ alignItems: 'center', flexWrap: 'wrap' }} data-testid="phone-field">
      <span className="small mono">{full || masked}</span>
      {!full && <button type="button" className="btn btn-outline" style={{ minHeight: 32 }} onClick={() => setOpen(true)}><span aria-hidden="true"><IcPhone size={14} /></span> Show</button>}
      {open && <ReasonDialog title="Show the full phone number" sub="Say why you need it. This is written to the audit log." cta="Show number" onClose={() => setOpen(false)}
        onSubmit={async (reason) => { setFull(await onShow(reason)); setOpen(false); }} />}
    </span>
  );
}

/* ---------- the user page ---------- */

const row = (label, value) => <div className="row between g8 small" key={label} style={{ flexWrap: 'wrap' }}><span className="muted">{label}</span><span style={{ textAlign: 'right' }}>{value ?? '—'}</span></div>;
const list = (items, render, empty) => (items?.length ? <ul className="mlist">{items.map(render)}</ul> : <span className="xs muted">{empty}</span>);

export function OverviewTab({ d, onShowPhone }) {
  const [label, tone] = STATUS[d.status] || [d.status, 'neutral'];
  return (
    <div className="stack g8" data-testid="tab-overview">
      {row('Name', d.name)}
      {row('Email', <span>{d.email} {d.verified ? <Chip tone="ok">Verified</Chip> : <Chip tone="warn">Not confirmed</Chip>}</span>)}
      {row('Phone', <PhoneField masked={d.phone} hasPhone={d.hasPhone} onShow={onShowPhone} />)}
      {row('City', d.city || '—')}
      {row('Sign-in', d.signIn?.length ? d.signIn.map((m) => (m === 'google' ? 'Google' : 'Email and password')).join(', ') : '—')}
      {row('Plan', `${d.plan?.label || '—'}${d.plan?.until ? ` until ${day(d.plan.until)}` : ''}`)}
      {row('Joined', day(d.joined))}
      {row('Last active', `${when(d.lastActive)}${d.device ? ` · ${d.device}` : ''}`)}
      {row('Status', <span><Chip tone={tone}>{label}</Chip>{d.deletion?.eraseAt ? <span className="xs muted"> erased on {day(d.deletion.eraseAt)}</span> : null}</span>)}
    </div>
  );
}

export function ProfileTab({ d }) {
  return (
    <div className="stack g12" data-testid="tab-profile">
      <div className="as-block"><strong className="small">College</strong>
        {list(d.colleges, (c, i) => <li key={i} className="small as-line">{c.college}{c.group ? ` · ${c.group}` : ''} · {c.verified}{c.branch ? ` · ${c.branch}` : ''}{c.year ? ` · ${c.year}` : ''}{c.roll ? ` · roll ${c.roll}` : ''}{c.left ? ' · left' : ''}</li>, 'No college.')}
      </div>
      {row('Target roles', d.targetRoles?.join(', ') || '—')}
      {row('Skills', d.skills?.join(', ') || '—')}
      {row('Job Profile', d.jobProfile?.exists ? `Filled in · updated ${day(d.jobProfile.updated)}` : 'Not started')}
      {row('Public link', d.jobProfile?.publicLink ? `${d.jobProfile.publicLink} · ${d.jobProfile.shared ? 'shared' : 'turned off'}` : 'None')}
      {row('Shared with experts', d.jobProfile?.sharedWithExperts ? 'Yes' : 'No')}
      {row('Show activity', d.showActivity ? 'On' : 'Off')}
    </div>
  );
}

export function ResumesTab({ d }) {
  return list(d.resumes, (r) => (
    <li key={r.id} className="small as-line" data-testid="resume-row">{r.name}{r.active ? ' (main)' : ''} · {r.template || 'template not set'} · ATS {r.ats ?? '—'} · edited {day(r.edited)} · downloads {r.downloads ?? 'not counted'}</li>
  ), 'No resumes.');
}

export function PracticeTab({ d }) {
  const s = d.points || {};
  return (
    <div className="stack g12" data-testid="tab-practice">
      <div className="row g16 small" style={{ flexWrap: 'wrap' }}>
        <span>Points <strong>{s.total ?? 0}</strong></span><span>Streak <strong>{s.currentStreak ?? 0}</strong> days (best {s.bestStreak ?? 0})</span>
        <span>Coding solved <strong>{d.codingSolved}</strong> (SQL {d.sqlSolved})</span><span>Aptitude correct <strong>{d.aptitudeCorrect}</strong> of {d.aptitudeAnswered}</span>
        <span>Mocks <strong>{d.mocks}</strong>{d.mockAverage != null ? `, average ${d.mockAverage}` : ''}</span><span>Essays checked <strong>{d.essaysChecked}</strong></span><span>Daily sets <strong>{d.dailySets}</strong></span>
      </div>
      {d.grid && <ActivityGrid grid={d.grid} label="Their practice activity in the last year" />}
      {row('Weakest topics', d.weakestTopics?.length ? d.weakestTopics.map((t) => `${t.topic} (${t.correct}% right)`).join(', ') : '—')}
    </div>
  );
}

export function JobsTab({ d }) {
  const a = d.autoApply || {};
  return (
    <div className="stack g12" data-testid="tab-jobs">
      {row('Auto Apply', a.on ? `On · up to ${a.dailyLimit ?? '—'} a day${a.minScore ? ` · match ${a.minScore}+` : ''}` : 'Off')}
      {row('Job alert', d.alert?.on ? `On · ${d.alert.frequency || 'daily'}` : 'Off')}
      <div className="as-block"><strong className="small">Applications</strong>
        {list(d.applications, (x, i) => <li key={x.id || i} className="small as-line">{x.company} · {x.role} · {x.how} · {x.status} · {day(x.at)}</li>, 'No applications.')}</div>
      <div className="as-block"><strong className="small">Saved searches</strong>
        {list(d.savedSearches, (x, i) => <li key={i} className="small as-line">{x.name}{x.alert ? ' · alert on' : ''}</li>, 'No saved searches.')}</div>
    </div>
  );
}

export function MoneyTab({ d, id, onChanged }) {
  return (
    <div className="stack g12" data-testid="tab-money">
      <div className="as-block"><strong className="small">Orders</strong>
        {list(d.orders, (o) => <li key={o.id} className="small as-line">{o.id} · {o.plan} · {rupees(o.amount)} · {o.status}{o.paid ? ` · paid ${day(o.paid)}` : ''}{o.invoice ? ` · ${o.invoice}` : ''}</li>, 'No orders.')}</div>
      <div className="as-block"><strong className="small">Payments</strong>
        {list(d.payments, (p) => <li key={p.id} className="small as-line">{p.orderId} · {rupees(p.amount)} · {p.status}{p.method ? ` · ${p.method}` : ''} · {day(p.at)}</li>, 'No payments.')}
        <span className="xs faint">Card and bank details are never shown here.</span></div>
      <div className="as-block"><strong className="small">Refunds</strong>
        {list(d.refunds, (r) => <li key={r.id} className="small as-line">{r.orderId} · {rupees(r.amount)} · {r.status} · {day(r.at)}</li>, 'No refunds.')}</div>
      <div className="as-block"><strong className="small">Codes used</strong>
        {list(d.codes, (c, i) => <li key={i} className="small as-line">{c.code}{c.item ? ` · ${c.item}` : ''} · {day(c.at)}</li>, 'No codes.')}</div>
      <div className="as-block"><strong className="small">Referrals and Squad invites</strong>
        {list(d.referrals, (r, i) => <li key={i} className="small as-line">{r.name} · joined {day(r.at)} · {r.counts ? 'counts' : 'doesn’t count yet'}</li>, 'Nobody joined with their invite.')}
        <span className="xs muted">{d.referredBy ? 'Joined with a friend’s invite' : 'Joined without an invite'}{d.squad?.status ? ` · Squad reward: ${d.squad.status}` : ''}</span></div>
      {id && <PacksBlock id={id} d={d} onChanged={onChanged} />}
    </div>
  );
}

/** The LinkedIn pack, job search packs and annual pass grants (moved here from the old Customers panel). */
function PacksBlock({ id, d, onChanged }) {
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const post = (path, body, ok) => run(async () => { await http(`/api/admin/customers/${id}/${path}`, { method: 'POST', body }); onChanged(); }, ok);
  // [path, label, grant, body, test id (the old Customers panel's)]
  const packs = [['linkedin-pack', 'LinkedIn pack', d.linkedinPack, {}, 'admin-li-pack'], ['job-pack', 'Tailor pack', d.jobPacks?.tailor, { feature: 'tailor' }, 'admin-job-tailor'], ['job-pack', 'Interview pack', d.jobPacks?.interview, { feature: 'interview' }, 'admin-job-interview'], ['annual-pass', 'Annual pass', d.annualPass, {}, 'admin-pass']];
  return (
    <div className="as-block"><strong className="small">Packs and passes</strong>
      {packs.map(([path, label, g, extra, testid]) => (
        <div key={label} className="row between g8 small as-line" style={{ alignItems: 'center', flexWrap: 'wrap' }} data-testid={testid}>
          <span>{label}: {!g ? 'not unlocked' : g.source === 'grant' ? 'granted by the team' : g.source === 'pass' ? 'in the annual pass' : `paid${g.orderId ? ` · ${g.orderId}` : ''}`}{g?.until ? ` · until ${day(g.until)}` : ''}</span>
          {!g ? <button type="button" className="btn btn-outline" disabled={busy} aria-label={`Grant ${label}`} onClick={() => post(path, { ...extra, granted: true }, `${label} granted`)}>Grant</button>
            : g.source === 'grant' ? <button type="button" className="btn btn-ghost" disabled={busy} aria-label={`Take back ${label}`} onClick={() => post(path, { ...extra, granted: false }, `${label} taken back`)}>Take back</button>
              : <span className="xs muted">Refund the order to take it back</span>}
        </div>
      ))}
    </div>
  );
}

export function LearningTab({ d }) {
  return (
    <div className="stack g12" data-testid="tab-learning">
      <div className="as-block"><strong className="small">Learning paths</strong>{list(d.paths, (p) => <li key={p.slug} className="small as-line">{p.slug} · {p.level || 'level not set'} · {p.done} topics done · {day(p.updated)}</li>, 'No learning paths.')}</div>
      <div className="as-block"><strong className="small">Tasks with proof</strong>{list(d.tasks, (t, i) => <li key={i} className="small as-line">{t.path} · {t.task} · {t.proof}{t.done ? ' · done' : ''}</li>, 'No tasks with proof.')}</div>
      <div className="as-block"><strong className="small">Certificates</strong>{list(d.certificates, (c, i) => <li key={i} className="small as-line">{c.title}{c.issuer ? ` · ${c.issuer}` : ''} · {day(c.at)}</li>, 'No certificates.')}</div>
      <div className="as-block"><strong className="small">Courses</strong>{list(d.courses, (c, i) => <li key={i} className="small as-line">{c.role} · {c.courses} courses{c.verified ? ' · verified' : ''}</li>, 'No courses.')}</div>
    </div>
  );
}

export function SupportTab({ d, onOpenMessages }) {
  const [open, setOpen] = useState(false);
  const [msgs, setMsgs] = useState(null);
  const gate = d.expertMessages || {};
  return (
    <div className="stack g12" data-testid="tab-support">
      <div className="as-block"><strong className="small">Tickets</strong>
        {list(d.tickets, (t) => <li key={t.id} className="small as-line">{t.id} · {t.topic} · {t.status}{t.openedByTeam ? ' · opened by the team' : ''} · {day(t.at)}: {t.text.slice(0, 120)}</li>, 'No tickets.')}</div>
      <div className="as-block" data-testid="expert-messages"><strong className="small">Messages with experts</strong>
        {!gate.open ? <span className="xs muted"><IcLock size={12} /> Open only while they have an open ticket or order issue.</span>
          : !msgs ? <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} onClick={() => setOpen(true)}>Open messages with experts</button>
            : list(msgs, (o) => <li key={o.orderId} className="small as-line"><strong>{o.orderId}</strong>{o.messages.map((m, i) => <div key={i} className="xs">{m.from}: {m.text}</div>)}</li>, 'No messages.')}
        {open && <ReasonDialog title="Open messages with experts" sub="Only for the open ticket or order issue. Opening them is written to the audit log." cta="Open messages" onClose={() => setOpen(false)}
          onSubmit={async (reason) => { setMsgs(await onOpenMessages(reason)); setOpen(false); }} />}
      </div>
    </div>
  );
}

export function ActivityTab({ d }) {
  return list(d.items, (x, i) => (
    <li key={i} className={`small as-line${x.byTeam ? ' ua-team' : ''}`} data-testid={x.byTeam ? 'activity-team' : 'activity'} style={x.byTeam ? { borderLeft: '3px solid var(--warning)', paddingLeft: 8, color: 'var(--warning-ink, inherit)' } : undefined}>
      {when(x.at)} · {x.what}{x.device ? ` · ${x.device}` : ''}{x.byTeam ? <> · <Chip tone="warn">Team</Chip> {x.by}{x.reason ? `: ${x.reason}` : ''}</> : null}
    </li>
  ), 'No activity yet.');
}

export function ActionsPanel({ actions, status, onRun }) {
  const [open, setOpen] = useState(null);
  const [ticket, setTicket] = useState({ topic: 'Account', text: '' });
  const shown = actions.filter((a) => (a === 'pause' ? status !== 'paused' : a === 'unpause' ? status === 'paused' : a === 'resend_verification' ? status === 'unverified' : a === 'delete' ? status !== 'deleting' : true));
  if (!shown.length) return null;
  return (
    <div className="as-block" data-testid="user-actions"><strong className="small">Actions</strong>
      {shown.map((a) => <button key={a} type="button" className={`btn ${a === 'delete' || a === 'pause' ? 'btn-ghost' : 'btn-outline'}`} style={{ justifyContent: 'flex-start', minHeight: 40, ...(a === 'delete' ? { color: 'var(--danger)' } : {}) }} onClick={() => setOpen(a)}>{ACTIONS[a][0]}</button>)}
      {open && (
        <ReasonDialog title={ACTIONS[open][0]} sub={ACTIONS[open][1]} cta={ACTIONS[open][0]} onClose={() => setOpen(null)} ready={open !== 'open_ticket' || ticket.text.trim().length >= 5}
          onSubmit={async (reason) => { await onRun(open, { reason, ...(open === 'open_ticket' ? ticket : {}) }); setOpen(null); }}>
          {open === 'open_ticket' && (
            <>
              <div className="field"><label className="label" htmlFor="ot-topic">Topic</label><select id="ot-topic" className="input" value={ticket.topic} onChange={(e) => setTicket({ ...ticket, topic: e.target.value })}>{['Account', 'Order', 'Payment', 'Refund', 'Expert', 'Other'].map((x) => <option key={x}>{x}</option>)}</select></div>
              <div className="field"><label className="label" htmlFor="ot-text">What is it about?</label><textarea id="ot-text" className="input" rows={3} value={ticket.text} onChange={(e) => setTicket({ ...ticket, text: e.target.value })} /></div>
            </>
          )}
        </ReasonDialog>
      )}
    </div>
  );
}

function NotesPanel({ id }) {
  const toast = useToast();
  const st = useApi(`/api/admin/users/${id}/notes`);
  const [text, setText] = useState('');
  const [busy, run] = useAction(toast);
  return (
    <div className="as-block" data-testid="user-notes"><strong className="small">Internal notes (team only)</strong>
      <span className="xs faint">Never shown to them on screen. As personal data about them, notes are in their Download my data, so keep them factual.</span>
      <form className="stack g8" onSubmit={(e) => { e.preventDefault(); if (text.trim()) run(async () => { await http(`/api/admin/users/${id}/notes`, { method: 'POST', body: { text: text.trim() } }); setText(''); st.reload(); }, 'Note saved'); }}>
        <label className="sr-only" htmlFor="un-text">New note</label>
        <textarea id="un-text" className="input" rows={2} maxLength={2000} value={text} onChange={(e) => setText(e.target.value)} placeholder="Add a note" />
        <button type="submit" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} disabled={busy || !text.trim()}>Save note</button>
      </form>
      <Loading st={st} empty={emptyIf((d) => !d.length, 'No notes yet.')}>{(notes) => list(notes, (n) => <li key={n.id} className="small as-line">{n.text}<div className="xs faint">{n.by || 'Earlier note'}{n.at ? ` · ${when(n.at)}` : ''}</div></li>, '')}</Loading>
    </div>
  );
}

export function UserHeader({ h }) {
  const [label, tone] = STATUS[h.status] || [h.status, 'neutral'];
  return (
    <div className="mcard stack g8" data-testid="user-header">
      <div className="as-who"><Initial name={h.name} /><span className="as-who-t">
        <span className="small"><strong>{h.name || '(no name)'}</strong> · {h.email}</span>
        <span className="row g8" style={{ flexWrap: 'wrap' }}><Chip tone={tone}>{label}</Chip>{(h.roles || []).map((r) => <Chip key={r}>{r}</Chip>)}</span>
      </span></div>
      {h.nm7Id ? <Nm7Id id={h.nm7Id} label="nm7 ID" /> : <span className="xs muted">No nm7 ID yet (given at the next sign-in or by the backfill)</span>}
      <TeamBadge m={h.teamMember} />
    </div>
  );
}

/** PR U2: "Make team member", for Owners only (the server checks again). Someone already on the team is changed on
 * Team and access; an invite not used yet can be sent again. */
export function TeamPanel({ p, onDone }) {
  const [open, setOpen] = useState(false);
  const [sent, setSent] = useState(false); // reload the page after the dialog closes (not while it shows step 3)
  const m = p.teamMember;
  if (!p.canMakeTeamMember || (m && m.status !== 'invited')) return null;
  return (
    <div className="as-block" data-testid="team-panel"><strong className="small">Team</strong>
      <span className="xs faint">{m ? 'The invite hasn’t been used yet.' : 'Give them admin access. They set their own admin password and authenticator from an emailed invite.'}</span>
      <button type="button" className="btn btn-outline" style={{ justifyContent: 'flex-start', minHeight: 40 }} onClick={() => setOpen(true)}><IcUsers /> {m ? 'Send a new invite' : 'Make team member'}</button>
      {open && <MakeTeamMember person={{ id: p.id, name: p.name, email: p.email }} onClose={() => { setOpen(false); if (sent) onDone(); }} onDone={() => setSent(true)} />}
    </div>
  );
}

/** The tab buttons for the tabs the server allowed (in the page's order). */
export const tabsFor = (allowed = []) => USER_TAB_LABELS.filter(([k]) => allowed.includes(k));

const TAB_VIEWS = { overview: OverviewTab, profile: ProfileTab, resumes: ResumesTab, practice: PracticeTab, jobs: JobsTab, money: MoneyTab, learning: LearningTab, support: SupportTab, activity: ActivityTab };

export function LiveUserPage() {
  const { id } = useParams();
  const [params, setParams] = useSearchParams();
  const tab = params.get('tab') || 'overview';
  const toast = useToast();
  const st = useApi(`/api/admin/users/${encodeURIComponent(id)}?tab=${tab}`);
  const base = `/api/admin/users/${encodeURIComponent(id)}`;
  const onShowPhone = async (reason) => (await http(`${base}/phone`, { method: 'POST', body: { reason } })).phone;
  const onOpenMessages = async (reason) => (await http(`${base}/expert-messages`, { method: 'POST', body: { reason } })).orders;
  const onRun = async (action, body) => {
    const r = await http(`${base}/actions/${action}`, { method: 'POST', body });
    toast(action === 'open_ticket' ? `Ticket ${r.ticket} opened` : `${ACTIONS[action][0]}: done`);
    st.reload();
  };
  return (
    <>
      <Link to="/admin/users" className="xs link-btn">All users</Link>
      <Loading st={st}>{(p) => {
        const View = TAB_VIEWS[p.tab] || OverviewTab;
        const tabs = tabsFor(p.tabs);
        return (
          <div className="as-split">
            <div className="stack g12" style={{ minWidth: 0, flex: '3 1 480px' }}>
              <UserHeader h={p} />
              <Tabs label="User page" tabs={tabs} value={p.tab} onChange={(v) => setParams({ tab: v })} />
              <section className="mcard" aria-label={tabs.find(([k]) => k === p.tab)?.[1]}>
                <View d={p.data} id={p.id} onChanged={st.reload} onShowPhone={onShowPhone} onOpenMessages={onOpenMessages} />
              </section>
            </div>
            <aside className="stack g12" style={{ flex: '1 1 280px' }} aria-label="Actions and notes">
              <ActionsPanel actions={p.actions} status={p.status} onRun={onRun} />
              <TeamPanel p={p} onDone={st.reload} />
              <ViewAsUser id={p.id} name={p.name} />
              <NotesPanel id={p.id} />
            </aside>
          </div>
        );
      }}</Loading>
    </>
  );
}
