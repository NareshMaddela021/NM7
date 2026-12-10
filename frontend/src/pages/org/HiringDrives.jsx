// College hiring drives (PR H), at the top of Org > Drives: invite a company (name, role, contact email), follow each
// drive's funnel (eligible, opted in, shortlisted, interviewed, offers), the eligible list (readiness, nm7 ID, status),
// "Share list with company" (only students who opted in are shared) and "Schedule round" (an email to the students in
// that round). The server (/api/org/<id>/hiring-drives) decides who may run drives and which students may be listed;
// this file only draws what it sends.
import { useState } from 'react';
import { Dialog, Spinner, useToast } from '../../components/ui';
import { IcBriefcase, IcCalendar, IcMail, IcShield, IcUsers } from '../../components/icons';
import { http, useAction, useApi } from '../admin/live/common';
import { Chip } from '../me/kit';
import { driveDay, ht } from './hiringDriveStrings';
import '../../styles/hiring-drives.css';

const FUNNEL = ['eligible', 'optedIn', 'shortlisted', 'interviewed', 'offers'];
const STATUS_TONE = { eligible: 'neutral', opted_in: 'info', shared: 'accent', shortlisted: 'info', interviewed: 'accent', offered: 'ok', not_selected: 'neutral', withdrawn: 'warn' };
const STATE_TONE = { invited: 'warn', posted: 'ok', cancelled: 'neutral' };

/** The five funnel steps (pure). */
export function FunnelView({ t, f }) {
  return (
    <dl className="hd-funnel" aria-label={t('hd.funnel')} data-testid="hd-funnel">
      {FUNNEL.map((k) => <div key={k} className="hd-step" data-step={k}><dt>{t(`hd.f.${k}`)}</dt><dd>{f?.[k] ?? 0}</dd></div>)}
    </dl>
  );
}

/** The post in short lines (pure). */
export function PostFacts({ t, d }) {
  const p = d.post;
  if (!p) return null;
  return (
    <ul className="hd-facts">
      {d.salary && <li><span>{t('hd.post.salary')}</span> {d.salary}</li>}
      <li><span>{t('hd.post.city')}</span> {p.city}</li>
      <li><span>{t('hd.post.batch')}</span> {p.batch || t('hd.anyBatch')}</li>
      <li><span>{t('hd.post.depts')}</span> {p.departments.length ? p.departments.join(', ') : t('hd.allDepts')}</li>
      <li><span>{t('hd.post.min')}</span> {p.minReadiness}</li>
      <li><span>{t('hd.post.date')}</span> {driveDay(p.driveDate)}</li>
    </ul>
  );
}

/** Every drive (pure). onOpen(id). */
export function DriveList({ t, rows, onOpen }) {
  if (!rows.length) return <p className="small muted" data-testid="hd-none">{t('hd.none')}</p>;
  return (
    <ul className="hd-list">
      {rows.map((d) => (
        <li key={d.id} className="hd-card" data-testid="hd-drive">
          <div className="hd-card-head">
            <span className="hd-card-title"><strong>{d.company}</strong><span className="small muted">{d.role}</span></span>
            <Chip tone={STATE_TONE[d.status] || 'neutral'}>{d.statusName}</Chip>
          </div>
          {d.status === 'invited' && <p className="xs muted">{t('hd.waiting', { company: d.company, date: driveDay(new Date(d.inviteExpiresAt).toISOString().slice(0, 10)) })}</p>}
          {d.status !== 'invited' && <FunnelView t={t} f={d.funnel} />}
          <button type="button" className="btn btn-outline" onClick={() => onOpen(d.id)} data-testid={`hd-open-${d.id}`}>{t('hd.open')}</button>
        </li>
      ))}
    </ul>
  );
}

