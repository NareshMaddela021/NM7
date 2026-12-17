// Org > Invite students (colleges): upload the student list (.xlsx or .csv, up to 5,000 rows), check it, invite by
// email, track who joined. Built in Nm7's own design (the mockup file wasn't available). The browser reads the file
// and guesses the columns (lib/bulkInvite); the server checks every row (app/college/bulk_invite.py) and sends the
// emails on the college's behalf. Email only. Its own chunk: App.jsx loads it lazily, and the .xlsx reader loads only
// when an .xlsx is picked.
import { useMemo, useRef, useState } from 'react';
import { Link, Navigate, useOutletContext } from 'react-router-dom';
import { useToast } from '../../components/ui';
import { API_BASE, http } from '../../services/http';
import { usePageMeta } from '../../lib/meta';
import { Loading, useAction, useApi } from '../admin/live/common';
import { MeCard, Stat } from '../me/kit';
import { FIELDS, FIELD_LABEL, REQUIRED, guessMapping, readFile, rowsFromTable, templateCsv } from '../../lib/bulkInvite/columns';
import '../../styles/me-kit.css';
import '../../styles/org-team.css';
import '../../styles/org-bulk-invite.css';
import { IcAlert, IcDownload, IcEdit, IcMail, IcRefresh, IcSearch, IcUpload, IcUsers } from '../../components/icons';

const PAGE = 100;
const STEPS = [['upload', '1. Upload'], ['check', '2. Check'], ['invite', '3. Invite'], ['track', '4. Track']];
const STATE = { joined: ['Joined', 'ok'], opened: ['Opened', 'neutral'], not_opened: ['Not opened', 'neutral'], bounced: ['Bounced', 'bad'], queued: ['Sending', 'neutral'], expired: ['Expired', 'warn'] };
const NOTICE = { already_invited: 'Already invited: use Resend in Track', already_joined: 'Already joined' };
const toApi = (r) => ({ rollNo: r.roll_no, name: r.name, email: r.email, department: r.department, batch: r.batch, phone: r.phone });

function save(blob, name) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** The status of one checked row: problems (red), automatic fixes (orange), skipped, or ready. */
export function rowTone(r) {
  if (r.problems?.length) return 'bad';
  if (r.notice) return 'skip';
  if (r.fixes?.length) return 'warn';
  return 'ok';
}

export function fixText(f) {
  if (f.field === 'phone') return `Phone “${f.from}” isn’t a 10-digit number, so it’s left out`;
  return `${f.field === 'batch' ? 'Batch' : 'Department'} “${f.from}” read as ${f.to}`;
}

export default function BulkInvitePage() {
  const { ctx, home } = useOutletContext();
  usePageMeta({ title: `Invite students · ${home.name}`, description: 'Invite your students to join on Nm7.', noindex: true });
  if (home.type !== 'college' || !home.canManage) return <Navigate to={`/org/${ctx.orgId}`} replace />;
  return <BulkInvite orgId={ctx.orgId} />;
}

