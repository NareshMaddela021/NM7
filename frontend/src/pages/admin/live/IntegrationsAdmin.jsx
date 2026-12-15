// Admin -> Integrations (step D): one page for everything on /me/integrations. The numbers (addresses turned on, mails
// received and labelled, mails refused, own emails that bounced, Chrome helper use), new jobs per source per day, and
// the company career sites (PR CJ): the verified list of companies (each board checked, robots.txt read, approved by the
// owner at once), each Approved, Off or Blocked (the site said no: robots.txt, 403 / 429, a sign-in or a CAPTCHA page),
// with its live jobs, last read and last error; Turn off, Approve and Verify. Only approved companies are read, and
// only while Admin -> Settings -> Integrations has "public company job boards" on. Every change is audited on the server.
import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useToast } from '../../../components/ui';
import { Kpi, PageHead } from '../AdminUI';
import { Loading, http, useAction, useApi, when } from './common';

const BASE = '/api/admin/integrations';
const NUM = { textAlign: 'right', fontVariantNumeric: 'tabular-nums' };
const STATUS = { approved: ['Approved', 'b-success'], off: ['Off', 'b-warning'], blocked: ['Blocked', 'b-danger'] };
const SECTORS = { it: 'IT', finance: 'Banking and finance', consulting: 'Consulting', product: 'Product', manufacturing: 'Manufacturing', retail: 'Retail', healthcare: 'Healthcare', logistics: 'Logistics' };
const SOURCE = { collector: 'Job collector', admin: 'Added in Admin', bulk: 'Bulk import', company: 'Company accounts' };
export const sourceLabel = (k, systems = {}) => (k.startsWith('board_') ? `${systems[k.slice(6)] || k.slice(6)} (company boards)` : SOURCE[k] || k);
const n = (v) => Number(v || 0).toLocaleString('en-IN');

export function IntegrationsNumbers({ d }) {
  const m = d.mail;
  return (
    <div className="stack g8" data-testid="int-admin-numbers">
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: 10 }}>
        <Kpi label="Addresses turned on" value={n(m.addressesOn)} sub={d.switches.addressOn ? 'Open to everyone' : 'Testers only (switch off)'} />
        <Kpi label="Mails received (7 days)" value={n(m.received7d)} sub={`${n(m.labelled7d)} labelled`} />
        <Kpi label="Mails refused (7 days)" value={n(m.refused7d)} sub={`${n(m.spam7d)} as spam`} />
        <Kpi label="Own email bounced" value={n(m.bounced)} sub="Forwarding stops for these" />
        <Kpi label="Chrome helper fills (7 days)" value={n(d.helper.fills7d)} sub={d.helper.v12Events7d == null ? 'Helper 1.2 events: not yet' : `Helper 1.2 events: ${n(d.helper.v12Events7d)}`} />
        <Kpi label="Companies approved" value={n(d.boards.companies)} sub={d.switches.boardsOn ? 'Read once a day' : 'Not read: switch off'} />
        <Kpi label="Jobs live from company boards" value={n(d.boards.jobs)} />
      </div>
      {Object.keys(m.refusedBy || {}).length > 0 && (
        <span className="xs muted" data-testid="int-admin-refused">Refused by reason: {Object.entries(m.refusedBy).map(([k, v]) => `${k.replace(/_/g, ' ')} ${v}`).join(', ')}</span>
      )}
    </div>
  );
}

export function JobsPerDay({ rows, systems }) {
  const keys = [...new Set(rows.flatMap((r) => Object.keys(r.sources)))].sort();
  return (
    <div className="table-wrap" tabIndex={0} role="region" aria-label="New jobs per source per day" data-testid="int-admin-days">
      <table className="table">
        <thead><tr><th scope="col">Day</th>{keys.map((k) => <th key={k} scope="col" style={NUM}>{sourceLabel(k, systems)}</th>)}<th scope="col" style={NUM}>All</th></tr></thead>
        <tbody>{rows.length === 0 ? <tr><td colSpan={keys.length + 2} className="small muted">No new jobs in the last 14 days.</td></tr> : rows.map((r) => (
          <tr key={r.day}><th scope="row" className="small" style={{ fontWeight: 400 }}>{r.day}</th>{keys.map((k) => <td key={k} style={NUM}>{r.sources[k] || 0}</td>)}<td style={NUM}>{r.total}</td></tr>
        ))}</tbody>
      </table>
    </div>
  );
}

