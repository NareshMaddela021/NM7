// Drive prep sprints (Plan C, C4), on Org > Dashboard under the readiness parts: a college gives a batch or group a
// day-by-day plan before a company's campus drive (every task opens an Nm7 practice page) and follows each sprint:
// students assigned, average % progress, next milestone and how many are behind; open one for its student list.
// The server (…/sprints) decides who may look and change, and shows only students who share with the college,
// inside the viewer's groups; this file only draws what it sends. Company names are labels for the drive only.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Dialog, Spinner, useToast } from '../../components/ui';
import { IcCalendar, IcFlag, IcTarget, IcUsers } from '../../components/icons';
import { http, useAction, useApi } from '../admin/live/common';
import { sprintDate, st } from './collegeSprintStrings';
import '../../styles/college-sprints.css';

const OTHER = '__other';
const pctBar = (v) => Math.max(0, Math.min(100, v || 0));

/** The status line of a sprint: "Starts 12 Dec", "Day 4 of 30" or "Plan finished". */
export function statusText(t, s) {
  if (s.status === 'upcoming') return t('sp.st.upcoming', { date: sprintDate(s.start) });
  if (s.status === 'running') return t('sp.st.running', { n: s.dayOf, of: s.days });
  return t('sp.st.finished');
}

/** Who a sprint goes to, in words: "B.Tech 2026 · 2026 batch · CSE". */
export function audienceText(t, s) {
  const parts = [s.group ? s.groups.join(', ') : t('sp.allGroups')];
  if (s.batch) parts.push(`${t('sp.batch')} ${s.batch}`);
  if (s.dept) parts.push(s.dept);
  return parts.join(' · ');
}

/** The Drives page link for a sprint: the drive day for its company when there is one. */
export function driveHref(orgId, s) {
  if (!orgId || !s.drivesOn) return null;
  return s.drive ? `/org/${orgId}/drives?drive=${encodeURIComponent(s.drive.id)}` : `/org/${orgId}/drives`;
}

function Progress({ value, label }) {
  return (
    <span className="sp-prog">
      <span className="sp-bar" role="progressbar" aria-valuenow={value ?? 0} aria-valuemin={0} aria-valuemax={100} aria-label={label}><span style={{ width: `${pctBar(value)}%` }} /></span>
      <strong className="sp-pct">{value == null ? '-' : `${value}%`}</strong>
    </span>
  );
}

function Milestone({ t, m }) {
  if (!m) return <span className="small muted">{t('sp.noMilestone')}</span>;
  return <span className="stack g2"><span className="small">{t('sp.milestone', { n: m.n, title: m.title })}</span><span className="xs muted">{t('sp.by', { date: sprintDate(m.date) })}</span></span>;
}

function DriveLink({ t, orgId, s }) {
  const href = driveHref(orgId, s);
  if (!href) return null;
  return <Link className="xs sp-drive" to={href} data-testid={`sp-drive-${s.id}`}>{s.drive ? t('sp.driveLink', { name: s.drive.name }) : t('sp.drivesPage')}</Link>;
}

