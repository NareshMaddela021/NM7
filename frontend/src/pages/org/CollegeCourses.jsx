// nm7 Courses for colleges (PR L4), a section of Org > Student practice (its own chunk, loaded with the page): per
// course, how the students in the view are doing (started, average % complete, the 6-step lessons' Quiz average,
// Assignments submitted and passed, the course exam's pass rate), with the Dashboard's group / batch / department
// filters; then the courses the college assigned with a deadline (and, if it chose, chapters opening week by week),
// each with its students, who is behind and by how much. Owners and coordinators assign, change and remove.
// The server (/api/org/<id>/courses, app/college/course_assign.py) decides who may look and change, shows only
// students who agreed to share with the college and, for a department coordinator, only their departments; this file
// only draws what it sends. Layout follows the other college sections (mcard, mtable tables that become cards on a
// phone, the Student practice filters); the approved mock-up was not available as a file.
import { useState } from 'react';
import { Dialog, Spinner, useToast } from '../../components/ui';
import { IcCap, IcFlag, IcTarget, IcUsers } from '../../components/icons';
import { http, useAction, useApi } from '../admin/live/common';
import { ccDate, ct } from './collegeCourseStrings';
import '../../styles/college-courses.css';

const pctText = (v) => (v == null ? '-' : `${v}%`);

/** The query string of the filters (empty values left out). */
export function coursesQuery({ group = '', batch = '', dept = '' } = {}) {
  const p = new URLSearchParams();
  if (group) p.set('group', group);
  if (batch) p.set('batch', String(batch));
  if (dept) p.set('dept', dept);
  return p.toString();
}

/** Who an assignment goes to, in words: "B.Tech 2026 · Batch 2026 · CSE". */
export function audienceText(t, a) {
  const parts = [a.group ? a.groups.join(', ') : t('cc.allGroups')];
  if (a.batch) parts.push(`${t('cc.batch')} ${a.batch}`);
  if (a.dept) parts.push(a.dept);
  return parts.join(' · ');
}

export function statusText(t, a) {
  if (a.status === 'upcoming') return t('cc.st.upcoming', { date: ccDate(a.start) });
  return t(`cc.st.${a.status}`);
}

function Bar({ value, label }) {
  const v = Math.max(0, Math.min(100, value || 0));
  return (
    <span className="cc-prog">
      <span className="cc-bar" role="progressbar" aria-valuenow={v} aria-valuemin={0} aria-valuemax={100} aria-label={label}><span style={{ width: `${v}%` }} /></span>
      <strong className="small">{pctText(value)}</strong>
    </span>
  );
}

/** The filters (controlled). */
export function CourseFilters({ t, f, set, options }) {
  const groups = options?.groups || [];
  return (
    <div className="sp-filters" role="group" aria-label={t('cc.title')}>
      {groups.length > 1 && <label className="field"><span className="label">{t('cc.group')}</span><select className="input" value={f.group} onChange={(e) => set({ group: e.target.value })} data-testid="cc-group"><option value="">{t('cc.allGroups')}</option>{groups.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}</select></label>}
      {options?.batches?.length > 0 && <label className="field"><span className="label">{t('cc.batch')}</span><select className="input" value={f.batch} onChange={(e) => set({ batch: e.target.value })} data-testid="cc-batch"><option value="">{t('cc.allBatches')}</option>{options.batches.map((b) => <option key={b} value={b}>{b}</option>)}</select></label>}
      {options?.departments?.length > 0 && <label className="field"><span className="label">{t('cc.dept')}</span><select className="input" value={f.dept} onChange={(e) => set({ dept: e.target.value })} data-testid="cc-dept"><option value="">{t('cc.allDepts')}</option>{options.departments.map((d) => <option key={d} value={d}>{d}</option>)}</select></label>}
    </div>
  );
}