export function BulkInvite({ orgId }) {
  const toast = useToast();
  const base = `/api/org/${encodeURIComponent(orgId)}/bulk-invite`;
  const st = useApi(base);
  const [step, setStep] = useState('upload');
  const [file, setFile] = useState(null); // { table, fileName }
  const [mapping, setMapping] = useState(null);
  const [rows, setRows] = useState([]); // the rows as uploaded (and fixed here)
  const [extra, setExtra] = useState([]); // departments the coordinator added
  const [checked, setChecked] = useState(null); // the server's answer
  const [busy, run] = useAction(toast);
  const logged = useRef(false);

  const check = (list = rows, ext = extra) => run(async () => {
    const r = await http(`${base}/check`, { method: 'POST', body: { rows: list.map(toApi), extraDepartments: ext, ...(logged.current ? {} : { fileName: file?.fileName }) } });
    logged.current = true;
    setChecked(r);
    setStep('check');
  });
  const pick = (f) => run(async () => {
    const got = await readFile(f);
    setFile(got);
    setMapping(guessMapping(got.table[0]));
    setChecked(null);
    setExtra([]);
    logged.current = false;
  });
  const applyMapping = () => {
    const list = rowsFromTable(file.table, mapping);
    setRows(list);
    check(list);
  };
  const reset = () => { setFile(null); setMapping(null); setRows([]); setChecked(null); setStep('upload'); };

  return (
    <div className="ot-team bi-page" data-testid="bulk-invite">
      <MeCard title="Invite students by email" icon={<IcMail />} sub="Upload your student list. Nm7 emails each student a personal join link on your college’s behalf. Joining shares nothing until the student agrees on the join page, the same as a join code."
        actions={<Link to={`/org/${orgId}/students`} className="btn btn-outline og-btn-sm">Students & groups</Link>} />
      <Loading st={st}>{(o) => (
        <>
          <Seats seats={checked?.seats || o.seats} />
          <nav className="bi-steps" aria-label="Steps">
            {STEPS.map(([k, l]) => {
              const can = k === 'upload' || k === 'track' || (k === 'check' && checked) || (k === 'invite' && checked);
              return <button key={k} type="button" className={`bi-step ${step === k ? 'on' : ''}`} aria-current={step === k ? 'step' : undefined} disabled={!can} onClick={() => setStep(k)} data-testid={`bi-step-${k}`}>{l}</button>;
            })}
          </nav>
          {step === 'upload' && <Upload o={o} file={file} mapping={mapping} setMapping={setMapping} busy={busy} pick={pick} go={applyMapping} reset={reset} />}
          {step === 'check' && checked && <Check o={o} checked={checked} rows={rows} extra={extra} busy={busy}
            fix={(i, row) => { const list = rows.map((r, j) => (j === i ? row : r)); setRows(list); check(list); }}
            addDept={(d) => { const ext = [...extra, d]; setExtra(ext); check(rows, ext); }}
            next={() => setStep('invite')} />}
          {step === 'invite' && checked && <Invite o={o} base={base} checked={checked} rows={rows} extra={extra} busy={busy} run={run} toast={toast}
            done={() => { reset(); st.reload(); setStep('track'); }} />}
          {step === 'track' && <Track base={base} counts={o.counts} toast={toast} />}
        </>
      )}</Loading>
    </div>
  );
}

function Seats({ seats }) {
  if (!seats) return null;
  const unlimited = seats.limit == null;
  return (
    <div className="ot-stats" data-testid="bi-seats">
      <Stat label="Students joined" value={seats.used} />
      <Stat label="Invites waiting" value={seats.waiting} />
      <Stat label="Seats in your plan" value={unlimited ? 'No limit' : seats.limit} />
      <Stat label="Seats left to invite" value={unlimited ? 'No limit' : seats.remaining} tone={!unlimited && seats.remaining === 0 ? 'bad' : undefined} testid="bi-seats-left" />
    </div>
  );
}

