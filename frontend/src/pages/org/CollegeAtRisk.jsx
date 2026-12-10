// College Dashboard at-risk list (Plan C, C3), on Org > Dashboard under the readiness parts: the students who need a
// hand (Overall below 40, or no practice for 7 days or more), most urgent first, with why (reason chips), and two
// actions per student and for everyone in the view: an email reminder (email only, never WhatsApp or SMS; the server
// keeps one per student every 3 days, skips students who turned reminders off and holds night requests until 9 AM)
// and a 14-day catch-up plan of nm7 lessons and practice. A name opens the student's readiness card. The server
// (…/readiness/at-risk, /students/{id}, /remind, /remind-all, /plans, /plans/all) lists only students who share with
// the college, inside the viewer's groups and the page's filters; this file only draws and asks.
import { useState } from 'react';
import { Dialog, Spinner, useToast } from '../../components/ui';
import { IcCalendar, IcClock, IcFlag, IcMail, IcStar, IcTarget } from '../../components/icons';
import { http, useApi } from '../admin/live/common';
import { at, AR_SOURCE_NAME } from './collegeAtRiskStrings';
import '../../styles/college-readiness.css';
import '../../styles/readiness.css';
import '../../styles/college-atrisk.css';

const num = (v) => (v == null ? '–' : Number(v).toLocaleString('en-IN'));

/** The at-risk request for these filters ("show all" asks for every row). */
export function atRiskUrl(base, { group, batch, dept } = {}, all = false) {
  const q = new URLSearchParams();
  if (group) q.set('group', group);
  if (batch) q.set('batch', String(batch));
  if (dept) q.set('dept', dept);
  if (all) q.set('limit', '5000');
  const s = q.toString();
  return `${base}/readiness/at-risk${s ? `?${s}` : ''}`;
}

/** The body of a "for everyone in this view" request (the same filters as the page). */
export function viewBody({ group, batch, dept } = {}) {
  return { group: group || null, batch: batch ? Number(batch) : null, dept: dept || '' };
}

export function lastActiveText(t, days) {
  if (days == null) return t('ar.never');
  if (days <= 0) return t('ar.today');
  if (days === 1) return t('ar.yesterday');
  return t('ar.daysAgo', { n: days });
}

/** The line shown after a reminder or plan request. */
export function resultText(t, r) {
  if (!r) return t('ar.failed');
  if (r.assigned != null) return t('ar.assigned', { assigned: r.assigned, skipped: r.skipped });
  if (r.queued) return t('ar.queued', { queued: r.queued, skipped: r.skipped });
  return t('ar.sent', { sent: r.sent, skipped: r.skipped });
}

const whenText = (ms) => new Date(ms).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });
const CHIP_TONE = { inactive: 'bad', weak: 'warn', no_resume: 'info', mock_missed: 'neutral' };

function Score({ t, score, band }) {
  if (score == null) return <span className="ar-score" data-band="no_data">{t('ar.noScore')}</span>;
  return <span className="ar-score" data-band={band}><strong>{score}</strong></span>;
}

function Row({ t, r, can, busy, onOpen, onRemind, onAssign }) {
  const plan = r.plan;
  return (
    <tr data-testid={`ar-row-${r.id}`}>
      <th scope="row" className="ar-name">
        <button type="button" className="cr-pick" onClick={() => onOpen(r)} aria-label={t('ar.open', { name: r.name })} data-testid={`ar-open-${r.id}`}>{r.name || '–'}</button>
        <span className="cr-n">{r.group}</span>
      </th>
      <td>{r.dept || '–'}</td>
      <td className="ar-id">{r.nm7Id || '–'}</td>
      <td><Score t={t} score={r.overall} band={r.band} /></td>
      <td className="ar-num">{num(r.points)}</td>
      <td className="ar-num">{num(r.weekPoints)}</td>
      <td>{lastActiveText(t, r.inactiveDays)}</td>
      <td>
        <ul className="ar-chips" aria-label={t('ar.reasons')}>
          {r.reasons.map((c) => <li key={`${c.key}-${c.skill || ''}`} className={`mchip mchip-${CHIP_TONE[c.key] || 'neutral'}`} data-testid={`ar-chip-${c.key}`}>{c.label}</li>)}
        </ul>
      </td>
      <td>
        <span className="ar-acts">
          {can.remind && (r.canRemind
            ? <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={() => onRemind(r)} data-testid={`ar-remind-${r.id}`}><IcMail size={14} aria-hidden="true" />{t('ar.remind')}</button>
            : <span className="xs muted" title={r.remindedAt ? t('ar.remindedHelp', { when: whenText(r.remindedAt), n: 3 }) : undefined} data-testid={`ar-reminded-${r.id}`}>{t('ar.reminded')}</span>)}
          {plan
            ? <span className="ar-plan" title={t('ar.planHelp', { day: Math.min(plan.day, 14), pct: plan.pct })} data-testid={`ar-plan-${r.id}`}><span className="ar-plan-bar" aria-hidden="true"><span style={{ width: `${plan.pct}%` }} /></span><span className="xs">{t('ar.planOn', { pct: plan.pct })}</span></span>
            : can.assign && <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={() => onAssign(r)} data-testid={`ar-assign-${r.id}`}><IcCalendar size={14} aria-hidden="true" />{t('ar.assign')}</button>}
        </span>
      </td>
    </tr>
  );
}