/** One drive: funnel, post, actions and the eligible list (pure; actions come in as callbacks). */
export function DriveDetail({ t, d, busy, onShare, onRound, onResend, onCancel, onBack }) {
  const live = d.status === 'posted';
  return (
    <div className="stack g12" data-testid="hd-detail">
      <button type="button" className="link-btn small" style={{ alignSelf: 'flex-start' }} onClick={onBack}>{t('hd.back')}</button>
      <div className="hd-card-head">
        <span className="hd-card-title"><strong>{d.company}</strong><span className="small muted">{d.role} · {d.contactEmail}</span></span>
        <Chip tone={STATE_TONE[d.status] || 'neutral'}>{d.statusName}</Chip>
      </div>
      {d.status === 'invited' && <p className="small muted">{t('hd.waiting', { company: d.company, date: driveDay(new Date(d.inviteExpiresAt).toISOString().slice(0, 10)) })}</p>}
      <FunnelView t={t} f={d.funnel} />
      <PostFacts t={t} d={d} />
      <div className="row g8 wrap">
        {live && <button type="button" className="btn btn-signal" disabled={busy} onClick={onShare} data-testid="hd-share"><IcUsers size={16} /> {t('hd.share')}</button>}
        {live && <button type="button" className="btn btn-outline" disabled={busy} onClick={onRound} data-testid="hd-round"><IcCalendar size={16} /> {t('hd.round')}</button>}
        {d.status !== 'cancelled' && <button type="button" className="btn btn-outline" disabled={busy} onClick={onResend} data-testid="hd-resend"><IcMail size={16} /> {t('hd.resend')}</button>}
        {d.status !== 'cancelled' && <button type="button" className="btn btn-ghost" disabled={busy} onClick={onCancel} data-testid="hd-cancel">{t('hd.cancel')}</button>}
      </div>
      {live && <p className="xs muted" data-testid="hd-to-share">{t('hd.shareHelp', { n: d.toShare })} {t('hd.offersNote')}</p>}
      {d.rounds.length > 0 && (
        <section aria-label={t('hd.rounds')}>
          <h4 className="hd-h">{t('hd.rounds')}</h4>
          <ul className="hd-rounds">{d.rounds.map((r) => <li key={r.id}>{t('hd.roundLine', { name: r.name, date: driveDay(r.date), n: r.students })}{r.time ? ` · ${r.time}` : ''}{r.place ? ` · ${r.place}` : ''}</li>)}</ul>
        </section>
      )}
      <section aria-label={t('hd.list')}>
        <h4 className="hd-h">{t('hd.list')}</h4>
        <p className="xs muted">{t('hd.listHelp')}</p>
        {d.students.length === 0 ? <p className="small muted">{t('hd.noStudents')}</p> : (
          <div className="hd-table-wrap">
            <table className="hd-table" data-testid="hd-students">
              <thead><tr><th>{t('hd.col.name')}</th><th>{t('hd.col.nm7')}</th><th>{t('hd.col.dept')}</th><th>{t('hd.col.readiness')}</th><th>{t('hd.col.status')}</th></tr></thead>
              <tbody>
                {d.students.map((s) => (
                  <tr key={s.id} data-status={s.status}>
                    <td>{s.name}</td><td className="mono xs">{s.nm7Id || '-'}</td><td>{s.dept || '-'}{s.batch ? ` · ${s.batch}` : ''}</td>
                    <td><span className={`hd-score hd-band-${s.band}`}>{s.overall ?? '-'}</span></td>
                    <td><Chip tone={STATUS_TONE[s.status] || 'neutral'}>{s.statusName}</Chip></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      <p className="xs muted hd-sees"><IcShield size={14} /> <strong>{t('hd.companySees')}:</strong> {d.companySees}</p>
    </div>
  );
}

/** The invite form (pure-ish: onSend(body) does the call). */
export function InviteForm({ t, busy, onSend }) {
  const [f, setF] = useState({ company: '', role: '', contactName: '', contactEmail: '' });
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const send = async (e) => { e.preventDefault(); if (await onSend(f)) setF({ company: '', role: '', contactName: '', contactEmail: '' }); };
  return (
    <form className="hd-invite" onSubmit={send} aria-label={t('hd.invite')} data-testid="hd-invite">
      <strong className="hd-h">{t('hd.invite')}</strong>
      <div className="hd-fields">
        <label className="field"><span className="label">{t('hd.company')}</span><input className="input" required minLength={2} maxLength={80} value={f.company} onChange={set('company')} data-testid="hd-company" /></label>
        <label className="field"><span className="label">{t('hd.role')}</span><input className="input" required minLength={2} maxLength={80} value={f.role} onChange={set('role')} data-testid="hd-role" /></label>
        <label className="field"><span className="label">{t('hd.contactName')}</span><input className="input" maxLength={80} value={f.contactName} onChange={set('contactName')} /></label>
        <label className="field"><span className="label">{t('hd.contactEmail')}</span><input className="input" type="email" required maxLength={200} value={f.contactEmail} onChange={set('contactEmail')} data-testid="hd-email" /></label>
      </div>
      <p className="xs muted">{t('hd.inviteHelp')}</p>
      <button type="submit" className="btn btn-signal" style={{ alignSelf: 'flex-start' }} disabled={busy} data-testid="hd-send">{busy && <Spinner />}{t('hd.send')}</button>
    </form>
  );
}

/** Schedule round: pick students from the company's list (pure-ish). */
export function RoundForm({ t, d, busy, onSend, onClose }) {
  const listed = d.students.filter((s) => ['shared', 'shortlisted', 'interviewed', 'offered', 'not_selected'].includes(s.status));
  const [f, setF] = useState({ name: '', date: d.post?.driveDate || '', time: '', place: '' });
  const [ids, setIds] = useState(() => new Set(listed.map((s) => s.id)));
  const flip = (id) => { const n = new Set(ids); if (n.has(id)) n.delete(id); else n.add(id); setIds(n); };
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const send = (e) => { e.preventDefault(); onSend({ ...f, ids: [...ids] }); };
  return (
    <Dialog showTitle title={`${t('hd.round')} · ${d.company}`} onClose={onClose}>
      <form className="stack g8" onSubmit={send} data-testid="hd-round-form">
        <div className="hd-fields">
          <label className="field"><span className="label">{t('hd.roundName')}</span><input className="input" required minLength={2} maxLength={60} value={f.name} onChange={set('name')} data-testid="hd-round-name" /></label>
          <label className="field"><span className="label">{t('hd.roundDate')}</span><input className="input" type="date" required value={f.date} onChange={set('date')} data-testid="hd-round-date" /></label>
          <label className="field"><span className="label">{t('hd.roundTime')}</span><input className="input" type="time" value={f.time} onChange={set('time')} /></label>
          <label className="field"><span className="label">{t('hd.roundPlace')}</span><input className="input" maxLength={120} value={f.place} onChange={set('place')} /></label>
        </div>
        <fieldset className="hd-who"><legend className="label">{t('hd.roundWho')}</legend>
          {listed.map((s) => <label key={s.id} className="hd-pick"><input type="checkbox" checked={ids.has(s.id)} onChange={() => flip(s.id)} /> {s.name} <span className="xs faint">{s.statusName}</span></label>)}
        </fieldset>
        <p className="xs muted">{t('hd.roundEmail')}</p>
        <button type="submit" className="btn btn-signal" style={{ alignSelf: 'flex-start' }} disabled={busy || !ids.size} data-testid="hd-round-send">{t('hd.roundSend')}</button>
      </form>
    </Dialog>
  );
}

function Detail({ t, base, id, onBack, onChanged }) {
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const st = useApi(`${base}/${id}`);
  const [d, setD] = useState(null);
  const [round, setRound] = useState(false);
  const cur = d && d.id === id ? d : st.data;
  if (!cur) return st.error ? <p className="error" role="alert">{st.error.message}</p> : <div className="row g8 muted" role="status"><Spinner /> Loading…</div>;
  const share = () => run(async () => { const r = await http(`${base}/${id}/share`, { method: 'POST' }); setD(r); onChanged(); toast(t('hd.shared', { n: r.shared })); });
  const resend = () => run(async () => { await http(`${base}/${id}/resend`, { method: 'POST' }); st.reload(); }, t('hd.resent'));
  const cancel = () => { if (window.confirm(t('hd.cancelAsk'))) run(async () => { await http(`${base}/${id}`, { method: 'DELETE' }); onChanged(); onBack(); }, t('hd.cancelled')); };
  const sendRound = (body) => run(async () => { const r = await http(`${base}/${id}/rounds`, { method: 'POST', body }); setRound(false); setD(null); st.reload(); toast(t('hd.roundSent', { n: r.sent })); });
  return (
    <>
      <DriveDetail t={t} d={cur} busy={busy} onShare={share} onRound={() => setRound(true)} onResend={resend} onCancel={cancel} onBack={onBack} />
      {round && <RoundForm t={t} d={cur} busy={busy} onSend={sendRound} onClose={() => setRound(false)} />}
    </>
  );
}

/** The section on Org > Drives. */
export default function HiringDrives({ orgId }) {
  const t = ht();
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const base = `/api/org/${orgId}/hiring-drives`;
  const st = useApi(base);
  const [open, setOpen] = useState(null);
  if (st.error?.status === 404) return null; // not a college, or the plan has no drives
  const data = st.data;
  const send = (body) => run(async () => { await http(base, { method: 'POST', body }); st.reload(); return true; }, t('hd.sent', { email: body.contactEmail }));
  return (
    <section className="mcard hd" aria-label={t('hd.title')} data-testid="hiring-drives">
      <header className="mcard-h">
        <span className="mcard-ic" aria-hidden="true"><IcBriefcase size={18} /></span>
        <span className="mcard-ht"><strong className="mcard-title">{t('hd.title')}</strong><span className="mcard-sub">{t('hd.sub')}</span></span>
      </header>
      {!data ? (st.error ? <p className="error" role="alert">{st.error.message}</p> : <div className="row g8 muted" role="status"><Spinner /> Loading…</div>) : !data.canRun ? <p className="small muted" data-testid="hd-no-access">{t('hd.noAccess')}</p> : open ? (
        <Detail t={t} base={base} id={open} onBack={() => setOpen(null)} onChanged={st.reload} />
      ) : (
        <div className="stack g16">
          <InviteForm t={t} busy={busy} onSend={send} />
          <DriveList t={t} rows={data.drives} onOpen={setOpen} />
        </div>
      )}
    </section>
  );
}