function Upload({ o, file, mapping, setMapping, busy, pick, go, reset }) {
  const headers = file?.table[0] || [];
  const missing = mapping ? REQUIRED.filter((f) => mapping[f] < 0) : [];
  return (
    <MeCard title="Upload the student list" icon={<IcUpload />} sub={`An .xlsx or .csv file, up to ${o.maxRows.toLocaleString('en-IN')} rows, with a header row. Columns: roll number, name, email, department, batch (year of passing) and phone (optional). Only these columns are kept.`}
      actions={<button type="button" className="btn btn-outline og-btn-sm" onClick={() => save(new Blob([templateCsv()], { type: 'text/csv;charset=utf-8' }), 'nm7_student_invite_template.csv')} data-testid="bi-template"><IcDownload size={16} /> Template</button>}>
      <label className="field"><span className="label">Student list</span>
        <input type="file" className="input" accept=".xlsx,.csv,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" disabled={busy} onChange={(e) => e.target.files?.[0] && pick(e.target.files[0])} data-testid="bi-file" />
      </label>
      {file && mapping && (
        <div className="stack g12" data-testid="bi-mapping">
          <p className="small muted">{file.fileName}: {file.table.length - 1} rows. We matched your columns; change any that are wrong.</p>
          <div className="bi-map">
            {FIELDS.map((f) => (
              <label key={f} className="field"><span className="label">{FIELD_LABEL[f]}</span>
                <select className="input" value={mapping[f]} onChange={(e) => setMapping({ ...mapping, [f]: Number(e.target.value) })} data-testid={`bi-map-${f}`}>
                  <option value={-1}>Not in this file</option>
                  {headers.map((h, i) => <option key={i} value={i}>{String(h || `Column ${i + 1}`)}</option>)}
                </select>
              </label>
            ))}
          </div>
          {missing.length > 0 && <p className="small bi-bad" role="alert"><IcAlert size={16} /> Pick a column for {missing.map((f) => FIELD_LABEL[f].toLowerCase()).join(', ')}, or those rows will show as problems.</p>}
          <div className="row g8 wrap">
            <button type="button" className="btn btn-signal" disabled={busy} onClick={go} data-testid="bi-check">Check rows</button>
            <button type="button" className="btn btn-outline" disabled={busy} onClick={reset}>Choose another file</button>
          </div>
        </div>
      )}
    </MeCard>
  );
}

function Check({ o, checked, rows, extra, busy, fix, addDept, next }) {
  const [filter, setFilter] = useState('all');
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState(null);
  const s = checked.summary;
  const list = useMemo(() => checked.rows.filter((r) => filter === 'all' || rowTone(r) === filter), [checked, filter]);
  const unknown = useMemo(() => [...new Set(checked.rows.filter((r) => r.problems.some((p) => p.code === 'department_unknown')).map((r) => r.department))].filter((d) => d && !extra.includes(d)), [checked, extra]);
  const shown = list.slice((page - 1) * PAGE, page * PAGE);
  const pages = Math.max(1, Math.ceil(list.length / PAGE));
  return (
    <MeCard title="Check the rows" icon={<IcSearch />} sub="Red rows can’t be invited until you fix them (or skip them). Orange rows were fixed for you: check them. Rows already invited or joined are skipped." testid="bi-checked">
      <div className="bi-chips" role="group" aria-label="Show rows">
        {[['all', `All ${s.total}`], ['ok', `Ready ${s.ready - s.fixed}`], ['warn', `Fixed for you ${s.fixed}`], ['bad', `Problems ${s.problems}`], ['skip', `Skipped ${s.skipped}`]].map(([k, l]) => (
          <button key={k} type="button" className={`mchip ${k === 'bad' ? 'mchip-bad' : k === 'warn' ? 'mchip-warn' : k === 'ok' ? 'mchip-ok' : 'mchip-neutral'} ${filter === k ? 'bi-on' : ''}`} aria-pressed={filter === k} onClick={() => { setFilter(k); setPage(1); }} data-testid={`bi-filter-${k}`}>{l}</button>
        ))}
      </div>
      {unknown.length > 0 && (
        <div className="bi-unknown small" data-testid="bi-unknown">
          <span>Departments we don’t know:</span>
          {unknown.slice(0, 8).map((d) => <button key={d} type="button" className="btn btn-outline og-btn-sm" disabled={busy} onClick={() => addDept(d)}>Add “{d}” as a department</button>)}
          <span className="muted">Or fix the rows to use one of: {o.departments.map((d) => d.code).join(', ')}.</span>
        </div>
      )}
      <div className="table-wrap mtable-wrap">
        <table className="table mtable bi-table">
          <thead><tr><th scope="col">Row</th><th scope="col">Roll number</th><th scope="col">Name</th><th scope="col">Email</th><th scope="col">Group</th><th scope="col">Check</th><th scope="col"><span className="sr-only">Fix</span></th></tr></thead>
          <tbody>
            {shown.map((r) => (editing === r.i
              ? <FixRow key={r.i} row={rows[r.i]} departments={o.departments} busy={busy} onSave={(row) => { setEditing(null); fix(r.i, row); }} onCancel={() => setEditing(null)} />
              : (
                <tr key={r.i} className={`bi-row-${rowTone(r)}`} data-testid="bi-row">
                  <td data-label="Row">{r.i + 2}</td>
                  <td data-label="Roll number">{r.rollNo || <span className="muted">none</span>}</td>
                  <td data-label="Name">{r.name}</td>
                  <td data-label="Email" className="bi-email">{r.email}</td>
                  <td data-label="Group">{r.group}</td>
                  <td data-label="Check" className="small">
                    {r.problems.map((p) => <span key={p.code} className="bi-msg bi-bad">{p.message}</span>)}
                    {r.fixes.map((f) => <span key={f.field} className="bi-msg bi-warn">{fixText(f)}</span>)}
                    {r.notice && <span className="bi-msg muted">{NOTICE[r.notice]}</span>}
                    {rowTone(r) === 'ok' && <span className="bi-msg bi-ok">Ready</span>}
                  </td>
                  <td data-label="Fix">{!r.notice && <button type="button" className="btn btn-outline og-btn-sm" disabled={busy} onClick={() => setEditing(r.i)} data-testid="bi-fix"><IcEdit size={14} /> Fix</button>}</td>
                </tr>
              )))}
          </tbody>
        </table>
      </div>
      {pages > 1 && <div className="row g8 small"><button type="button" className="btn btn-outline og-btn-sm" disabled={page === 1} onClick={() => setPage(page - 1)}>Previous</button><span>Page {page} of {pages}</span><button type="button" className="btn btn-outline og-btn-sm" disabled={page === pages} onClick={() => setPage(page + 1)}>Next</button></div>}
      <div className="row g8 wrap"><button type="button" className="btn btn-signal" disabled={busy || s.ready === 0} onClick={next} data-testid="bi-next">Next: the invite</button></div>
    </MeCard>
  );
}