/** The list from GET …/readiness/at-risk (pure, so tests can draw every state). */
export function AtRiskView({ d, lang = 'en', busy = false, all = false, onAll, onOpen, onRemind, onAssign, onRemindAll, onAssignAll }) {
  const t = at(lang);
  const can = d.can || {};
  const gap = d.rules?.remindGapDays ?? 3;
  return (
    <section className="mcard cr-card ar" aria-labelledby="ar-h" data-testid="ar">
      <span className="row between g8 ar-head">
        <span className="pld-card-h">
          <span className="pld-card-ic" aria-hidden="true"><IcFlag /></span>
          <span className="stack g4"><strong id="ar-h" className="pld-card-title">{t('ar.title')} <span className="ar-total" data-testid="ar-total">{t('ar.count', { n: d.total })}</span></strong><span className="xs muted">{t('ar.sub')}</span></span>
        </span>
        {d.total > 0 && (can.remind || can.assign) && (
          <span className="row g8 ar-bulk">
            {can.remind && <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={onRemindAll} data-testid="ar-remind-all"><IcMail size={14} aria-hidden="true" />{t('ar.remindAll')}</button>}
            {can.assign && <button type="button" className="btn btn-signal btn-sm" disabled={busy} onClick={onAssignAll} data-testid="ar-assign-all"><IcCalendar size={14} aria-hidden="true" />{t('ar.assignAll')}</button>}
          </span>
        )}
      </span>
      {can.remind && d.total > 0 && <span className="xs muted" data-testid="ar-email-only">{t('ar.emailOnly', { n: gap })}</span>}
      {d.total === 0 ? <p className="cr-note" data-testid="ar-none">{t('ar.none')}</p> : (
        <div className="ar-wrap" role="region" aria-label={t('ar.title')} tabIndex={0}>
          <table className="ar-table" data-testid="ar-table">
            <colgroup><col className="ar-c-name" /><col className="ar-c-dept" /><col className="ar-c-id" /><col className="ar-c-score" /><col className="ar-c-num" /><col className="ar-c-num" /><col className="ar-c-last" /><col className="ar-c-why" /><col className="ar-c-act" /></colgroup>
            <thead><tr>{['name', 'dept', 'nm7Id', 'readiness', 'points', 'week', 'lastActive', 'reasons', 'actions'].map((k) => <th key={k} scope="col">{t(`ar.${k}`)}</th>)}</tr></thead>
            <tbody>{d.rows.map((r) => <Row key={r.id} t={t} r={r} can={can} busy={busy} onOpen={onOpen} onRemind={onRemind} onAssign={onAssign} />)}</tbody>
          </table>
        </div>
      )}
      {d.total > d.rows.length && <button type="button" className="link-btn small ar-more" onClick={() => onAll?.(true)} data-testid="ar-show-all">{t('ar.showAll', { n: d.total })}</button>}
      {all && d.total > (d.rules?.show ?? 25) && <button type="button" className="link-btn small ar-more" onClick={() => onAll?.(false)} data-testid="ar-show-less">{t('ar.showLess')}</button>}
    </section>
  );
}

function Tile({ label, children, testid }) {
  return <span className="rd-tile ar-tile" data-testid={testid}><span className="xs muted">{label}</span>{children}</span>;
}

