// My college (PR C): find and join your college's organization on Nm7, and show college, branch and year with the
// verified state. Three ways in: the college email (a code is sent to it), the college code, or picking it from the
// list (not verified until checked later). "My college isn't listed" asks Nm7 to add it. Joining still asks for
// consent and the resume to share, exactly like a group join code (the server does the join: app/college/joining.py).
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Spinner, useToast } from '../../components/ui';
import { LIVE } from '../../lib/auth';
import { blankResume, reloadMe } from '../../lib/customerStore';
import { createResume, flush } from '../../lib/meLive';
import { http } from '../../services/http';
import { PATHS, REQUEST_STATUS, STATES, branchParts, checkLine, isVerified, joinBody, profileBody, requestProblem, statusLabel, yearLabel } from '../../lib/collegeJoin';
import FieldInputs from '../org/FieldInputs';
import { Chip } from './kit';
import { IcBuilding, IcCheckCircle, IcInfo, IcKey, IcMail, IcSearch, IcShield } from '../../components/icons';

const NEW = '__new__';
const REQUEST_CONSENT = 'When Nm7 adds my college, join me to it and share my resume with my college and Nm7 for printing and placement support.';

function useLoad(path) {
  const [st, setSt] = useState({ loading: !!path });
  const [n, setN] = useState(0);
  useEffect(() => {
    if (!path) return undefined;
    let off = false;
    http(path).then((data) => !off && setSt({ data }), (error) => !off && setSt({ error }));
    return () => { off = true; };
  }, [path, n]);
  return { ...st, reload: () => setN((x) => x + 1), set: (data) => setSt({ data }) };
}

/** College, branch and year with the verified state (the Job Profile and the top of My college). */
export function CollegeSummary({ c, edit }) {
  if (!c) return null;
  return (
    <div className="row g12" style={{ alignItems: 'flex-start', flexWrap: 'wrap' }} data-testid="college-summary">
      <span className="mcard-ic violet" aria-hidden="true"><IcBuilding /></span>
      <span className="stack g4" style={{ flex: '1 1 220px', minWidth: 0 }}>
        <strong>{c.orgName}</strong>
        <span className="small muted">{[c.city, c.state].filter(Boolean).join(', ')}</span>
        <span className="small" data-testid="college-branch-year">{[c.branch || 'Branch not added', c.year ? yearLabel(c.year) : 'Year not added'].join(' · ')}</span>
        <span className="xs faint">{checkLine(c)}</span>
      </span>
      <Chip tone={isVerified(c) ? 'ok' : 'warn'} testid="college-status">{isVerified(c) && <IcCheckCircle size={14} />} {statusLabel(c)}</Chip>
      {edit}
    </div>
  );
}

/** Branch (with "Other") and year of passing. */
export function BranchYear({ v, set, branches, years, idp = 'cy' }) {
  return (
    <div className="row g12" style={{ flexWrap: 'wrap' }}>
      <div className="field" style={{ flex: '1 1 200px' }}>
        <label className="label" htmlFor={`${idp}-b`}>Branch</label>
        <select id={`${idp}-b`} className="input" value={v.branch} onChange={(e) => set({ ...v, branch: e.target.value })}>
          <option value="">Choose…</option>
          {branches.map((b) => <option key={b} value={b}>{b}</option>)}
        </select>
      </div>
      {v.branch === 'Other' && (
        <div className="field" style={{ flex: '1 1 200px' }}>
          <label className="label" htmlFor={`${idp}-o`}>Your branch</label>
          <input id={`${idp}-o`} className="input" maxLength={60} value={v.other} onChange={(e) => set({ ...v, other: e.target.value })} />
        </div>
      )}
      <div className="field" style={{ flex: '1 1 160px' }}>
        <label className="label" htmlFor={`${idp}-y`}>Year of passing</label>
        <select id={`${idp}-y`} className="input" value={v.year || ''} onChange={(e) => set({ ...v, year: e.target.value ? Number(e.target.value) : '' })}>
          <option value="">Choose…</option>
          {years.map((y) => <option key={y} value={y}>{y}</option>)}
        </select>
      </div>
    </div>
  );
}