function VerifyText({ v }) {
  if (!v) return <span className="xs muted">Not checked</span>;
  if (v.ok) return <span className="xs" style={{ color: 'var(--success)' }}>Answers: {v.jobs} jobs, {v.india} in India ({when(v.at)})</span>;
  return <span className="xs" style={{ color: 'var(--danger)' }}>No answer: {v.error || `HTTP ${v.status}`} ({when(v.at)})</span>;
}

const PAGE = 50;

export function CompanyList({ rows, systems, busy, onAction, onVerify }) {
  const [q, setQ] = useState('');
  const [status, setStatus] = useState('');
  const [system, setSystem] = useState('');
  const [sector, setSector] = useState('');
  const [shown, setShown] = useState(PAGE);
  const list = useMemo(() => rows.filter((c) => (!status || c.status === status) && (!system || c.system === system) && (!sector || c.sector === sector)
    && (!q.trim() || `${c.name} ${c.token}`.toLowerCase().includes(q.trim().toLowerCase()))), [rows, q, status, system, sector]);
  return (
    <div className="stack g12" data-testid="int-admin-companies">
      <span className="xs muted">Every company here was checked: its public job list answered, robots.txt allowed it, and it had jobs in India. The owner approved the whole list. Only approved companies are read, once a day, India jobs only. Blocked means the site itself said no; it is tried again the next day and never worked around.</span>
      <div className="row g8" style={{ flexWrap: 'wrap' }}>
        <label className="sr-only" htmlFor="ia-q">Search companies</label>
        <input id="ia-q" className="input" style={{ flex: '1 1 200px' }} placeholder="Search companies" value={q} onChange={(e) => { setQ(e.target.value); setShown(PAGE); }} />
        <label className="sr-only" htmlFor="ia-status">Status</label>
        <select id="ia-status" className="input" style={{ flex: '0 1 160px' }} value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">Every status</option>{Object.entries(STATUS).map(([k, [l]]) => <option key={k} value={k}>{l}</option>)}
        </select>
        <label className="sr-only" htmlFor="ia-system">Hiring system</label>
        <select id="ia-system" className="input" style={{ flex: '0 1 180px' }} value={system} onChange={(e) => setSystem(e.target.value)}>
          <option value="">Every system</option>{Object.entries(systems).map(([k, l]) => <option key={k} value={k}>{l}</option>)}
        </select>
        <label className="sr-only" htmlFor="ia-sector">Sector</label>
        <select id="ia-sector" className="input" style={{ flex: '0 1 180px' }} value={sector} onChange={(e) => setSector(e.target.value)}>
          <option value="">Every sector</option>{Object.entries(SECTORS).map(([k, l]) => <option key={k} value={k}>{l}</option>)}
        </select>
      </div>
      <span className="xs muted" data-testid="int-admin-company-count">{list.length} of {rows.length} companies</span>
      <ul className="stack g8" style={{ listStyle: 'none', margin: 0, padding: 0 }}>
        {list.slice(0, shown).map((c) => {
          const [label, badge] = STATUS[c.status] || STATUS.approved;
          return (
            <li key={c.id} className="card stack g4" style={{ padding: 12 }} data-testid="int-admin-company">
              <div className="row between g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
                <span className="row g8" style={{ alignItems: 'center', flexWrap: 'wrap' }}>
                  <strong className="small">{c.name}</strong>
                  <span className={`badge ${badge}`}>{label}</span>
                  <span className="xs muted">{systems[c.system] || c.system} · {c.system === 'workday' ? `${c.host} / ${c.site}` : c.token}{c.sector ? ` · ${SECTORS[c.sector] || c.sector}` : ''}</span>
                  <span className="xs" data-testid="int-admin-jobs">{n(c.jobs)} live jobs</span>
                </span>
                <span className="row g8" style={{ flexWrap: 'wrap' }}>
                  {c.status === 'off' && <button type="button" className="btn btn-outline" disabled={busy} onClick={() => onAction(c, 'approve')} data-testid="int-admin-approve">Approve</button>}
                  {c.status !== 'off' && <button type="button" className="btn btn-outline" disabled={busy} onClick={() => onAction(c, 'off')} data-testid="int-admin-off">Turn off</button>}
                  <button type="button" className="btn btn-outline" disabled={busy} onClick={() => onVerify(c)} data-testid="int-admin-verify">Verify</button>
                </span>
              </div>
              {c.status === 'off' && c.offWhy && <span className="xs muted" data-testid="int-admin-offwhy">Off: {c.offWhy}</span>}
              {c.status === 'blocked' && c.blockedWhy && <span className="xs" style={{ color: 'var(--danger)' }} data-testid="int-admin-blocked">Blocked: {c.blockedWhy}</span>}
              <span className="row g12" style={{ flexWrap: 'wrap' }}>
                {c.verify ? <VerifyText v={c.verify} /> : c.verifiedAt && <span className="xs muted">Checked {c.verifiedAt}</span>}
                <span className="xs muted" data-testid="int-admin-lastread">{c.lastRead ? `Last read ${when(c.lastRead.at)}: ${c.lastRead.ok ? `${c.lastRead.found} jobs, ${c.lastRead.india} in India, ${c.lastRead.created} new, ${c.lastRead.duplicate || 0} already on nm7` : 'failed'}` : 'Not read yet'}</span>
                {c.lastError && <span className="xs" style={{ color: 'var(--danger)' }} data-testid="int-admin-error">Last error: {c.lastError}</span>}
                {c.careersUrl && <a className="xs" href={c.careersUrl} target="_blank" rel="noreferrer noopener">Careers page</a>}
              </span>
              {c.robots && <span className="xs muted">robots.txt: {c.robots}</span>}
            </li>
          );
        })}
      </ul>
      {shown < list.length && <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} onClick={() => setShown((s) => s + PAGE)}>Show more</button>}
    </div>
  );
}