/** The readiness card for the TPO, from GET …/readiness/students/{id} (pure). */
export function CardView({ c, lang = 'en', canStop = false, onStop, busy = false }) {
  const t = at(lang);
  const rd = c.readiness;
  const plan = c.plan;
  const sources = (rd?.sources || []).filter((s) => s.points > 0);
  return (
    <div className="stack g12 ar-card" data-testid="ar-card">
      <span className="small muted">{t('ar.cardSub', { name: c.name })}</span>
      <span className="row g8 ar-card-meta">
        <span className="small">{c.dept || '–'} · {c.group}</span>
        {c.nm7Id && <span className="small muted">{t('ar.nm7Id')} {c.nm7Id}</span>}
        <span className="small muted"><IcClock size={14} aria-hidden="true" /> {t('ar.lastActive')}: {lastActiveText(t, c.inactiveDays)}</span>
      </span>
      {c.reasons?.length > 0 && <ul className="ar-chips">{c.reasons.map((r) => <li key={`${r.key}-${r.skill || ''}`} className={`mchip mchip-${CHIP_TONE[r.key] || 'neutral'}`}>{r.label}</li>)}</ul>}
      {rd ? (
        <div className="ar-scores" data-testid="ar-card-scores">
          <Tile label={t('ar.overall')} testid="ar-card-overall"><Score t={t} score={rd.overall.score} band={rd.overall.band} /><span className="xs">{rd.overall.score == null ? '' : rd.overall.label}</span></Tile>
          {rd.skills.map((s) => <Tile key={s.key} label={s.name} testid={`ar-card-${s.key}`}><Score t={t} score={s.score} band={s.band} /></Tile>)}
        </div>
      ) : <p className="cr-note" data-testid="ar-card-nosnap">{t('ar.noSnapshot')}</p>}
      <div className="ar-scores ar-scores-3">
        <Tile label={t('ar.points')} testid="ar-card-points"><strong className="rd-num"><IcStar size={14} aria-hidden="true" /> {num(c.points?.total)}</strong></Tile>
        <Tile label={t('ar.week')} testid="ar-card-week"><strong className="rd-num">{num(c.points?.week)}</strong></Tile>
        <Tile label={t('ar.streak')} testid="ar-card-streak"><strong className="rd-num">{t('ar.days', { n: c.streak ?? 0 })}</strong></Tile>
      </div>
      <div className="stack g4" data-testid="ar-card-sources">
        <strong className="small">{t('ar.pointsFrom')}</strong>
        {sources.length ? <ul className="rd-sources">{sources.map((s) => <li key={s.source}><span>{AR_SOURCE_NAME[s.source] || s.source}</span><strong>{s.points}</strong></li>)}</ul>
          : <span className="small muted">{t('ar.noPoints')}</span>}
      </div>
      <div className="stack g4" data-testid="ar-card-plan">
        <strong className="small"><IcTarget size={14} aria-hidden="true" /> {t('ar.plan')}</strong>
        {plan ? (
          <>
            <span className="small">{plan.title}</span>
            <span className="ar-plan-bar ar-plan-bar-lg" role="progressbar" aria-valuenow={plan.pct} aria-valuemin={0} aria-valuemax={100} aria-label={t('ar.plan')}><span style={{ width: `${plan.pct}%` }} /></span>
            <span className="xs muted">
              {plan.status === 'finished' ? t('ar.planFinished') : plan.status === 'stopped' ? t('ar.planStopped') : t('ar.planDay', { day: Math.max(1, Math.min(plan.day, 14)) })}
              {' · '}{t('ar.planTasks', plan.tasks)}{' · '}{t('ar.planDaily', plan.daily)}
            </span>
            {canStop && plan.status === 'active' && <button type="button" className="link-btn xs ar-stop" disabled={busy} onClick={() => onStop(plan)} data-testid="ar-stop">{t('ar.stopPlan')}</button>}
          </>
        ) : <span className="small muted">{t('ar.noPlan')}</span>}
      </div>
    </div>
  );
}

