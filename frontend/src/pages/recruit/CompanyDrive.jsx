// A college's hiring drive, for the invited company contact (PR H): /recruiter/drive/:token. The contact signs in with
// a one-time code emailed to the invited address (if they have no nm7 recruiter account, signing in makes it for them,
// by their own action; nm7 never makes or signs in to one on their behalf), posts the drive (role, salary, city,
// batch, departments, minimum readiness, drive date), then sees ONLY the students who opted in to this drive and whom
// the college shared: skill scores and the shared resume (no contact details). Stages change only by hand; an offer
// goes onto the college's Offers page. The server checks all of this on every request.
import { useCallback, useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { Dialog, Spinner, useToast } from '../../components/ui';
import { IcBriefcase, IcShield } from '../../components/icons';
import { keepAccount, readAccount } from '../../lib/recruiterPortal';
import { usePageMeta } from '../../lib/meta';
import { API_BASE, ApiError } from '../../services/http';
import ErrorBoundary from '../../components/ErrorBoundary';
import ResumePreview from '../builder/ResumePreview';
import { designOf } from '../builder/design';
import { Chip } from '../me/kit';
import { FunnelView } from '../org/HiringDrives';
import { driveDay, ht } from '../org/hiringDriveStrings';
import Shell from './RecruiterShell';
import '../../styles/hiring-drives.css';

async function rq(path, { method = 'GET', body } = {}) {
  let res;
  try {
    res = await fetch(API_BASE + path, {
      method,
      headers: { ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}), ...(readAccount() ? { 'X-Recruiter-Account': readAccount() } : {}) },
      body: body !== undefined ? JSON.stringify(body) : undefined,
      cache: 'no-store',
      credentials: 'omit',
    });
  } catch {
    throw new ApiError(0, 'network', 'We can’t reach the server. Check your internet and try again.');
  }
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, data?.error?.code || 'error', data?.error?.message || 'Something went wrong. Please try again.');
  return data;
}

const STAGE_KEYS = ['none', 'shortlisted', 'interviewed', 'not_selected'];

/** The post form (pure-ish: onSave(body)). */
export function PostForm({ t, info, busy, onSave }) {
  const p = info.post || {};
  const [f, setF] = useState({
    role: p.role || info.role || '', salaryLpa: p.salaryLpa ?? '', salaryMaxLpa: p.salaryMaxLpa ?? '', city: p.city || '',
    batch: p.batch ?? '', departments: p.departments || [], minReadiness: p.minReadiness ?? 0, driveDate: p.driveDate || '', about: p.about || '',
  });
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const flip = (dept) => setF({ ...f, departments: f.departments.includes(dept) ? f.departments.filter((x) => x !== dept) : [...f.departments, dept] });
  const save = (e) => {
    e.preventDefault();
    onSave({ ...f, salaryLpa: Number(f.salaryLpa), salaryMaxLpa: f.salaryMaxLpa === '' ? null : Number(f.salaryMaxLpa), batch: f.batch === '' ? null : Number(f.batch), minReadiness: Number(f.minReadiness) || 0 });
  };
  return (
    <form className="mcard hd-post" onSubmit={save} aria-label={t('hd.co.post')} data-testid="hd-post-form">
      <strong className="hd-h">{info.post ? t('hd.co.edit') : t('hd.co.post')}</strong>
      <div className="hd-fields">
        <label className="field"><span className="label">{t('hd.role')}</span><input className="input" required minLength={2} maxLength={80} value={f.role} onChange={set('role')} /></label>
        <label className="field"><span className="label">{t('hd.co.salaryMin')}</span><input className="input" type="number" step="0.1" min="0" max="500" required value={f.salaryLpa} onChange={set('salaryLpa')} data-testid="hd-salary" /></label>
        <label className="field"><span className="label">{t('hd.co.salaryMax')}</span><input className="input" type="number" step="0.1" min="0" max="500" value={f.salaryMaxLpa} onChange={set('salaryMaxLpa')} /></label>
        <label className="field"><span className="label">{t('hd.post.city')}</span><input className="input" required minLength={2} maxLength={60} value={f.city} onChange={set('city')} data-testid="hd-city" /></label>
        <label className="field"><span className="label">{t('hd.post.batch')}</span>
          <select className="input" value={f.batch} onChange={set('batch')} data-testid="hd-batch"><option value="">{t('hd.anyBatch')}</option>{(info.options?.batches || []).map((b) => <option key={b} value={b}>{b}</option>)}</select></label>
        <label className="field"><span className="label">{t('hd.post.min')}</span><input className="input" type="number" min="0" max="100" value={f.minReadiness} onChange={set('minReadiness')} data-testid="hd-min" /></label>
        <label className="field"><span className="label">{t('hd.post.date')}</span><input className="input" type="date" required value={f.driveDate} onChange={set('driveDate')} data-testid="hd-date" /></label>
      </div>
      <fieldset className="hd-who"><legend className="label">{t('hd.post.depts')} ({t('hd.allDepts').toLowerCase()} when none picked)</legend>
        {(info.options?.departments || []).map((d) => <label key={d} className="hd-pick"><input type="checkbox" checked={f.departments.includes(d)} onChange={() => flip(d)} /> {d}</label>)}
      </fieldset>
      <label className="field"><span className="label">{t('hd.co.about')}</span><textarea className="input" rows={2} maxLength={600} value={f.about} onChange={set('about')} /></label>
      <button type="submit" className="btn btn-signal" style={{ alignSelf: 'flex-start' }} disabled={busy} data-testid="hd-post">{busy && <Spinner />}{info.post ? t('hd.co.edit') : t('hd.co.post')}</button>
    </form>
  );
}