function FixRow({ row, departments, busy, onSave, onCancel }) {
  const [v, setV] = useState({ ...row });
  return (
    <tr className="bi-row-edit" data-testid="bi-fix-row">
      <td colSpan={7}>
        <form className="bi-fix" onSubmit={(e) => { e.preventDefault(); onSave(v); }}>
          {FIELDS.map((f) => (
            <label key={f} className="field"><span className="label">{FIELD_LABEL[f]}</span>
              <input className="input" value={v[f] || ''} list={f === 'department' ? 'bi-depts' : undefined} onChange={(e) => setV({ ...v, [f]: e.target.value })} data-testid={`bi-fix-${f}`} />
            </label>
          ))}
          <datalist id="bi-depts">{departments.map((d) => <option key={d.code} value={d.code}>{d.name}</option>)}</datalist>
          <div className="row g8"><button type="submit" className="btn btn-signal og-btn-sm" disabled={busy} data-testid="bi-fix-save">Save and check</button><button type="button" className="btn btn-outline og-btn-sm" onClick={onCancel}>Cancel</button></div>
        </form>
      </td>
    </tr>
  );
}

function Invite({ o, base, checked, rows, extra, busy, run, toast, done }) {
  const d = o.defaults;
  const [message, setMessage] = useState(d.message);
  const [days, setDays] = useState(d.expiryDays);
  const [reminder, setReminder] = useState(true);
  const [skip, setSkip] = useState(false);
  const s = checked.summary;
  const left = checked.seats?.remaining;
  const over = left != null && s.ready > left;
  const blocked = (s.problems > 0 && !skip) || over || s.ready === 0;
  const send = () => run(async () => {
    const r = await http(`${base}/send`, { method: 'POST', body: { rows: rows.map(toApi), extraDepartments: extra, skipProblems: skip, message, expiryDays: Number(days), reminder } });
    toast(`${r.invited} invites made: ${r.sentNow} emailed now${r.queued ? `, ${r.queued} more within the hour` : ''}`);
    done();
  });
  return (
    <MeCard title="Invite by email" icon={<IcMail />} sub={`Groups are made or reused by department and batch (for example CSE ${new Date().getFullYear()}). Email only: nothing goes by WhatsApp or SMS.`} testid="bi-invite">
      <label className="field"><span className="label">Your message</span>
        <textarea className="input" rows={5} maxLength={1500} value={message} onChange={(e) => setMessage(e.target.value)} data-testid="bi-message" />
        <span className="xs muted">{'{name}'}, {'{college}'} and {'{group}'} are filled in for each student. The email adds the join button and this note: “{o.consentNote}”</span>
      </label>
      <div className="bi-map">
        <label className="field"><span className="label">Link works for (days)</span>
          <input type="number" className="input" min={d.minExpiryDays} max={d.maxExpiryDays} value={days} onChange={(e) => setDays(e.target.value)} data-testid="bi-days" />
          <span className="xs muted">{d.minExpiryDays} to {d.maxExpiryDays} days. Each link works once, only for that student’s email.</span>
        </label>
        <label className="og-toggle-row small"><input type="checkbox" checked={reminder} onChange={(e) => setReminder(e.target.checked)} data-testid="bi-reminder" /><span>Send one reminder after {d.remindAfterDays} days to students who haven’t joined (never at night, never after they ask us to stop)</span></label>
      </div>
      {s.problems > 0 && <label className="og-toggle-row small"><input type="checkbox" checked={skip} onChange={(e) => setSkip(e.target.checked)} data-testid="bi-skip" /><span>Skip rows with problems ({s.problems})</span></label>}
      {over && <div className="mcard mcard-bad small" role="alert" data-testid="bi-over"><strong>Not enough seats</strong> Your plan has {left} seats left and this list has {s.ready} students to invite. Remove rows to invite up to {left}, or ask your Owner to upgrade the plan.</div>}
      <p className="small muted">{s.ready} students will be invited{s.skipped ? `, ${s.skipped} skipped (already invited or joined)` : ''}. Up to {d.hourlyCap} emails go out each hour.</p>
      <div className="row g8 wrap"><button type="button" className="btn btn-signal" disabled={busy || blocked} onClick={send} data-testid="bi-send">Send {s.ready} invites</button></div>
    </MeCard>
  );
}