function Card({ base, id, name, lang, canStop, onClose, onChanged }) {
  const t = at(lang);
  const toast = useToast();
  const st = useApi(`${base}/readiness/students/${encodeURIComponent(id)}`);
  const [busy, setBusy] = useState(false);
  const stop = async (plan) => {
    setBusy(true);
    try { await http(`${base}/readiness/plans/${encodeURIComponent(plan.id)}`, { method: 'DELETE' }); toast(t('ar.stopped')); st.reload(); onChanged(); } catch (e) { toast(e.message || t('ar.failed')); } finally { setBusy(false); }
  };
  return (
    <Dialog title={`${t('ar.card')}: ${st.data?.name || name}`} showTitle wide onClose={onClose}>
      {st.error ? <p className="error" role="alert">{st.error.message}</p>
        : !st.data ? <div className="row g8 muted" role="status"><Spinner /> {t('ar.loading')}</div>
          : <CardView c={st.data} lang={lang} canStop={canStop} onStop={stop} busy={busy} />}
      <span className="row g8" style={{ justifyContent: 'flex-end', marginTop: 12 }}><button type="button" className="btn btn-outline" onClick={onClose}>{t('ar.close')}</button></span>
    </Dialog>
  );
}

function Confirm({ title, text, ok, busy, onOk, onClose, lang }) {
  const t = at(lang);
  return (
    <Dialog title={title} showTitle onClose={onClose}>
      <p className="small" data-testid="ar-confirm-text">{text}</p>
      <span className="row g8" style={{ justifyContent: 'flex-end' }}>
        <button type="button" className="btn btn-outline" onClick={onClose}>{t('ar.cancel')}</button>
        <button type="button" className="btn btn-signal" disabled={busy} onClick={onOk} data-testid="ar-confirm-ok">{ok}</button>
      </span>
    </Dialog>
  );
}

/** The at-risk list on the college Dashboard. `filters`: {group, batch, dept} from the page address. */
export default function AtRisk({ base, filters, lang = 'en' }) {
  const t = at(lang);
  const toast = useToast();
  const [all, setAll] = useState(false);
  const st = useApi(atRiskUrl(base, filters, all));
  const [busy, setBusy] = useState(false);
  const [ask, setAsk] = useState(null); // {kind: remindAll | assignAll | assignOne, n, row}
  const [open, setOpen] = useState(null); // the row whose card is open
  const send = async (path, body) => {
    setBusy(true);
    try { const r = await http(`${base}/readiness/${path}`, { method: 'POST', body }); toast(resultText(t, r)); st.reload(); } catch (e) { toast(e.message || t('ar.failed')); } finally { setBusy(false); setAsk(null); }
  };
  if (st.error) return <div className="mcard mcard-bad" role="alert">{t('ar.loadError')} {st.error.message}</div>;
  if (!st.data) return <div className="pld-loading" role="status" aria-label={t('ar.loading')}><Spinner /> {t('ar.loading')}</div>;
  const d = st.data;
  if (!Array.isArray(d.rows)) return null;
  const gap = d.rules?.remindGapDays ?? 3;
  return (
    <>
      <AtRiskView
        d={d} lang={lang} busy={busy} all={all} onAll={setAll}
        onOpen={(r) => setOpen(r)}
        onRemind={(r) => send('remind', { ids: [r.id] })}
        onAssign={(r) => setAsk({ kind: 'assignOne', n: 1, row: r })}
        onRemindAll={() => setAsk({ kind: 'remindAll', n: d.total })}
        onAssignAll={() => setAsk({ kind: 'assignAll', n: d.total })}
      />
      {ask?.kind === 'remindAll' && <Confirm lang={lang} busy={busy} title={t('ar.confirmRemindTitle')} text={t('ar.confirmRemind', { n: ask.n, gap })} ok={t('ar.send', { n: ask.n })} onOk={() => send('remind-all', viewBody(filters))} onClose={() => setAsk(null)} />}
      {ask?.kind === 'assignAll' && <Confirm lang={lang} busy={busy} title={t('ar.confirmAssignTitle')} text={t('ar.confirmAssign', { n: ask.n })} ok={t('ar.assignN', { n: ask.n })} onOk={() => send('plans/all', viewBody(filters))} onClose={() => setAsk(null)} />}
      {ask?.kind === 'assignOne' && <Confirm lang={lang} busy={busy} title={t('ar.confirmOneAssignTitle')} text={t('ar.confirmOneAssign', { name: ask.row.name })} ok={t('ar.assignOne')} onOk={() => send('plans', { ids: [ask.row.id] })} onClose={() => setAsk(null)} />}
      {open && <Card base={base} id={open.id} name={open.name} lang={lang} canStop={!!d.can?.assign} onClose={() => setOpen(null)} onChanged={st.reload} />}
    </>
  );
}