export function LiveIntegrations() {
  const toast = useToast();
  const st = useApi(BASE);
  const [busy, run] = useAction(toast);
  const [rows, setRows] = useState(null);
  const data = st.data;
  const companies = rows || data?.companies || [];
  const swap = (c) => setRows(companies.map((x) => (x.id === c.id ? c : x)));
  const onAction = (c, action) => run(async () => swap((await http(`${BASE}/companies/${encodeURIComponent(c.id)}`, { method: 'POST', body: { action } })).company),
    action === 'approve' ? `${c.name} approved` : `${c.name} turned off`);
  const cs = data?.careerSites;
  const onVerify = (c) => run(async () => {
    const got = (await http(`${BASE}/companies/${encodeURIComponent(c.id)}/verify`, { method: 'POST' })).company;
    swap(got);
    toast(got.verify?.ok ? `${c.name}: the list answers` : `${c.name}: no answer`);
  });
  const readNow = () => run(async () => { await http(`${BASE}/boards/run`, { method: 'POST' }); setRows(null); st.reload(); }, 'Read the approved companies that were due');
  return (
    <div className="stack g24">
      <PageHead title="Integrations" sub="The application address, the Chrome helper and public company job boards." />
      <Loading st={st}>{(d) => (
        <div className="stack g24">
          <IntegrationsNumbers d={d} />
          <section className="card stack g12" style={{ padding: 16 }} aria-label="New jobs per source per day">
            <strong>New jobs per source per day</strong>
            <JobsPerDay rows={d.jobsPerDay} systems={d.boards.systems} />
          </section>
          <section className="card stack g12" style={{ padding: 16 }} aria-label="Company career sites">
            <div className="row between g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
              <strong>Company career sites</strong>
              <button type="button" className="btn btn-outline" disabled={busy || !d.switches.boardsOn} onClick={readNow} data-testid="int-admin-run">Read now</button>
            </div>
            {cs && <span className="small" data-testid="int-admin-today">Today: {n(cs.read)} companies read, {n(cs.newJobs)} new jobs, {n(cs.failed)} failed, {n(cs.blocked)} blocked.</span>}
            <span className="small" data-testid="int-admin-switch">
              {d.switches.boardsOn ? 'On: approved companies are read once a day.' : 'Off: nothing is read.'} Change it in <Link to="/admin/settings#set-integrations">Settings, Integrations</Link>.
            </span>
            <CompanyList rows={companies} systems={d.boards.systems} busy={busy} onAction={onAction} onVerify={onVerify} />
          </section>
        </div>
      )}</Loading>
    </div>
  );
}