/** The opted-in students (pure). */
export function StudentList({ t, rows, stages, busy, onView, onStage, onOffer }) {
  if (!rows.length) return <p className="small muted" data-testid="hd-co-none">{t('hd.co.noStudents')}</p>;
  return (
    <ul className="hd-list" data-testid="hd-co-students">
      {rows.map((s) => (
        <li key={s.cid} className="hd-card">
          <div className="hd-card-head">
            <span className="hd-card-title"><strong>{s.name}</strong><span className="xs muted mono">{s.nm7Id || ''} · {s.dept}{s.batch ? ` · ${s.batch}` : ''}</span></span>
            <Chip tone={s.stage === 'offered' ? 'ok' : 'info'}>{s.stageName}</Chip>
          </div>
          <ul className="hd-skills">
            <li><span>{t('hd.co.overall')}</span> <strong>{s.overall ?? '-'}</strong></li>
            {s.skills.map((k) => <li key={k.key}><span>{k.name}</span> {k.score ?? '-'}</li>)}
          </ul>
          <div className="row g8 wrap">
            <button type="button" className="btn btn-outline" onClick={() => onView(s)}>{t('hd.co.view')}</button>
            {s.stage !== 'offered' && (
              <label className="hd-stage"><span className="xs muted">{t('hd.co.stage')}</span>
                <select className="input" value={s.stage} disabled={busy} onChange={(e) => onStage(s, e.target.value)} aria-label={`${t('hd.co.stage')} · ${s.name}`}>
                  {STAGE_KEYS.map((k) => <option key={k} value={k}>{stages?.[k] || k}</option>)}
                </select></label>
            )}
            {s.stage !== 'offered' && <button type="button" className="btn btn-signal" disabled={busy} onClick={() => onOffer(s)} data-testid="hd-co-offer">{t('hd.co.offer')}</button>}
          </div>
        </li>
      ))}
    </ul>
  );
}

