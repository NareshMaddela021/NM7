// Admin -> Companies: the trust queue (Phase 2, C1). Tabs by review state with counts; each company shows its automatic
// flags first (duplicate registration or phone, many sign-ups from one address, new domain, no mail server, unusual
// sign-in, individual recruiter), then the details, the registration number with a link to check it on the government
// site (no paid registry), the team and the activity log. Approve, reject / re-verify / block with a reason (each is
// emailed to the main admin), unblock — all on the page, no pop-up dialogs.
import { useState } from 'react';
import { useToast } from '../../../components/ui';
import { PageHead, Panel, Tabs } from '../AdminUI';
import { Loading, day, emptyIf, http, useAction, useApi } from './common';
import { SortTh, useSort } from './sort';
import { keepAccount } from '../../../lib/recruiterPortal';
import { plainWords } from '../../../lib/company';
import '../../../styles/me-kit.css';
import '../../../styles/admin-jobs.css';
import { IcAlert, IcExternal } from '../../../components/icons';
import { actionWords } from '../../../lib/activityWords';
import { showPhone } from '../../../lib/phone';

const STATES = [['pending', 'Waiting for review'], ['approved', 'Verified'], ['rejected', 'Rejected'], ['blocked', 'Blocked'], ['draft', 'Not finished'], ['all', 'All']];
const TRUST = { verified: ['Verified', 'b-success'], basic: ['Basic', 'b-signal'], unverified: ['Unverified', 'b-warning'], blocked: ['Blocked', 'b-danger'] };

/** "Verified", or "Basic · Waiting for review": the trust level and the review state, said once when they're the
 * same word (re-test N5: no "Verified · Verified"). */
export function statusText(c, state) {
  const trust = TRUST[c.trust]?.[0];
  const review = STATES.find(([k]) => k === state)?.[1] || state;
  const parts = [trust, review].filter(Boolean).filter((x, i, all) => all.indexOf(x) === i);
  return parts.join(' · ') + (c.review?.reason ? ` (${c.review.reason})` : '');
}

export function LiveCompanies() {
  const [state, setState] = useState('pending');
  const [q, setQ] = useState('');
  const [query, setQuery] = useState('');
  const [open, setOpen] = useState(null);
  const st = useApi(`/api/admin/companies?state=${state}&q=${encodeURIComponent(query)}`);
  const counts = st.data?.counts || {};
  return (
    <div className="adx adx-companies stack g16">
      <PageHead title="Companies" sub="Check each company before its jobs reach students. Flags come first; the registration number is checked by hand on the government site." />
      <Tabs value={state} onChange={setState} tabs={STATES.map(([k, l]) => [k, k === 'all' ? l : `${l} (${counts[k] ?? 0})`])} label="Companies by state" />
      <form className="row g8 ad-toolbar" role="search" aria-label="Find companies" onSubmit={(e) => { e.preventDefault(); setQuery(q.trim()); }}>
        <label className="sr-only" htmlFor="co-q">Search companies</label>
        <input id="co-q" className="input" style={{ flex: '1 1 220px', height: 40 }} placeholder="Name, email or registration number" value={q} onChange={(e) => setQ(e.target.value)} />
        <button type="submit" className="btn btn-outline">Search</button>
      </form>
      <DemoCompany onChanged={() => st.reload()} />
      <SupplyMap />
      <Loading st={st} empty={emptyIf((d) => !d.items.length, 'No companies here.')}>{(d) => (
        <CompanyTable items={d.items} onOpen={setOpen} />
      )}</Loading>
      {open && <CompanyReview id={open} onClose={() => setOpen(null)} onChanged={() => st.reload()} />}
    </div>
  );
}

const CO_SORT = { name: (c) => c.details.legalName, joined: (c) => c.createdAt, flags: (c) => c.flags.length, trust: (c) => TRUST[c.trust]?.[0] };