/** Per course: the batch's numbers (pure). Courses nobody in the view has started yet are folded away. */
export function CourseTable({ t, courses }) {
  const rows = (courses || []).filter((c) => c.started > 0 || c.examTook > 0);
  if (!rows.length) return <span className="small muted" data-testid="cc-no-courses">{t('cc.none')}</span>;
  return (
    <div className="table-wrap mtable-wrap cc-wrap" tabIndex={0} role="region" aria-label={t('cc.title')}>
      <table className="table mtable cc-table" data-testid="cc-courses">
        <thead><tr><th scope="col">{t('cc.colCourse')}</th><th scope="col">{t('cc.colStarted')}</th><th scope="col">{t('cc.colComplete')}</th><th scope="col">{t('cc.colQuiz')}</th><th scope="col">{t('cc.colAssign')}</th><th scope="col">{t('cc.colExam')}</th></tr></thead>
        <tbody>
          {rows.map((c) => (
            <tr key={c.course} data-testid={`cc-course-${c.course}`}>
              <th scope="row" className="small"><strong>{c.name}</strong></th>
              <td className="small" data-label={t('cc.colStarted')}>{t('cc.startedOf', { n: c.started, of: c.students })}</td>
              <td data-label={t('cc.colComplete')}><Bar value={c.avgPct} label={`${c.name} ${t('cc.colComplete')}`} /></td>
              <td className="small" data-label={t('cc.colQuiz')}>{pctText(c.quizAvg)}</td>
              <td className="small" data-label={t('cc.colAssign')}>{c.assignmentsSubmitted}{c.assignmentsSubmitted > 0 && <span className="xs muted"> · {t('cc.passedOf', { n: c.assignmentsPassed })}</span>}</td>
              <td className="small" data-label={t('cc.colExam')} data-testid={`cc-exam-${c.course}`}>{c.examTook ? <>{pctText(c.examPassRate)}<span className="xs muted"> · {t('cc.examOf', { n: c.examPassed, of: c.examTook })}</span></> : <span className="muted">{t('cc.noExam')}</span>}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** The assigned courses (pure). onOpen(id). */
export function AssignList({ t, rows, onOpen }) {
  return (
    <div className="table-wrap mtable-wrap cc-wrap" tabIndex={0} role="region" aria-label={t('cc.assigned')}>
      <table className="table mtable cc-table" data-testid="cc-assigned">
        <thead><tr><th scope="col">{t('cc.colWho')}</th><th scope="col">{t('cc.colAssigned')}</th><th scope="col">{t('cc.colProgress')}</th><th scope="col">{t('cc.colBehind')}</th></tr></thead>
        <tbody>
          {rows.map((a) => (
            <tr key={a.id} data-testid={`cc-row-${a.id}`}>
              <th scope="row" className="cc-who">
                <button type="button" className="link-btn cc-pick" onClick={() => onOpen(a.id)} aria-label={t('cc.open', { course: a.name })}>{a.name}</button>
                <span className="xs muted">{t('cc.due', { date: ccDate(a.deadline) })} · {statusText(t, a)}</span>
                <span className="xs muted">{audienceText(t, a)}</span>
                {a.weekly && <span className="xs muted">{t('cc.weeklyOn', { date: ccDate(a.weekly.opens) })}</span>}
              </th>
              <td className="small" data-label={t('cc.colAssigned')}>{a.assigned}</td>
              <td data-label={t('cc.colProgress')}><Bar value={a.avgPct} label={`${a.name} ${t('cc.colProgress')}`} /></td>
              <td className="small" data-label={t('cc.colBehind')} data-testid={`cc-behind-${a.id}`}><span className={a.behind ? 'cc-behind-n' : ''}>{a.behind}</span></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** One assignment: numbers, chapter dates and the students, behind first (pure). */
export function AssignDetail({ t, d, onBack, onEdit, onDelete }) {
  return (
    <div className="stack g12" data-testid="cc-detail">
      <span className="row between g8 cc-detail-h">
        <button type="button" className="link-btn small" onClick={onBack} data-testid="cc-back">{t('cc.back')}</button>
        {d.canManage && (
          <span className="row g8">
            <button type="button" className="btn btn-outline btn-sm" onClick={onEdit} data-testid="cc-edit">{t('cc.edit')}</button>
            <button type="button" className="btn btn-outline btn-sm" onClick={onDelete} data-testid="cc-delete">{t('cc.delete')}</button>
          </span>
        )}
      </span>
      <span className="stack g4">
        <strong>{d.name}</strong>
        <span className="small muted">{t('cc.due', { date: ccDate(d.deadline) })} · {statusText(t, d)} · {audienceText(t, d)}</span>
      </span>
      <div className="og-tiles cc-tiles">
        <div className="og-tile"><span className="og-tile-l">{t('cc.colAssigned')}</span><strong className="og-tile-v" data-testid="cc-d-assigned">{d.assigned}</strong></div>
        <div className="og-tile"><span className="og-tile-l">{t('cc.colProgress')}</span><strong className="og-tile-v">{pctText(d.avgPct)}</strong></div>
        <div className="og-tile"><span className="og-tile-l">{t('cc.colBehind')}</span><strong className="og-tile-v" data-testid="cc-d-behind">{d.behind}</strong></div>
        <div className="og-tile"><span className="og-tile-l">{t('cc.colQuiz')}</span><strong className="og-tile-v">{pctText(d.stats?.quizAvg)}</strong></div>
        <div className="og-tile"><span className="og-tile-l">{t('cc.colExam')}</span><strong className="og-tile-v">{d.stats?.examTook ? pctText(d.stats.examPassRate) : '-'}</strong></div>
      </div>
      {d.unlock && (
        <details className="small" data-testid="cc-unlock">
          <summary>{t('cc.unlockList')}</summary>
          <ul className="cc-dates">{Object.entries(d.unlock).sort((a, b) => Number(a[0]) - Number(b[0])).map(([n, day]) => <li key={n} className="xs">{t('cc.chapterOn', { n, date: ccDate(day) })}</li>)}</ul>
        </details>
      )}
      {d.students.length === 0 ? <span className="small muted" data-testid="cc-no-students">{t('cc.noStudents')}</span> : (
        <div className="table-wrap mtable-wrap cc-wrap" tabIndex={0} role="region" aria-label={t('cc.colName')}>
          <table className="table mtable cc-table" data-testid="cc-students">
            <thead><tr><th scope="col">{t('cc.colName')}</th><th scope="col">{t('cc.colDone')}</th><th scope="col">{t('cc.colExpected')}</th><th scope="col">{t('cc.colQuiz')}</th><th scope="col">{t('cc.colStatus')}</th></tr></thead>
            <tbody>
              {d.students.map((s) => (
                <tr key={s.id} data-testid={`cc-student-${s.id}`}>
                  <th scope="row" className="cc-who"><span className="small">{s.name || '-'}</span><span className="xs muted">{[s.roll, s.branch, s.group].filter(Boolean).join(' · ')}</span></th>
                  <td data-label={t('cc.colDone')}><span className="stack g2"><Bar value={s.pct} label={s.name} /><span className="xs muted">{t('cc.doneOf', { n: s.done, of: s.total })}</span></span></td>
                  <td className="small" data-label={t('cc.colExpected')}>{s.expected}</td>
                  <td className="small" data-label={t('cc.colQuiz')}>{pctText(s.quizAvg)}</td>
                  <td data-label={t('cc.colStatus')}>{s.finished ? <span className="mchip mchip-ok">{t('cc.finished')}</span> : s.behind ? <span className="mchip mchip-bad cc-tag" data-behind="true"><IcFlag size={14} />{t('cc.behind')}</span> : <span className="mchip mchip-neutral">{t('cc.onTrack')}</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

/** Assign or change. filters: the section's current group / batch / department; catalog: the courses. */
export function AssignForm({ t, base, catalog, options, filters = {}, a, rules, today, onDone, onCancel }) {
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const [course, setCourse] = useState(a?.course || catalog?.[0]?.id || 'sql');
  const [deadline, setDeadline] = useState(a?.deadline || '');
  const [group, setGroup] = useState(a ? a.group || '' : filters.group || '');
  const [batch, setBatch] = useState(a ? (a.batch ? String(a.batch) : '') : filters.batch || '');
  const dept = a ? a.dept || '' : filters.dept || '';
  const [weekly, setWeekly] = useState(!!a?.weekly);
  const [opens, setOpens] = useState(a?.weekly?.opens || today || '');
  const [perWeek, setPerWeek] = useState(String(a?.weekly?.perWeek || 1));
  const submit = async (e) => {
    e.preventDefault();
    const body = { course, deadline, group: group || null, batch: batch ? Number(batch) : null, dept, weekly: weekly ? { opens, perWeek: Number(perWeek) } : null };
    const r = await run(() => http(a ? `${base}/assignments/${a.id}` : `${base}/assignments`, { method: a ? 'PUT' : 'POST', body }), null);
    if (r) { toast(a ? t('cc.saved') : t('cc.made', { n: r.assigned })); onDone(r); }
  };
  const groups = options?.groups || [];
  const batches = [...new Set([...(options?.batches || []).map(String), ...(batch ? [batch] : [])])];
  return (
    <form className="cc-form" onSubmit={submit} data-testid="cc-form">
      <label className="field"><span className="label">{t('cc.course')}</span>
        <select className="input" value={course} onChange={(e) => setCourse(e.target.value)} data-testid="cc-course">{(catalog || []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
      </label>
      <label className="field"><span className="label">{t('cc.deadline')}</span><input className="input" type="date" value={deadline} min={today} onChange={(e) => setDeadline(e.target.value)} data-testid="cc-deadline" required /></label>
      <label className="field"><span className="label">{t('cc.group')}</span>
        <select className="input" value={group} onChange={(e) => setGroup(e.target.value)} data-testid="cc-f-group"><option value="">{t('cc.allGroups')}</option>{groups.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}</select>
      </label>
      <label className="field"><span className="label">{t('cc.batch')}</span>
        <select className="input" value={batch} onChange={(e) => setBatch(e.target.value)} data-testid="cc-f-batch"><option value="">{t('cc.allBatches')}</option>{batches.map((b) => <option key={b} value={b}>{b}</option>)}</select>
      </label>
      {dept && <span className="small muted cc-form-wide" data-testid="cc-f-dept">{t('cc.deptFrom', { dept })}</span>}
      <label className="row g8 small cc-form-wide cc-check"><input type="checkbox" checked={weekly} onChange={(e) => setWeekly(e.target.checked)} data-testid="cc-weekly" />{t('cc.weekly')}</label>
      {weekly && (
        <>
          <label className="field"><span className="label">{t('cc.opens')}</span><input className="input" type="date" value={opens} min={today} max={deadline || undefined} onChange={(e) => setOpens(e.target.value)} data-testid="cc-opens" required /></label>
          <label className="field"><span className="label">{t('cc.perWeek')}</span>
            <select className="input" value={perWeek} onChange={(e) => setPerWeek(e.target.value)} data-testid="cc-per-week">{Array.from({ length: rules?.maxPerWeek || 5 }, (_, i) => String(i + 1)).map((n) => <option key={n} value={n}>{n}</option>)}</select>
          </label>
          <span className="xs muted cc-form-wide">{t('cc.weeklyHelp')}</span>
        </>
      )}
      <span className="row g8 cc-form-wide">
        <button type="submit" className="btn btn-signal" disabled={busy || !deadline} data-testid="cc-submit">{busy && <Spinner />}{a ? t('cc.save') : t('cc.assign')}</button>
        <button type="button" className="btn btn-outline" onClick={onCancel}>{t('cc.cancel')}</button>
      </span>
    </form>
  );
}

function OpenAssignment({ t, base, id, d0, filters, onBack, onChanged }) {
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const one = useApi(`${base}/assignments/${encodeURIComponent(id)}`);
  const [mode, setMode] = useState(null);
  if (one.error) return <div className="mcard mcard-bad" role="alert">{one.error.message}</div>;
  if (!one.data) return <div className="row g8 muted" role="status"><Spinner /> Loading…</div>;
  const d = one.data;
  const remove = async () => {
    const ok = await run(() => http(`${base}/assignments/${encodeURIComponent(id)}`, { method: 'DELETE' }), t('cc.deleted'));
    if (ok !== undefined) { setMode(null); onChanged(); onBack(); }
  };
  if (mode === 'edit') return <AssignForm t={t} base={base} catalog={d0.catalog} options={d0.options} filters={filters} a={d} rules={d0.rules} today={d0.today} onDone={() => { setMode(null); one.reload(); onChanged(); }} onCancel={() => setMode(null)} />;
  return (
    <>
      <AssignDetail t={t} d={d} onBack={onBack} onEdit={() => setMode('edit')} onDelete={() => setMode('delete')} />
      {mode === 'delete' && (
        <Dialog title={t('cc.delete')} onClose={() => setMode(null)}>
          <div className="stack g12">
            <span className="small">{t('cc.confirmDelete', { course: d.name })}</span>
            <span className="row g8"><button type="button" className="btn btn-signal" disabled={busy} onClick={remove} data-testid="cc-confirm-delete">{busy && <Spinner />}{t('cc.delete')}</button><button type="button" className="btn btn-outline" onClick={() => setMode(null)}>{t('cc.cancel')}</button></span>
          </div>
        </Dialog>
      )}
    </>
  );
}

/** The section from the overview answer `d` (pure, for tests). */
export function CollegeCoursesView({ t, d, f, setF, open, form, onOpen, onNew }) {
  return (
    <section className="mcard cc" aria-label={t('cc.title')} data-testid="cc">
      <header className="mcard-h">
        <span className="mcard-ic" aria-hidden="true"><IcCap /></span>
        <span className="mcard-ht"><strong className="mcard-title">{t('cc.title')}</strong><span className="mcard-sub">{t('cc.sub')}</span></span>
      </header>
      <CourseFilters t={t} f={f} set={setF} options={d.options} />
      <span className="xs muted" data-testid="cc-count">{t('cc.students', { n: d.students })}</span>
      <CourseTable t={t} courses={d.courses} />
      <div className="stack g8 cc-assigned">
        <span className="row between g8 cc-assigned-h">
          <span className="stack g2"><strong className="small">{t('cc.assigned')}</strong><span className="xs muted">{t('cc.assignedSub')}</span></span>
          {d.canManage && !open && !form && <button type="button" className="btn btn-signal btn-sm" onClick={onNew} data-testid="cc-new"><IcTarget size={16} />{t('cc.new')}</button>}
        </span>
        {form}
        {open || (d.assignments.length === 0
          ? <div className="cc-empty" data-testid="cc-empty"><IcUsers size={18} /><span className="small">{t('cc.noneAssigned')}</span></div>
          : <AssignList t={t} rows={d.assignments} onOpen={onOpen} />)}
      </div>
    </section>
  );
}

/** The section on Student practice. orgId: the organization. Hidden when the server says it is not for this viewer. */
export default function CollegeCourses({ orgId, lang = 'en' }) {
  const t = ct(lang);
  const base = `/api/org/${encodeURIComponent(orgId)}/courses`;
  const [f, setFilters] = useState({ group: '', batch: '', dept: '' });
  const q = coursesQuery(f);
  const list = useApi(`${base}${q ? `?${q}` : ''}`);
  const [last, setLast] = useState(null);
  const [open, setOpen] = useState(null);
  const [creating, setCreating] = useState(false);
  if (list.data && list.data !== last) setLast(list.data); // keep the section on screen while a filter reloads
  const d = list.data || last;
  if (list.error) return list.error.status === 404 || list.error.status === 403 ? null : <div className="mcard mcard-bad" role="alert">{t('cc.loadError')} {list.error.message}</div>;
  if (!d || !Array.isArray(d.courses) || !Array.isArray(d.assignments)) return null; // nothing usable (an older server): no section
  const setF = (patch) => { setFilters((x) => ({ ...x, ...patch })); setOpen(null); };
  const form = creating ? <AssignForm t={t} base={base} catalog={d.catalog} options={d.options} filters={f} rules={d.rules} today={d.today} onDone={(r) => { setCreating(false); list.reload(); setOpen(r.id); }} onCancel={() => setCreating(false)} /> : null;
  const detail = open ? <OpenAssignment t={t} base={base} id={open} d0={d} filters={f} onBack={() => setOpen(null)} onChanged={list.reload} /> : null;
  return <CollegeCoursesView t={t} d={d} f={f} setF={setF} open={detail} form={form} onOpen={setOpen} onNew={() => setCreating(true)} />;
}