function SignIn({ t, token, info, onSession }) {
  const [sent, setSent] = useState(false);
  const [code, setCode] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const send = async (e) => { e?.preventDefault(); setBusy(true); setError(''); try { await rq(`/api/hiring-drive/${token}/code`, { method: 'POST' }); setSent(true); } catch (err) { setError(err.message); } finally { setBusy(false); } };
  const verify = async (e) => { e.preventDefault(); setBusy(true); setError(''); try { const r = await rq(`/api/hiring-drive/${token}/session`, { method: 'POST', body: { code } }); onSession(r.session); } catch (err) { setError(err.message); setBusy(false); } };
  return (
    <form className="mcard rc-signin" onSubmit={sent ? verify : send} aria-label={t('hd.co.signIn')}>
      <span className="mkicker rc-kicker">{t('hd.co.kicker')}</span>
      <h1 className="display rc-h1">{info.company} · {info.role}</h1>
      <p className="rc-lead">{t('hd.co.from', { college: info.college, company: info.company })}</p>
      <p className="small">{t('hd.co.signInHelp', { email: info.emailHint })}</p>
      {!sent ? <button type="submit" className="btn btn-signal rc-wide" disabled={busy} data-testid="hd-co-code">{t('hd.co.sendCode')}</button> : (
        <>
          <p className="rc-sent" role="status">{t('hd.co.codeSent', { email: info.emailHint })}</p>
          <div className="field"><label className="label" htmlFor="hd-code">{t('hd.co.code')}</label>
            <input id="hd-code" className="input mono rc-code" inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))} /></div>
          <button type="submit" className="btn btn-signal rc-wide" disabled={busy || code.length !== 6}>{t('hd.co.verify')}</button>
        </>
      )}
      {error && <p className="error" role="alert">{error}</p>}
    </form>
  );
}

function OfferDialog({ t, s, busy, onSend, onClose }) {
  const [f, setF] = useState({ ctcLpa: '', type: 'full_time' });
  return (
    <Dialog showTitle title={`${t('hd.co.offer')} · ${s.name}`} onClose={onClose}>
      <form className="stack g8" onSubmit={(e) => { e.preventDefault(); onSend({ ctcLpa: f.ctcLpa === '' ? null : Number(f.ctcLpa), type: f.type }); }}>
        <label className="field"><span className="label">{t('hd.co.ctc')}</span><input className="input" type="number" step="0.1" min="0" max="500" value={f.ctcLpa} onChange={(e) => setF({ ...f, ctcLpa: e.target.value })} /></label>
        <label className="field"><span className="label">{t('hd.co.type')}</span>
          <select className="input" value={f.type} onChange={(e) => setF({ ...f, type: e.target.value })}><option value="full_time">Full-time</option><option value="internship">Internship</option><option value="ppo">PPO</option></select></label>
        <button type="submit" className="btn btn-signal" style={{ alignSelf: 'flex-start' }} disabled={busy}>{t('hd.co.offer')}</button>
      </form>
    </Dialog>
  );
}

function ResumeDialog({ token, s, onClose }) {
  const [st, setSt] = useState({ loading: true });
  useEffect(() => { rq(`/api/hiring-drive/${token}/students/${s.cid}`).then((data) => setSt({ data }), (error) => setSt({ error })); }, [token, s.cid]);
  return (
    <Dialog showTitle wide title={s.name} onClose={onClose}>
      {st.loading ? <div className="row g12 muted" role="status"><Spinner /> Loading…</div>
        : st.error ? <p role="alert">{st.error.message}</p>
          : !st.data.resume ? <p className="small muted">{ht()('hd.co.noResume')}</p>
            : <ErrorBoundary title="This resume couldn’t be shown." text="Something in it couldn’t be drawn."><ResumePreview data={st.data.resume} design={designOf(st.data.resume)} /></ErrorBoundary>}
    </Dialog>
  );
}