/** Round W: companies as a sortable table on a wide screen, cards on a phone. */
function CompanyTable({ items, onOpen }) {
  const { rows, sort, onSort } = useSort(items, CO_SORT);
  return (
    <div className="table-wrap mtable-wrap adx-table" tabIndex={0} role="region" aria-label="Companies — scroll sideways to see all columns">
      <table className="table mtable" aria-label="Companies">
        <thead><tr>
          <SortTh k="name" sort={sort} onSort={onSort}>Company</SortTh>
          <SortTh k="flags" sort={sort} onSort={onSort}>Warnings</SortTh>
          <SortTh k="joined" sort={sort} onSort={onSort}>Signed up</SortTh>
          <SortTh k="trust" sort={sort} onSort={onSort}>Trust</SortTh>
          <th scope="col"><span className="sr-only">Actions</span></th>
        </tr></thead>
        <tbody>{rows.map((c) => (
          <tr key={c.id} className="adx-row" data-status={c.trust} data-testid="admin-company">
            <td className="adx-cell-job">
              <span className="row g8" style={{ minWidth: 0, flexWrap: 'nowrap' }}><span className="mavatar adx-av" aria-hidden="true">{(c.details.legalName || '?').trim().charAt(0).toUpperCase()}</span><strong className="adx-title" style={{ overflowWrap: 'anywhere' }}>{c.details.legalName}</strong></span>
              <span className="xs muted" style={{ display: 'block', overflowWrap: 'anywhere', marginTop: 4 }}>{c.kind === 'individual' ? 'Individual recruiter' : c.details.website} · {c.adminEmail}</span>
            </td>
            <td data-label="Warnings">{c.flags.length > 0 ? (
              <ul className="stack g4" style={{ margin: 0, paddingLeft: 18 }} data-testid="company-flags">
                {c.flags.map((f, i) => <li key={i} className="small" style={{ color: 'var(--warning)' }}><IcAlert size={14} /> {f.text}</li>)}
              </ul>
            ) : <span className="small" style={{ color: 'var(--success)' }}>No warnings</span>}</td>
            <td className="xs muted" data-label="Signed up">{day(c.createdAt)}</td>
            <td data-label="Trust"><span className={`badge ${TRUST[c.trust]?.[1]}`}>{TRUST[c.trust]?.[0]}</span></td>
            <td><button type="button" className="btn btn-outline btn-sm" onClick={() => onOpen(c.id)}>Review</button></td>
          </tr>
        ))}</tbody>
      </table>
    </div>
  );
}