/** The college email: send a code, type it, and the server keeps the proved domain for 30 minutes. */
export function EmailProof({ onProved, verifyUrl = '/api/me/college/email/verify' }) {
  const toast = useToast();
  const [email, setEmail] = useState('');
  const [code, setCode] = useState('');
  const [sent, setSent] = useState(null);
  const [busy, setBusy] = useState(false);
  const send = async () => {
    setBusy(true);
    try { const r = await http('/api/me/college/email/code', { method: 'POST', body: { email } }); setSent(r.org); toast('Code sent. Check your college inbox.'); } catch (e) { toast(e.message); } finally { setBusy(false); }
  };
  const confirm = async () => {
    setBusy(true);
    try { onProved(await http(verifyUrl, { method: 'POST', body: { email, code } })); } catch (e) { toast(e.message); } finally { setBusy(false); }
  };
  return (
    <div className="stack g8" data-testid="email-proof">
      <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'flex-end' }}>
        <div className="field" style={{ flex: '1 1 240px' }}>
          <label className="label" htmlFor="ce-email">Your college email</label>
          <input id="ce-email" className="input" type="email" placeholder="e.g. 21a01@student.college.ac.in" value={email} maxLength={200} onChange={(e) => setEmail(e.target.value.trim())} />
        </div>
        <button type="button" className="btn btn-outline" disabled={busy || !email.includes('@')} onClick={send}>{sent ? 'Send again' : 'Send code'}</button>
      </div>
      {sent && (
        <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'flex-end' }}>
          <div className="field" style={{ flex: '0 1 180px' }}>
            <label className="label" htmlFor="ce-code">Code from the email</label>
            <input id="ce-code" className="input mono" inputMode="numeric" maxLength={6} value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))} />
          </div>
          <button type="button" className="btn btn-signal" disabled={busy || code.length !== 6} onClick={confirm}>Confirm</button>
          <span className="xs faint" style={{ flexBasis: '100%' }}>This email belongs to {sent.name}. We keep only its domain, not the address.</span>
        </div>
      )}
    </div>
  );
}

/** The three ways to find the college (plus "isn't listed"). */
export function PathTabs({ path, setPath }) {
  return (
    <div className="row g8" role="radiogroup" aria-label="How to find your college" style={{ flexWrap: 'wrap' }} data-testid="college-paths">
      {PATHS.map(([k, l, d]) => (
        <label key={k} className={`mcard ${path === k ? 'mcard-accent' : ''}`} style={{ flex: '1 1 180px', cursor: 'pointer', padding: 12 }}>
          <span className="row g8"><input type="radio" name="college-path" checked={path === k} onChange={() => setPath(k)} /> <strong className="small">{l}</strong></span>
          <span className="xs faint">{d}</span>
        </label>
      ))}
    </div>
  );
}