function Track({ base, counts: first, toast }) {
  const [state, setState] = useState('all');
  const [q, setQ] = useState('');
  const [page, setPage] = useState(1);
  const st = useApi(`${base}/invites?${new URLSearchParams({ state, q, page })}`);
  const [busy, run] = useAction(toast);
  const [fixing, setFixing] = useState(null);
  const [email, setEmail] = useState('');
  const counts = st.data?.counts || first;
  const resend = (id) => run(async () => { await http(`${base}/invites/${id}/resend`, { method: 'POST' }); st.reload(); }, 'Invite sent again');
  const all = () => run(async () => { const r = await http(`${base}/resend-not-joined`, { method: 'POST' }); st.reload(); return r; }, 'A new link is on its way to everyone who hasn’t joined');
  const fix = (id) => run(async () => { await http(`${base}/invites/${id}`, { method: 'PATCH', body: { email } }); setFixing(null); setEmail(''); st.reload(); }, 'Email fixed and invite sent');
  const csv = () => run(async () => {
    const res = await fetch(`${API_BASE}${base}/invites.csv`, { credentials: 'include' });
    if (!res.ok) throw new Error((await res.json().catch(() => null))?.error?.message || 'The CSV couldn’t be made.');
    save(await res.blob(), `student_invites_${new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Kolkata' })}.csv`);
  }, 'CSV downloaded');
  return (
    <MeCard title="Track invites" icon={<IcUsers />} sub="Opened means the student opened their join link. Joined means they agreed to share and joined their group." testid="bi-track"
      actions={<div className="row g8 wrap"><button type="button" className="btn btn-outline og-btn-sm" disabled={busy} onClick={all} data-testid="bi-resend-all"><IcRefresh size={16} /> Resend to all not joined</button><button type="button" className="btn btn-outline og-btn-sm" disabled={busy} onClick={csv} data-testid="bi-csv"><IcDownload size={16} /> Export CSV</button></div>}>
      <div className="ot-stats" data-testid="bi-counts">
        {[['joined', 'ok'], ['opened'], ['not_opened'], ['bounced', 'bad'], ['queued'], ['expired', 'warn']].map(([k, tone]) => <Stat key={k} label={STATE[k][0]} value={counts?.[k] ?? 0} tone={tone} />)}
      </div>
      <div className="bi-chips" role="group" aria-label="Show invites">
        {['all', 'joined', 'opened', 'not_opened', 'bounced', 'queued', 'expired'].map((k) => (
          <button key={k} type="button" className={`mchip mchip-neutral ${state === k ? 'bi-on' : ''}`} aria-pressed={state === k} onClick={() => { setState(k); setPage(1); }}>{k === 'all' ? 'All' : STATE[k][0]}</button>
        ))}
        <label className="bi-search"><span className="sr-only">Search</span><input className="input" placeholder="Search name, email or roll number" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} data-testid="bi-search" /></label>
      </div>
      <Loading st={st}>{(d) => (d.rows.length === 0 ? <p className="small muted">No invites here yet.</p> : (
        <>
          <div className="table-wrap mtable-wrap">
            <table className="table mtable bi-table">
              <thead><tr><th scope="col">Roll number</th><th scope="col">Name</th><th scope="col">Email</th><th scope="col">Group</th><th scope="col">Status</th><th scope="col"><span className="sr-only">Actions</span></th></tr></thead>
              <tbody>
                {d.rows.map((r) => (
                  <tr key={r.id} data-testid="bi-invite-row">
                    <td data-label="Roll number">{r.rollNo}</td>
                    <td data-label="Name">{r.name}</td>
                    <td data-label="Email" className="bi-email">{fixing === r.id
                      ? <form className="row g8" onSubmit={(e) => { e.preventDefault(); fix(r.id); }}><input className="input" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} aria-label="Correct email" data-testid="bi-fix-email" /><button type="submit" className="btn btn-signal og-btn-sm" disabled={busy}>Save and send</button></form>
                      : r.email}</td>
                    <td data-label="Group">{r.group}</td>
                    <td data-label="Status"><span className={`mchip mchip-${STATE[r.state][1]}`}>{STATE[r.state][0]}</span>{r.stopped && <span className="xs muted"> asked for no more emails</span>}</td>
                    <td data-label="Actions">
                      {r.state === 'bounced' && fixing !== r.id && <button type="button" className="btn btn-outline og-btn-sm" onClick={() => { setFixing(r.id); setEmail(r.email); }} data-testid="bi-fix-bounced">Fix email</button>}
                      {!['joined', 'bounced', 'queued'].includes(r.state) && !r.stopped && <button type="button" className="btn btn-outline og-btn-sm" disabled={busy} onClick={() => resend(r.id)} data-testid="bi-resend">Resend</button>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {d.pages > 1 && <div className="row g8 small"><button type="button" className="btn btn-outline og-btn-sm" disabled={page === 1} onClick={() => setPage(page - 1)}>Previous</button><span>Page {d.page} of {d.pages}</span><button type="button" className="btn btn-outline og-btn-sm" disabled={page >= d.pages} onClick={() => setPage(page + 1)}>Next</button></div>}
        </>
      ))}</Loading>
    </MeCard>
  );
}