function Reason({ label, cta, onSubmit, busy, onCancel }) {
  const [text, setText] = useState('');
  return (
    <form className="stack g8 card-sm" role="alert" onSubmit={(e) => { e.preventDefault(); onSubmit(text.trim()); }}>
      <label className="label" htmlFor="co-reason">{label}</label>
      <textarea id="co-reason" className="input" rows={3} minLength={5} maxLength={500} required value={text} onChange={(e) => setText(e.target.value)} />
      <span className="xs muted">The main admin gets this reason by email.</span>
      <div className="row g8">
        <button type="submit" className="btn btn-signal" disabled={busy || text.trim().length < 5}>{cta}</button>
        <button type="button" className="link-btn small" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}

function CompanyReview({ id, onClose, onChanged }) {
  const toast = useToast();
  const st = useApi(`/api/admin/companies/${id}`);
  const [ask, setAsk] = useState(''); // reject | reverify | block
  const [busy, setBusy] = useState(false);
  const act = async (path, body, msg) => {
    setBusy(true);
    try { await http(`/api/admin/companies/${id}/${path}`, { method: 'POST', body: body || {} }); toast(msg); setAsk(''); st.reload(); onChanged(); } catch (e) { toast(e.message); } finally { setBusy(false); }
  };
  return (
    <Panel title="Review company" onClose={onClose}>
      <Loading st={st}>{(c) => {
        const state = c.review.state;
        return (
          <div className="stack g12" data-testid="company-review">
            <h3 style={{ margin: 0, overflowWrap: 'anywhere' }}>{c.details.legalName}</h3>
            {c.flags.length > 0 && (
              <section className="card-sm stack g4" aria-label="Warnings">
                <strong className="small">Warnings</strong>
                {c.flags.map((f, i) => <span key={i} className="small" style={{ color: 'var(--warning)' }}><IcAlert size={14} /> {f.text}</span>)}
              </section>
            )}
            <dl className="co-review">
              <div><dt>Status</dt><dd data-testid="co-status">{statusText(c, state)}</dd></div>
              {c.kind === 'company' && <div><dt>Website</dt><dd>{c.details.website}{c.domain.ageDays != null ? ` · domain ${c.domain.ageDays} days old` : ''}{c.domain.mail === false ? ' · no mail server' : ''}</dd></div>}
              {c.registration && (
                <div><dt>{c.registration.kind.toUpperCase()}</dt><dd><span className="mono">{c.registration.number}</span>{' '}
                  <a href={c.checkAt} target="_blank" rel="noopener noreferrer" data-testid="check-reg">Check on {c.registration.kind === 'gstin' ? 'GST portal' : 'MCA site'} <IcExternal size={14} /></a></dd></div>
              )}
              {c.individual && <div><dt>LinkedIn</dt><dd><a href={c.individual.linkedin} target="_blank" rel="noopener noreferrer nofollow">{c.individual.linkedin}</a> · {c.individual.declared ? 'declaration ticked' : 'no declaration'}</dd></div>}
              <div><dt>Category</dt><dd>{plainWords(c.details.category, c.details.structure, c.details.size)}</dd></div>
              <div><dt>Emails</dt><dd data-testid="co-emails">{c.adminEmail} ({c.emailsConfirmed?.admin ? 'confirmed' : 'not confirmed'}){c.kind !== 'individual' && ` · ${c.companyEmail || 'company email not added'}${c.companyEmail ? ` (${c.emailsConfirmed?.company ? 'confirmed' : 'not confirmed'})` : ''}`}</dd></div>
              {c.phone && <div><dt>Phone</dt><dd>{showPhone(c.phone)}</dd></div>}
              <div><dt>Team</dt><dd>{c.members.map((m) => `${m.email} (${m.role}${m.status === 'invited' ? ', invited' : ''})`).join(', ')}</dd></div>
              {c.verifiedUntil && <div><dt>Verified until</dt><dd>{day(c.verifiedUntil)}</dd></div>}
            </dl>
            {c.details.about && <p className="small" style={{ margin: 0, whiteSpace: 'pre-line' }}>{c.details.about}</p>}
            <Policies c={c} onSaved={st.reload} />
            <HireFeatures c={c} onSaved={st.reload} />
            <CompanyType c={c} onSaved={st.reload} />
            {ask ? (
              <Reason busy={busy} onCancel={() => setAsk('')}
                label={{ reject: 'Why can’t we verify it?', reverify: 'Why does it need a new check?', block: 'Why is it blocked?' }[ask]}
                cta={{ reject: 'Reject', reverify: 'Send back for a check', block: 'Block company' }[ask]}
                onSubmit={(reason) => act(ask, { reason }, { reject: 'Rejected: the main admin was emailed', reverify: 'Back in the queue', block: 'Blocked: its jobs are paused' }[ask])} />
            ) : (
              <div className="row g8">
                {state !== 'approved' && state !== 'blocked' && <button type="button" className="btn btn-signal" disabled={busy || c.trust === 'unverified'} onClick={() => act('approve', null, 'Verified: the main admin was emailed')}>Approve</button>}
                {state !== 'blocked' && state !== 'rejected' && <button type="button" className="btn btn-outline" disabled={busy} onClick={() => setAsk('reject')}>Reject</button>}
                {state === 'approved' && <button type="button" className="btn btn-outline" disabled={busy} onClick={() => setAsk('reverify')}>Re-verify</button>}
                {state !== 'blocked' ? <button type="button" className="btn btn-outline" style={{ color: 'var(--danger)' }} disabled={busy} onClick={() => setAsk('block')}>Block</button>
                  : <button type="button" className="btn btn-outline" disabled={busy} onClick={() => act('unblock', { to: 'pending' }, 'Unblocked: back in the queue')}>Unblock</button>}
              </div>
            )}
            {c.trust === 'unverified' && <span className="xs muted" data-testid="co-approve-why">{c.kind !== 'individual' && !c.emailsConfirmed?.company ? 'Approve needs the company email confirmed first.' : 'Approve needs the main admin’s email confirmed first.'}</span>}
            <details>
              <summary className="small">Activity ({c.log.length})</summary>
              <ul className="stack g4" style={{ margin: '8px 0 0', paddingLeft: 18 }}>
                {c.log.map((a, i) => <li key={i} className="xs">{day(a.at)} · {actionWords(a.action)}{a.data?.reason ? `: ${a.data.reason}` : ''}</li>)}
              </ul>
            </details>
          </div>
        );
      }}</Loading>
    </Panel>
  );
}

const HIRE_FEATURES = [['instant', 'Instant shortlists beyond the free roles a month'], ['tests', 'Skill checks'], ['bulk', 'Bulk hiring mode']];

/** Hire in 60 minutes: paid hiring features turned on for this one company (used when Admin -> Plans -> Company hiring
 * doesn't open a feature to every Verified company). */
function HireFeatures({ c, onSaved }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const on = c.hireFeatures || [];
  const flip = async (k, yes) => {
    setBusy(true);
    try { await http(`/api/admin/companies/${c.id}/hire-features`, { method: 'PUT', body: { features: yes ? [...on, k] : on.filter((x) => x !== k) } }); toast('Saved'); onSaved(); } catch (e) { toast(e.message); } finally { setBusy(false); }
  };
  return (
    <fieldset className="card-sm stack g4" style={{ margin: 0 }} data-testid="co-hire-features">
      <legend className="small"><strong>Hiring features for this company</strong></legend>
      <span className="xs muted">Needed only for features Admin &gt; Plans &gt; Company hiring doesn’t open to every Verified company.</span>
      {HIRE_FEATURES.map(([k, l]) => <label key={k} className="row g8 small"><input type="checkbox" disabled={busy} checked={on.includes(k)} onChange={(e) => flip(k, e.target.checked)} data-testid={`co-hf-${k}`} />{l}</label>)}
    </fieldset>
  );
}

const COMPANY_TYPES = [['mnc', 'MNC'], ['startup', 'Startup'], ['staffing', 'Staffing agency'], ['listed', 'Listed company']];

/** p2d: the company's type as tags on its job cards (signed-in job seekers), and for "Exclude staffing agencies".
 * Tick only what you know; none ticked = not known, so no tag is shown. */
function CompanyType({ c, onSaved }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const on = c.companyType || [];
  const flip = async (k, yes) => {
    setBusy(true);
    try { await http(`/api/admin/companies/${c.id}/company-type`, { method: 'PUT', body: { types: yes ? [...on, k] : on.filter((x) => x !== k) } }); toast('Saved'); onSaved(); } catch (e) { toast(e.message); } finally { setBusy(false); }
  };
  return (
    <fieldset className="card-sm stack g4" style={{ margin: 0 }} data-testid="co-company-type">
      <legend className="small"><strong>Company type on job cards</strong></legend>
      <span className="xs muted">Tick only what you know for sure (for example from its stock exchange listing or its own site). None ticked: no tag.</span>
      {COMPANY_TYPES.map(([k, l]) => <label key={k} className="row g8 small"><input type="checkbox" disabled={busy} checked={on.includes(k)} onChange={(e) => flip(k, e.target.checked)} data-testid={`co-ct-${k}`} />{l}</label>)}
    </fieldset>
  );
}

/** Hire in 60 minutes (Phase 5, H9): who is ready to join now, by city (next to live jobs) and by domain. Real people
 * only (demo accounts are never counted). */
function SupplyMap() {
  const [open, setOpen] = useState(false);
  const st = useApi(open ? '/api/admin/hire/supply' : null);
  return (
    <details className="card-sm adx-fold" onToggle={(e) => setOpen(e.currentTarget.open)} data-testid="supply-map">
      <summary className="small"><strong>Ready to join: supply map</strong></summary>
      {open && <Loading st={st}>{(d) => (
        <div className="stack g8" style={{ marginTop: 8 }}>
          <span className="small" data-testid="supply-total">{d.available} people ready to join now · {d.remote} open to remote work</span>
          <div className="row g16" style={{ flexWrap: 'wrap', alignItems: 'flex-start' }}>
            <table className="small" style={{ borderCollapse: 'collapse', minWidth: 0 }}>
              <caption className="xs muted" style={{ textAlign: 'left' }}>By city</caption>
              <thead><tr><th scope="col" style={{ textAlign: 'left', paddingRight: 12 }}>City</th><th scope="col" style={{ paddingRight: 12 }}>Ready</th><th scope="col">Live jobs</th></tr></thead>
              <tbody>{d.byCity.map((r) => <tr key={r.city}><td style={{ paddingRight: 12 }}>{r.city}</td><td style={{ textAlign: 'center' }}>{r.available}</td><td style={{ textAlign: 'center' }}>{r.liveJobs}</td></tr>)}</tbody>
            </table>
            <table className="small" style={{ borderCollapse: 'collapse', minWidth: 0 }}>
              <caption className="xs muted" style={{ textAlign: 'left' }}>By domain</caption>
              <thead><tr><th scope="col" style={{ textAlign: 'left', paddingRight: 12 }}>Domain</th><th scope="col">Ready</th></tr></thead>
              <tbody>{d.byDomain.map((r) => <tr key={r.domain}><td style={{ paddingRight: 12 }}>{r.domain}</td><td style={{ textAlign: 'center' }}>{r.available}</td></tr>)}</tbody>
            </table>
          </div>
        </div>
      )}</Loading>}
    </details>
  );
}

/** The demo company: reset it (2 admins, 5 jobs, demo-college applicants, 3 sample sign-ups) and open it as its
 * main admin in this browser (a company sign-in; the admin console stays signed in), or remove it. Never public. */
function DemoCompany({ onChanged }) {
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const open = () => run(async () => { const r = await http('/api/admin/demo-company/open', { method: 'POST' }); keepAccount(r.session); window.location.assign('/company'); });
  const openHire = () => run(async () => { const r = await http('/api/admin/demo-company/hire/open', { method: 'POST' }); keepAccount(r.session); window.location.assign('/company#hire'); });
  const remove = () => run(async () => { await http('/api/admin/demo-company', { method: 'DELETE' }); onChanged(); }, 'Demo company removed');
  return (
    <section className="card-sm stack g8 adx-demo" aria-label="Demo company" data-testid="demo-company">
      <strong className="small">Demo company</strong>
      <span className="xs muted">“Demo Tech Solutions (demo)”: 2 admins, 5 jobs, applicants from the demo college, and 3 sample sign-ups here (clean, duplicate GSTIN, same-address burst). Never on the job board. Opening it starts a fresh copy and signs this browser in as its main admin. The Hire in 60 minutes version adds 30 made-up candidates who are ready to join (IT and non-IT, with skill check results and reliability histories), a bulk post with 50 openings, three interview times tomorrow and one offer waiting; demo people are never shown to real companies.</span>
      <div className="row g8" style={{ flexWrap: 'wrap' }}>
        <button type="button" className="btn btn-outline" disabled={busy} onClick={open} data-testid="demo-as-company">Reset and open as company</button>
        <button type="button" className="btn btn-outline" style={{ maxWidth: '100%', whiteSpace: 'normal', height: 'auto', minHeight: 40, textAlign: 'left' }} disabled={busy} onClick={openHire} data-testid="demo-hire">Reset and open as company (Hire in 60 minutes)</button>
        <button type="button" className="link-btn small" disabled={busy} onClick={remove}>Remove demo company</button>
      </div>
    </section>
  );
}

/** Phase 6 S9: what the company declares (inclusive, accessible, returners), in its own words; Admin can remove one. */
function Policies({ c, onSaved }) {
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const rows = Object.entries(c.policies || {}).filter(([, v]) => v.text);
  if (!rows.length) return null;
  const NAMES = { inclusive: 'Women-friendly / inclusive', accessible: 'Accessible workplace', returners: 'Returning after a break' };
  return (
    <div className="stack g4" data-testid="ad-co-policies">
      <strong className="small">Declared policies</strong>
      {rows.map(([k, v]) => (
        <div key={k} className="row between g8" style={{ flexWrap: 'wrap' }}>
          <span className="small" style={{ minWidth: 0 }}><strong>{NAMES[k] || k}:</strong> {v.text}{v.removed ? ' · removed' : ''}</span>
          {!v.removed && <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={() => run(async () => { await http(`/api/admin/companies/${c.id}/policies/${k}/remove`, { method: 'POST' }); onSaved(); }, 'Removed')} data-testid={`ad-pol-remove-${k}`}>Remove</button>}
        </div>
      ))}
    </div>
  );
}