/** The list of sprints (pure). onOpen(id): a sprint picked. */
export function SprintList({ t, rows, orgId, onOpen, behindAfter = 2 }) {
  return (
    <div className="sp-wrap" role="region" aria-label={t('sp.title')} tabIndex={0}>
      <table className="sp-table" data-testid="sp-table">
        <colgroup><col className="sp-col-co" /><col /><col className="sp-col-prog" /><col className="sp-col-next" /><col /></colgroup>
        <thead><tr><th scope="col">{t('sp.colCompany')}</th><th scope="col">{t('sp.colAssigned')}</th><th scope="col">{t('sp.colProgress')}</th><th scope="col">{t('sp.colNext')}</th><th scope="col" title={t('sp.behindHelp', { n: behindAfter })}>{t('sp.colBehind')}</th></tr></thead>
        <tbody>
          {rows.map((s) => (
            <tr key={s.id} data-testid={`sp-row-${s.id}`} data-status={s.status}>
              <th scope="row" className="sp-co">
                <button type="button" className="sp-pick" onClick={() => onOpen(s.id)} aria-label={t('sp.open', { company: s.company })}>{s.company}</button>
                <span className="xs muted">{t('sp.drive', { date: sprintDate(s.driveDate) })} · {statusText(t, s)}</span>
                <span className="xs muted">{audienceText(t, s)}</span>
                <DriveLink t={t} orgId={orgId} s={s} />
              </th>
              <td className="sp-num" data-testid={`sp-assigned-${s.id}`}>{s.assigned}</td>
              <td><Progress value={s.avgProgress} label={t('sp.colProgress')} /></td>
              <td><Milestone t={t} m={s.nextMilestone} /></td>
              <td className="sp-num" data-testid={`sp-behind-${s.id}`}><span className={s.behind ? 'sp-behind-n' : ''}>{s.behind}</span></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** One sprint: its numbers, milestones, the plan and the student list (pure). */
export function SprintDetail({ t, d, orgId, onBack, onEdit, onDelete }) {
  const [plan, setPlan] = useState(false);
  return (
    <div className="stack g12" data-testid="sp-detail">
      <span className="row between g8 sp-detail-h">
        <button type="button" className="link-btn small" onClick={onBack} data-testid="sp-back">{t('sp.back')}</button>
        {d.canManage && (
          <span className="row g8">
            <button type="button" className="btn btn-outline btn-sm" onClick={onEdit} data-testid="sp-edit">{t('sp.edit')}</button>
            <button type="button" className="btn btn-outline btn-sm" onClick={onDelete} data-testid="sp-delete">{t('sp.delete')}</button>
          </span>
        )}
      </span>
      <span className="stack g4">
        <strong className="sp-detail-title">{d.company}</strong>
        <span className="small muted">{t('sp.drive', { date: sprintDate(d.driveDate) })} · {t('sp.days', { n: d.days })} · {statusText(t, d)}</span>
        <span className="small muted">{t('sp.audience', { who: audienceText(t, d) })}{d.mock ? ` · ${t('sp.mock', { name: d.mock.name })}` : ''}{d.pack ? ` · ${t('sp.fromPack', { name: d.pack.name })}` : ''}</span>
        <DriveLink t={t} orgId={orgId} s={d} />
      </span>
      <div className="sp-nums">
        <span className="pld-tile sp-tile"><span className="pld-tile-label">{t('sp.colAssigned')}</span><strong className="pld-tile-num" data-testid="sp-d-assigned">{d.assigned}</strong></span>
        <span className="pld-tile sp-tile"><span className="pld-tile-label">{t('sp.colProgress')}</span><strong className="pld-tile-num">{d.avgProgress == null ? '-' : `${d.avgProgress}%`}</strong></span>
        <span className="pld-tile sp-tile"><span className="pld-tile-label">{t('sp.colBehind')}</span><strong className="pld-tile-num" data-testid="sp-d-behind">{d.behind}</strong><span className="pld-tile-sub">{t('sp.behindHelp', { n: d.rules?.behindAfter ?? 2 })}</span></span>
        <span className="pld-tile sp-tile"><span className="pld-tile-label">{t('sp.colNext')}</span><Milestone t={t} m={d.nextMilestone} /></span>
      </div>
      <ol className="sp-steps" aria-label={t('sp.plan')}>
        {d.plan.milestones.map((m) => <li key={m.day} data-past={m.date < (d.today || '') || undefined}><strong className="small">{t('sp.milestone', { n: m.n, title: m.title })}</strong><span className="xs muted">{t('sp.by', { date: sprintDate(m.date) })}</span></li>)}
      </ol>
      <button type="button" className="link-btn small sp-plan-btn" onClick={() => setPlan(!plan)} aria-expanded={plan} data-testid="sp-plan-toggle">{t('sp.plan')}</button>
      {plan && (
        <ol className="sp-days" data-testid="sp-plan">
          {d.plan.days.map((x) => <li key={x.day}><span className="xs muted sp-day">{t('sp.day', { n: x.day })} · {sprintDate(x.date)}</span><span className="small">{x.title}</span><span className="xs muted">{t(`sp.k.${x.kind}`)} · {t('sp.min', { n: x.minutes })}</span></li>)}
        </ol>
      )}
      <section className="stack g8" aria-label={t('sp.students')}>
        <span className="stack g2"><strong className="small">{t('sp.students')}</strong><span className="xs muted">{t('sp.studentsSub')}</span></span>
        {d.students.length === 0 ? <span className="small muted" data-testid="sp-no-students">{t('sp.noStudents')}</span> : (
          <div className="sp-wrap" role="region" aria-label={t('sp.students')} tabIndex={0}>
            <table className="sp-table sp-students" data-testid="sp-students">
              <colgroup><col className="sp-col-name" /><col /><col /><col /><col className="sp-col-prog" /><col /><col className="sp-col-status" /></colgroup>
              <thead><tr><th scope="col">{t('sp.colName')}</th><th scope="col">{t('sp.colRoll')}</th><th scope="col">{t('sp.colDept')}</th><th scope="col">{t('sp.colGroup')}</th><th scope="col">{t('sp.colProgress')}</th><th scope="col">{t('sp.colDone')}</th><th scope="col">{t('sp.colStatus')}</th></tr></thead>
              <tbody>
                {d.students.map((r) => (
                  <tr key={r.id} data-testid={`sp-student-${r.id}`}>
                    <th scope="row" className="sp-co">{r.name}</th>
                    <td className="small">{r.roll || '-'}</td>
                    <td className="small">{r.branch || '-'}</td>
                    <td className="small">{r.group}</td>
                    <td><Progress value={r.pct} label={r.name} /></td>
                    <td className="small">{t('sp.doneOf', { n: r.done, of: r.total })}</td>
                    <td>{r.behind ? <span className="sp-tag" data-behind="true"><IcFlag size={14} />{t('sp.behind')}</span> : <span className="sp-tag">{t('sp.onTrack')}</span>}{r.overdue > 0 && <span className="xs muted sp-overdue">{t('sp.overdue', { n: r.overdue })}</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

/** Make or change a sprint. `filters`: the Dashboard's current group, batch and department; `options`: the
 * readiness answer's groups and batches. */
export function SprintForm({ t, base, filters = {}, options, rules, packs = [], pack: startPack = '', sprint, onDone, onCancel }) {
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const presets = rules?.companies || [];
  const [pack, setPack] = useState(sprint ? sprint.pack?.id || '' : startPack);
  const chosen = packs.find((x) => x.id === pack) || null;
  const known = sprint ? presets.includes(sprint.company) : true;
  const [pick, setPick] = useState(sprint ? (known ? sprint.company : OTHER) : presets[0] || OTHER);
  const [other, setOther] = useState(sprint && !known ? sprint.company : '');
  const [date, setDate] = useState(sprint?.driveDate || '');
  const [group, setGroup] = useState(sprint ? sprint.group || '' : filters.group || '');
  const [batch, setBatch] = useState(sprint ? (sprint.batch ? String(sprint.batch) : '') : filters.batch || '');
  const dept = sprint ? sprint.dept || '' : filters.dept || '';
  const company = chosen ? chosen.company : pick === OTHER ? other.trim() : pick;
  const [pv, setPv] = useState(null);
  useEffect(() => {
    if (company.length < 2 || !/^\d{4}-\d{2}-\d{2}$/.test(date)) { setPv(null); return undefined; }
    let live = true;
    http(`${base}/plan?company=${encodeURIComponent(company)}&driveDate=${date}${pack ? `&pack=${encodeURIComponent(pack)}` : ''}`).then((x) => live && setPv(x), (e) => live && setPv({ error: e.message }));
    return () => { live = false; };
  }, [base, company, date, pack]);
  const submit = async (e) => {
    e.preventDefault();
    const body = { company, driveDate: date, group: group || null, batch: batch ? Number(batch) : null, dept, ...(pack ? { pack } : {}) };
    const r = await run(() => http(sprint ? `${base}/${sprint.id}` : base, { method: sprint ? 'PUT' : 'POST', body }), null);
    if (r) { toast(sprint ? t('sp.saved') : t('sp.made', { n: r.assigned })); onDone(r); }
  };
  const groups = options?.groups || [];
  const batches = [...new Set([...(options?.batches || []).map(String), ...(batch ? [batch] : [])])];
  return (
    <form className="sp-form" onSubmit={submit} data-testid="sp-form">
      {packs.length > 0 && (
        <label className="field"><span className="label">{t('sp.pack')}</span>
          <select className="input" value={pack} onChange={(e) => setPack(e.target.value)} data-testid="sp-pack">
            <option value="">{t('sp.noPack')}</option>
            {packs.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
          </select>
        </label>
      )}
      {chosen ? <span className="small muted" data-testid="sp-pack-company">{t('sp.packCompany', { company: chosen.company })}</span> : (
        <label className="field"><span className="label">{t('sp.company')}</span>
          <select className="input" value={pick} onChange={(e) => setPick(e.target.value)} data-testid="sp-company">
            {presets.map((c) => <option key={c} value={c}>{c}</option>)}
            <option value={OTHER}>{t('sp.other')}</option>
          </select>
        </label>
      )}
      {!chosen && pick === OTHER && <label className="field"><span className="label">{t('sp.otherName')}</span><input className="input" value={other} maxLength={60} onChange={(e) => setOther(e.target.value)} data-testid="sp-other" required /></label>}
      <label className="field"><span className="label">{t('sp.driveDate')}</span><input className="input" type="date" value={date} onChange={(e) => setDate(e.target.value)} data-testid="sp-date" required /></label>
      <label className="field"><span className="label">{t('sp.group')}</span>
        <select className="input" value={group} onChange={(e) => setGroup(e.target.value)} data-testid="sp-group">
          <option value="">{t('sp.allGroups')}</option>
          {groups.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
        </select>
      </label>
      <label className="field"><span className="label">{t('sp.batch')}</span>
        <select className="input" value={batch} onChange={(e) => setBatch(e.target.value)} data-testid="sp-batch">
          <option value="">{t('sp.allBatches')}</option>
          {batches.map((b) => <option key={b} value={b}>{b}</option>)}
        </select>
      </label>
      {dept && <span className="small muted sp-form-wide" data-testid="sp-dept">{t('sp.deptFrom', { dept })}</span>}
      <span className="small sp-form-wide" role="status" data-testid="sp-preview">
        {pv?.error ? <span className="error">{pv.error}</span> : pv?.plan ? <>{t('sp.preview', { n: pv.days, a: sprintDate(pv.start), b: sprintDate(pv.plan.days[pv.plan.days.length - 1].date) })} {t('sp.previewMock', { name: pv.mock.name })}</> : null}
      </span>
      <span className="row g8 sp-form-wide">
        <button type="submit" className="btn btn-signal" disabled={busy || company.length < 2 || !date} data-testid="sp-submit">{busy && <Spinner />}{sprint ? t('sp.save') : t('sp.create')}</button>
        <button type="button" className="btn btn-outline" onClick={onCancel}>{t('sp.cancel')}</button>
      </span>
    </form>
  );
}

function OpenSprint({ t, base, orgId, id, filters, options, packs, onBack, onChanged }) {
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const one = useApi(`${base}/${id}`);
  const [mode, setMode] = useState(null);
  if (one.error) return <div className="mcard mcard-bad" role="alert">{one.error.message}</div>;
  if (!one.data) return <div className="pld-loading" role="status"><Spinner /> Loading…</div>;
  const d = one.data;
  const remove = async () => {
    const ok = await run(() => http(`${base}/${id}`, { method: 'DELETE' }), t('sp.deleted'));
    if (ok !== undefined) { setMode(null); onChanged(); onBack(); }
  };
  if (mode === 'edit') return <SprintForm t={t} base={base} filters={filters} options={options} rules={d.rules} packs={packs} sprint={d} onDone={() => { setMode(null); one.reload(); onChanged(); }} onCancel={() => setMode(null)} />;
  return (
    <>
      <SprintDetail t={t} d={d} orgId={orgId} onBack={onBack} onEdit={() => setMode('edit')} onDelete={() => setMode('delete')} />
      {mode === 'delete' && (
        <Dialog title={t('sp.delete')} onClose={() => setMode(null)}>
          <div className="stack g12">
            <span className="small">{t('sp.confirmDelete', { company: d.company })}</span>
            <span className="row g8"><button type="button" className="btn btn-signal" disabled={busy} onClick={remove} data-testid="sp-confirm-delete">{busy && <Spinner />}{t('sp.delete')}</button><button type="button" className="btn btn-outline" onClick={() => setMode(null)}>{t('sp.cancel')}</button></span>
          </div>
        </Dialog>
      )}
    </>
  );
}

/** Company prep packs a college can give as a sprint (pure): each with "Assign this pack". `open`: shown open (the
 * Company prep packs page, D2); on the Dashboard it starts closed. */
export function PackPicks({ t, packs, onAssign, open = false }) {
  if (!packs?.length) return null;
  return (
    <details className="sp-packs" data-testid="sp-packs" open={open}>
      <summary className="small">{t('sp.packsTitle')}</summary>
      <span className="xs muted">{t('sp.packsSub')}</span>
      <ul className="sp-pack-list">
        {packs.map((x) => (
          <li key={x.id} className="row between g8" data-testid={`sp-pack-${x.id}`}>
            <span className="stack g2"><strong className="small">{x.name}</strong><span className="xs muted">{x.role}</span></span>
            <button type="button" className="btn btn-outline btn-sm" onClick={() => onAssign(x.id)} data-testid={`sp-assign-${x.id}`}>{t('sp.assignPack')}</button>
          </li>
        ))}
      </ul>
    </details>
  );
}

/** The sprint section from the list answer `d` (pure, for tests): header, new-sprint form, list or empty state. */
export function SprintsView({ d, t, orgId, open, form, onOpen, onNew, onAssign, packsOpen = false }) {
  return (
    <section className="mcard sp" aria-label={t('sp.title')} data-testid="sp">
      <header className="mcard-h sp-h">
        <span className="mcard-ic" aria-hidden="true"><IcCalendar /></span>
        <span className="mcard-ht"><strong className="mcard-title">{t('sp.title')}</strong><span className="mcard-sub">{t('sp.sub')}</span></span>
        {d.canManage && !open && !form && <button type="button" className="btn btn-signal btn-sm sp-new" onClick={onNew} data-testid="sp-new"><IcTarget size={16} />{t('sp.new')}</button>}
      </header>
      {form}
      {d.canManage && !open && !form && onAssign && <PackPicks t={t} packs={d.packs} onAssign={onAssign} open={packsOpen} />}
      {open || (d.sprints.length === 0 ? (
        <div className="sp-empty" data-testid="sp-empty"><IcUsers size={18} /><span className="small">{t('sp.none')} {d.canManage ? t('sp.noneManage') : t('sp.noneView')}</span></div>
      ) : <SprintList t={t} rows={d.sprints} orgId={orgId} onOpen={onOpen} behindAfter={d.rules?.behindAfter} />)}
    </section>
  );
}

/** The section on the Dashboard. base: /api/org/<id>; filters and options come from the readiness parts; links:
 * false hides the Drives page links (Nm7's console); packsOpen: the packs list starts open (Company prep packs page). */
export default function CollegeSprints({ base, filters, options, links = true, lang = 'en', packsOpen = false }) {
  const t = st(lang);
  const url = `${base}/sprints`;
  const list = useApi(url);
  const [open, setOpen] = useState(null);
  const [creating, setCreating] = useState(false);
  const [pack, setPack] = useState('');
  const m = links ? base.match(/^\/api\/org\/([^/]+)$/) : null;
  const orgId = m ? decodeURIComponent(m[1]) : null; // the Drives page link (the organization's own portal only)
  if (list.error) return list.error.status === 404 ? null : <div className="mcard mcard-bad" role="alert">{t('sp.loadError')} {list.error.message}</div>;
  if (!Array.isArray(list.data?.sprints)) return null;
  const packs = list.data.packs || [];
  const form = creating ? <SprintForm key={pack} t={t} base={url} filters={filters} options={options} rules={list.data.rules} packs={packs} pack={pack} onDone={(s) => { setCreating(false); list.reload(); setOpen(s.id); }} onCancel={() => setCreating(false)} /> : null;
  const detail = open ? <OpenSprint t={t} base={url} orgId={orgId} id={open} filters={filters} options={options} packs={packs} onBack={() => setOpen(null)} onChanged={list.reload} /> : null;
  return <SprintsView d={list.data} t={t} orgId={orgId} open={detail} form={form} onOpen={setOpen} onNew={() => { setPack(''); setCreating(true); }} onAssign={(id) => { setPack(id); setCreating(true); }} packsOpen={packsOpen} />;
}