/** After the college is found: consent, its questions, branch and year, and the resume to share. */
export function JoinStep({ picked, f, set, resumes, branches, years, busy, onJoin, onBack }) {
  const info = picked.info;
  const defs = info.group?.customFields || [];
  const verified = picked.method !== 'list';
  return (
    <form className="stack g12" aria-label={`Join ${info.org.name}`} data-testid="college-join-step" onSubmit={(e) => { e.preventDefault(); onJoin(); }}>
      <div className="row g8" style={{ alignItems: 'center', flexWrap: 'wrap' }}>
        <strong>{info.org.name}</strong>
        <span className="small muted">{[info.org.city, info.org.state].filter(Boolean).join(', ')}</span>
        <Chip tone={verified ? 'ok' : 'warn'} testid="join-status">{verified ? 'Will be verified' : 'Not verified yet'}</Chip>
      </div>
      {info.problem && <p className="small" role="alert" style={{ color: 'var(--danger)' }}>{info.problem}</p>}
      <label className="og-toggle-row">
        <input type="checkbox" checked={f.consent} onChange={(e) => set({ ...f, consent: e.target.checked })} />
        <span>{info.consentText}</span>
      </label>
      {info.group?.shareWithRecruiters && (
        <label className="og-toggle-row">
          <input type="checkbox" checked={f.recruit} onChange={(e) => set({ ...f, recruit: e.target.checked })} />
          <span>Allow {info.org.name} to share my resume with recruiters <span className="small muted">(optional)</span></span>
        </label>
      )}
      {defs.length > 0 && <div className="og-join-fields"><FieldInputs defs={defs} values={f.fields} set={(fields) => set({ ...f, fields })} idPrefix="cj" /></div>}
      <BranchYear v={f} set={set} branches={branches} years={years} idp="cj-by" />
      <ResumePick value={f.resume} set={(resume) => set({ ...f, resume })} resumes={resumes} idp="cj-r" />
      {info.group?.requireApproval && <span className="xs faint">{info.org.name} checks new members before your resume is shared.</span>}
      <div className="row g8">
        <button type="submit" className="btn btn-signal" disabled={busy || !f.consent || !!info.problem}>{busy ? 'Joining…' : `Join ${info.org.name}`}</button>
        <button type="button" className="btn btn-outline" onClick={onBack}>Back</button>
      </div>
    </form>
  );
}