function Drive({ t, token, info, onReload, onSignedOut }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const [list, setList] = useState(null);
  const [view, setView] = useState(null);
  const [offer, setOffer] = useState(null);
  const load = useCallback(() => (info.status === 'posted' ? rq(`/api/hiring-drive/${token}/students`).then(setList, (e) => { if (e.status === 401) onSignedOut(); else toast(e.message); }) : null), [token, info.status, onSignedOut, toast]);
  useEffect(() => { load(); }, [load]);
  const go = async (fn, ok) => { setBusy(true); try { await fn(); if (ok) toast(ok); } catch (e) { toast(e.message); } finally { setBusy(false); } };
  const save = (body) => go(async () => { await rq(`/api/hiring-drive/${token}/post`, { method: 'PUT', body }); onReload(); }, t('hd.co.posted'));
  const stage = (s, value) => go(async () => { await rq(`/api/hiring-drive/${token}/students/${s.cid}/stage`, { method: 'PUT', body: { stage: value } }); await load(); });
  const sendOffer = (body) => go(async () => { await rq(`/api/hiring-drive/${token}/students/${offer.cid}/offer`, { method: 'POST', body }); setOffer(null); await load(); }, t('hd.co.offerMade'));
  return (
    <div className="stack g20" data-testid="hd-company">
      <div className="rc-head">
        <div className="rc-head-text">
          <span className="mkicker rc-kicker">{t('hd.co.kicker')}</span>
          <h1 className="display rc-h1">{info.company} · {(info.post && info.post.role) || info.role}</h1>
          <span className="rc-sub">{t('hd.co.from', { college: info.college, company: info.company })}{info.post?.driveDate ? ` · ${driveDay(info.post.driveDate)}` : ''}</span>
        </div>
      </div>
      <PostForm key={info.post ? 'edit' : 'new'} t={t} info={info} busy={busy} onSave={save} />
      {info.status === 'posted' && (
        <section className="mcard stack g12" aria-label={t('hd.co.students')}>
          <header className="mcard-h"><span className="mcard-ic" aria-hidden="true"><IcBriefcase size={18} /></span>
            <span className="mcard-ht"><strong className="mcard-title">{t('hd.co.students')}</strong><span className="mcard-sub">{t('hd.co.studentsHelp')}</span></span></header>
          {list && <FunnelView t={t} f={{ ...list.funnel, eligible: list.funnel.shared }} />}
          {!list ? <div className="row g8 muted" role="status"><Spinner /> Loading…</div> : <StudentList t={t} rows={list.students} stages={info.stages} busy={busy} onView={setView} onStage={stage} onOffer={setOffer} />}
          <p className="xs muted">{t('hd.co.manual')}</p>
        </section>
      )}
      <p className="rc-note"><IcShield size={16} /> {info.companySees}</p>
      {view && <ResumeDialog token={token} s={view} onClose={() => setView(null)} />}
      {offer && <OfferDialog t={t} s={offer} busy={busy} onSend={sendOffer} onClose={() => setOffer(null)} />}
    </div>
  );
}

export default function CompanyDrive() {
  const { token } = useParams();
  const t = ht();
  const [st, setSt] = useState({ loading: true });
  const [n, setN] = useState(0);
  usePageMeta({ title: 'Campus hiring drive', description: 'A college invited your company to a hiring drive on Nm7.', noindex: true });
  useEffect(() => { rq(`/api/hiring-drive/${token}`).then((data) => setSt({ data }), (error) => setSt({ error })); }, [token, n]);
  const reload = useCallback(() => setN((x) => x + 1), []);
  const signedOut = useCallback(() => { keepAccount(''); reload(); }, [reload]);
  let body;
  if (st.loading) body = <div className="row g12 muted" role="status"><Spinner /> Loading…</div>;
  else if (st.error) body = <p className="error mcard" role="alert">{st.error.status === 404 ? 'This link isn’t valid. Ask the college for a new one.' : st.error.message}</p>;
  else if (!st.data.signedIn) body = <SignIn t={t} token={token} info={st.data} onSession={(s) => { keepAccount(s); reload(); }} />;
  else body = <Drive t={t} token={token} info={st.data} onReload={reload} onSignedOut={signedOut} />;
  return <Shell>{body}</Shell>;
}