function ResumePick({ value, set, resumes, idp }) {
  return (
    <div className="field">
      <label className="label" htmlFor={idp}>Resume to share</label>
      <select id={idp} className="input" value={value} onChange={(e) => set(e.target.value)}>
        {resumes.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
        <option value={NEW}>Start a new resume</option>
      </select>
    </div>
  );
}

/** "My college isn't listed": name, city, state, optional website / domain; Nm7 checks it. */
export function RequestForm({ f, set, resumes, busy, onSubmit, onCancel }) {
  const problem = requestProblem(f);
  return (
    <form className="stack g12" aria-label="Ask Nm7 to add my college" data-testid="college-request-form" onSubmit={(e) => { e.preventDefault(); onSubmit(); }}>
      <strong className="small">Ask Nm7 to add your college</strong>
      <span className="xs faint">We check it, usually within 2 working days, and email you. Once it is added you join it (not verified until you confirm your college email or code).</span>
      <div className="field"><label className="label" htmlFor="cr-n">College name</label><input id="cr-n" className="input" maxLength={120} value={f.name} onChange={(e) => set({ ...f, name: e.target.value })} /></div>
      <div className="row g12" style={{ flexWrap: 'wrap' }}>
        <div className="field" style={{ flex: '1 1 180px' }}><label className="label" htmlFor="cr-c">City</label><input id="cr-c" className="input" maxLength={60} value={f.city} onChange={(e) => set({ ...f, city: e.target.value })} /></div>
        <div className="field" style={{ flex: '1 1 180px' }}><label className="label" htmlFor="cr-s">State</label>
          <select id="cr-s" className="input" value={f.state} onChange={(e) => set({ ...f, state: e.target.value })}><option value="">Choose…</option>{STATES.map((s) => <option key={s} value={s}>{s}</option>)}</select>
        </div>
      </div>
      <div className="row g12" style={{ flexWrap: 'wrap' }}>
        <div className="field" style={{ flex: '1 1 180px' }}><label className="label" htmlFor="cr-w">Website (optional)</label><input id="cr-w" className="input" maxLength={200} placeholder="www.college.ac.in" value={f.website} onChange={(e) => set({ ...f, website: e.target.value.trim() })} /></div>
        <div className="field" style={{ flex: '1 1 180px' }}><label className="label" htmlFor="cr-d">College email domain (optional)</label><input id="cr-d" className="input" maxLength={100} placeholder="college.ac.in" value={f.domain} onChange={(e) => set({ ...f, domain: e.target.value.trim() })} /></div>
      </div>
      <ResumePick value={f.resume} set={(resume) => set({ ...f, resume })} resumes={resumes} idp="cr-r" />
      <label className="og-toggle-row"><input type="checkbox" checked={f.consent} onChange={(e) => set({ ...f, consent: e.target.checked })} /><span>{REQUEST_CONSENT}</span></label>
      {problem && f.touched && <p className="small" role="alert" style={{ color: 'var(--danger)' }}>{problem}</p>}
      <div className="row g8">
        <button type="submit" className="btn btn-signal" disabled={busy}>Send request</button>
        <button type="button" className="btn btn-outline" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}

export function RequestList({ requests }) {
  if (!requests?.length) return null;
  return (
    <ul className="mlist" aria-label="Colleges you asked us to add" data-testid="college-requests">
      {requests.map((r) => (
        <li key={r.id} className="mitem">
          <span className="mitem-main">
            <span className="mitem-title">{r.name}</span>
            <span className="mitem-meta">{[r.city, r.state].filter(Boolean).join(', ')}{r.status === 'approved' && r.orgName ? ` · added as ${r.orgName}` : ''}{r.status === 'rejected' && r.reason ? ` · Why: ${r.reason}` : ''}</span>
          </span>
          <Chip tone={r.status === 'approved' ? 'ok' : r.status === 'rejected' ? 'bad' : 'neutral'}>{REQUEST_STATUS[r.status] || r.status}</Chip>
        </li>
      ))}
    </ul>
  );
}

const blankJoin = { consent: false, recruit: false, fields: {}, branch: '', other: '', year: '', resume: '' };
const blankRequest = { name: '', city: '', state: '', website: '', domain: '', consent: false, resume: '', touched: false };

async function resumeIdFor(choice, name) {
  await flush();
  if (choice !== NEW) return choice;
  const id = `r-${Date.now().toString(36)}`;
  await createResume({ id, name: String(name).slice(0, 80), data: blankResume(), active: true });
  return id;
}

/** The My college card on My groups. */
export default function MyCollege() {
  const toast = useToast();
  const st = useLoad(LIVE ? '/api/me/college' : null);
  const rs = useLoad(LIVE ? '/api/me/resumes' : null);
  const [path, setPath] = useState('email');
  const [picked, setPicked] = useState(null);
  const [f, setF] = useState(blankJoin);
  const [req, setReq] = useState(null);
  const [q, setQ] = useState('');
  const [found, setFound] = useState([]);
  const [code, setCode] = useState('');
  const [busy, setBusy] = useState(false);
  const [edit, setEdit] = useState(null);
  const [verifying, setVerifying] = useState('');
  const resumes = [...(rs.data || [])].sort((a, b) => (b.updated || 0) - (a.updated || 0));
  const firstResume = resumes[0]?.id || NEW;

  useEffect(() => {
    if (path !== 'list' || q.trim().length < 2) { setFound([]); return undefined; }
    const t = setTimeout(() => { http(`/api/me/college/search?q=${encodeURIComponent(q.trim())}`).then(setFound, () => setFound([])); }, 300);
    return () => clearTimeout(t);
  }, [path, q]);

  if (!LIVE) return null;
  if (st.loading) return <section className="mcard" aria-label="My college"><span className="small muted" role="status"><Spinner /> Loading…</span></section>;
  if (st.error) return null;
  const s = st.data;
  const run = async (fn, ok) => { setBusy(true); try { await fn(); if (ok) toast(ok); } catch (e) { toast(e.message); } finally { setBusy(false); } };
  const pick = (info, method) => { setPicked({ info, method }); setF({ ...blankJoin, resume: firstResume }); };
  const open = (id, method) => run(async () => pick(await http(`/api/me/college/orgs/${id}`), method));
  const join = () => run(async () => {
    const resumeId = await resumeIdFor(f.resume || firstResume, picked.info.org.name);
    st.set(await http('/api/me/college/join', { method: 'POST', body: joinBody(picked, f, code, resumeId) }));
    setPicked(null); reloadMe();
  }, 'You joined your college');
  const sendRequest = () => {
    setReq({ ...req, touched: true });
    if (requestProblem(req)) return;
    run(async () => {
      const resumeId = await resumeIdFor(req.resume || firstResume, 'My resume');
      await http('/api/me/college/requests', { method: 'POST', body: { name: req.name, city: req.city, state: req.state, website: req.website, domain: req.domain, consent: true, resumeId } });
      setReq(null); st.reload();
    }, 'Request sent. We’ll email you.');
  };

  if (s.college) {
    const c = s.college;
    return (
      <section className="mcard" aria-label="My college" id="college" data-testid="my-college">
        <CollegeSummary c={c} edit={!edit && <button type="button" className="btn btn-outline og-btn-sm" onClick={() => setEdit({ ...branchParts(c.branch, s.branches), year: c.year || '' })}>Edit branch and year</button>} />
        {edit && (
          <form className="stack g8" aria-label="Branch and year" onSubmit={(e) => { e.preventDefault(); run(async () => { st.set(await http('/api/me/college', { method: 'PATCH', body: profileBody(edit) })); setEdit(null); }, 'Saved'); }}>
            <BranchYear v={edit} set={setEdit} branches={s.branches} years={s.years} idp="ce-by" />
            <div className="row g8"><button type="submit" className="btn btn-signal" disabled={busy}>Save</button><button type="button" className="btn btn-outline" onClick={() => setEdit(null)}>Cancel</button></div>
          </form>
        )}
        {!isVerified(c) && <VerifyBox c={c} verifying={verifying} setVerifying={setVerifying} busy={busy} run={run} done={(next) => { st.set(next); setVerifying(''); }} />}
        <RequestList requests={s.requests} />
      </section>
    );
  }

  return (
    <section className="mcard mcard-accent stack g12" aria-label="My college" id="college" data-testid="my-college">
      <header className="mcard-h">
        <span className="mcard-ic" aria-hidden="true"><IcBuilding /></span>
        <span className="mcard-ht"><h2 className="mcard-title">Join your college</h2><span className="mcard-sub">Your college sees the resume you share, for printing and placement support. You can leave any time.</span></span>
      </header>
      {picked ? (
        <JoinStep picked={picked} f={f} set={setF} resumes={resumes} branches={s.branches} years={s.years} busy={busy} onJoin={join} onBack={() => setPicked(null)} />
      ) : req ? (
        <RequestForm f={req} set={setReq} resumes={resumes} busy={busy} onSubmit={sendRequest} onCancel={() => setReq(null)} />
      ) : (
        <>
          {s.suggested && (
            <div className="acc-note stack g8 small" role="note" data-testid="college-suggested">
              <span><IcShield size={14} /> Your email is from <strong>{s.suggested.name}</strong> ({s.suggested.domain}).</span>
              <button type="button" className="btn btn-signal" style={{ alignSelf: 'flex-start' }} disabled={busy} onClick={() => open(s.suggested.id, 'email')}>Join {s.suggested.name} as verified</button>
            </div>
          )}
          <PathTabs path={path} setPath={setPath} />
          {path === 'email' && <EmailProof onProved={(info) => pick(info, 'email')} />}
          {path === 'code' && (
            <form className="row g8" style={{ flexWrap: 'wrap', alignItems: 'flex-end' }} aria-label="College code" onSubmit={(e) => { e.preventDefault(); run(async () => pick(await http('/api/me/college/code/check', { method: 'POST', body: { code } }), 'code')); }}>
              <div className="field" style={{ flex: '1 1 200px' }}><label className="label" htmlFor="cc-code"><IcKey size={14} /> College code</label><input id="cc-code" className="input mono" maxLength={12} placeholder="e.g. K7M2QX9P" value={code} onChange={(e) => setCode(e.target.value.toUpperCase())} /></div>
              <button type="submit" className="btn btn-signal" disabled={busy || code.replace(/[^A-Z0-9]/g, '').length !== 8}>Check code</button>
            </form>
          )}
          {path === 'list' && (
            <div className="stack g8">
              <div className="field"><label className="label" htmlFor="cl-q"><IcSearch size={14} /> College name or city</label><input id="cl-q" className="input" type="search" maxLength={80} value={q} onChange={(e) => setQ(e.target.value)} /></div>
              {found.length > 0 && <ul className="mlist" aria-label="Colleges found">{found.map((o) => <li key={o.id} className="mitem"><span className="mitem-main"><span className="mitem-title">{o.name}</span><span className="mitem-meta">{[o.city, o.state].filter(Boolean).join(', ')}</span></span><button type="button" className="btn btn-outline og-btn-sm" disabled={busy} onClick={() => open(o.id, 'list')}>Choose</button></li>)}</ul>}
              {q.trim().length >= 2 && found.length === 0 && <span className="small muted">No college found yet.</span>}
            </div>
          )}
          <button type="button" className="btn btn-ghost small" style={{ alignSelf: 'flex-start' }} onClick={() => setReq({ ...blankRequest, name: path === 'list' ? q.trim() : '', resume: firstResume })}><IcInfo size={14} /> My college isn’t listed</button>
          <RequestList requests={s.requests} />
        </>
      )}
    </section>
  );
}

/** Verify a membership that is not verified yet: the college email, or the college code. */
export function VerifyBox({ c, verifying, setVerifying, busy, run, done }) {
  const [code, setCode] = useState('');
  return (
    <div className="well stack g8" data-testid="college-verify">
      <strong className="small">Get verified</strong>
      <span className="xs faint">Verified students can show up on college leaderboards and in their college’s numbers.</span>
      <div className="row g8" style={{ flexWrap: 'wrap' }}>
        {c.canVerifyByEmail && <button type="button" className={`btn ${verifying === 'email' ? 'btn-signal' : 'btn-outline'} og-btn-sm`} onClick={() => setVerifying('email')}><IcMail size={14} /> With my college email</button>}
        <button type="button" className={`btn ${verifying === 'code' ? 'btn-signal' : 'btn-outline'} og-btn-sm`} onClick={() => setVerifying('code')}><IcKey size={14} /> With the college code</button>
      </div>
      {verifying === 'email' && <EmailProof onProved={() => run(async () => done(await http('/api/me/college/verify', { method: 'POST', body: { method: 'domain' } })), 'You’re verified')} />}
      {verifying === 'code' && (
        <form className="row g8" style={{ flexWrap: 'wrap', alignItems: 'flex-end' }} onSubmit={(e) => { e.preventDefault(); run(async () => done(await http('/api/me/college/verify', { method: 'POST', body: { method: 'code', code } })), 'You’re verified'); }}>
          <div className="field" style={{ flex: '1 1 200px' }}><label className="label" htmlFor="cv-code">College code</label><input id="cv-code" className="input mono" maxLength={12} value={code} onChange={(e) => setCode(e.target.value.toUpperCase())} /></div>
          <button type="submit" className="btn btn-signal" disabled={busy || code.replace(/[^A-Z0-9]/g, '').length !== 8}>Verify</button>
        </form>
      )}
    </div>
  );
}


/** The Job Profile's "My college" line: college, branch and year with the verified state, or a way to join. */
export function ProfileCollege() {
  const st = useLoad(LIVE ? '/api/me/college' : null);
  if (!LIVE || st.loading || st.error) return null;
  const c = st.data?.college;
  return (
    <section className="mcard" aria-label="My college" data-testid="profile-college">
      {c ? <CollegeSummary c={c} edit={<Link className="btn btn-outline" to="/me/groups#college">Edit</Link>} /> : (
        <div className="row g12" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
          <span className="mcard-ic violet" aria-hidden="true"><IcBuilding /></span>
          <span className="small" style={{ flex: '1 1 220px' }}>Add your college, branch and year so your college can find you.</span>
          <Link className="btn btn-outline" to="/me/groups#college">Join your college</Link>
        </div>
      )}
    </section>
  );
}
