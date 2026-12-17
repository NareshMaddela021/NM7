// Org > Student practice (PR E, the practiceInsights feature, Campus plan): how the college's students practise on
// Nm7. The overview (joined, active this week, total points, placement-ready at a 60%+ mock average, quiet for 14+
// days), the combined college activity grid, the batch's weakest topics, the mock averages per company test, and
// the students table (points, streak, last active, mock average, strongest and weakest topic) with filters, paging
// and a CSV download. The server (app/college/practice.py) decides everything: who may look (coordinators of this
// college, only with the feature on), who is shown (consenting members only) and what (practice data only: never
// resumes, applications or email addresses). Opening the page and every CSV download go to the Activity log.
// nm7 Courses (K3, DSA in D3, web in W3, Aptitude in A3): course progress per student (lessons finished, in the table) and the batch's hardest lessons (the
// most Try it runs before the right one; a lesson needs 3 students), from the same consenting members only.
// PR L4: the Courses section (CollegeCourses.jsx, its own chunk): per course the batch's progress, quiz average,
// assignments submitted and exam pass rate, and courses assigned with a deadline (chapters week by week).
// Layout follows the other college pages (Placement dashboard tiles, cards and tables); the approved mock-ups were
// not available as files.
import { Suspense, lazy, useEffect, useState } from 'react';
import { useToast } from '../../components/ui';
import ActivityGrid from '../../components/ActivityGrid';
import { API_BASE } from '../../services/http';
import { Loading, useAction, useApi } from '../admin/live/common';
import { Empty, MeCard } from '../me/kit';
import { longDay } from '../../lib/points';
import { lessonInfo } from '../../lib/lessons';
import { savePdf } from '../builder/resumePdf';
import '../../styles/me-kit.css';
import '../../styles/org-practice.css';
import CollegeContests from './CollegeContests';

const CollegeCourses = lazy(() => import('./CollegeCourses')); // PR L4: course numbers per batch, assign a course
import { IcCap, IcChart, IcDownload, IcLock, IcSearch, IcTarget, IcTrend, IcUsers } from '../../components/icons';

const COURSE_NAME = { sql: 'SQL', dsa: 'DSA', excel: 'Excel', web: 'Web', aptitude: 'Aptitude', ai: 'AI', git: 'Git' }; // the hardest lessons' course, before the lesson number

export const PRIVACY_LINE = 'Practice data only: points, streaks, topics, course lessons and mock test scores of students who agreed to share with your college. Never resumes, applications, email addresses, code or answers. Views and downloads are written to the Activity log.';

export const STATUS_OPTIONS = [['all', 'All students'], ['active', 'Active this week'], ['ready', 'Placement-ready'], ['quiet', 'Quiet for 14+ days']];
export const SORT_OPTIONS = [['points', 'Points'], ['week', 'Points this week'], ['streak', 'Streak'], ['lastActive', 'Last active'], ['mockAvg', 'Mock average'], ['name', 'Name']];
export const PAGE_SIZE = 25;

/** Whether this organization's coordinators get the page (the server checks it again on every request): Student
 *  practice (practiceInsights) and / or its College contests section (collegeContests, C4). */
export function showsPractice(home) {
  const f = home?.features || {};
  return !!(f.practiceInsights || f.collegeContests) && ['college', 'institute'].includes(home?.type) && home?.role !== 'viewer';
}

/** The query string for the table and the CSV (empty values left out). */
export function practiceQuery({ group = '', q = '', branch = '', status = 'all', sort = 'points', page, size } = {}) {
  const p = new URLSearchParams();
  if (group) p.set('group', group);
  if (q.trim()) p.set('q', q.trim());
  if (branch) p.set('branch', branch);
  if (status && status !== 'all') p.set('status', status);
  if (sort && sort !== 'points') p.set('sort', sort);
  if (page) p.set('page', String(page));
  if (size) p.set('size', String(size));
  return p.toString();
}

const pct = (v) => (v === null || v === undefined ? '—' : `${Math.round(v)}%`);
const num = (v) => Number(v || 0).toLocaleString('en-IN');

export function PrivacyLine() {
  return <p className="small sp-privacy" data-testid="sp-privacy"><IcLock size={14} /> {PRIVACY_LINE}</p>;
}

export function Overview({ o, rules }) {
  const ready = rules?.readyPct ?? 60;
  const quiet = rules?.quietDays ?? 14;
  const tiles = [
    ['Joined', num(o.joined), 'Students who agreed to share', 'joined'],
    ['Active this week', num(o.activeWeek), 'Practised since Monday', 'active'],
    ['Total points', num(o.totalPoints), 'All practice points', 'points'],
    ['Placement-ready', num(o.placementReady), `Mock average ${ready}% or more`, 'ready'],
    [`Quiet for ${quiet}+ days`, num(o.quiet), 'Includes never practised', 'quiet'],
  ];
  return (
    <div className="og-tiles sp-tiles" data-testid="sp-overview">
      {tiles.map(([l, v, s, k]) => (
        <div key={k} className="og-tile"><span className="og-tile-l">{l}</span><strong className="og-tile-v" data-testid={`sp-${k}`}>{v}</strong><span className="xs muted">{s}</span></div>
      ))}
    </div>
  );
}

export function WeakTopics({ topics }) {
  return (
    <MeCard title="Weakest topics" icon={<IcTarget />} sub="Right the first time, across the batch. A topic shows once 3 students have answered 10 questions in it." testid="sp-weak">
      {!topics.length ? <Empty compact shape="college" tint="college" title="Not enough answers yet.">Topics appear here as more students practise.</Empty> : (
        <ol className="sp-bars">
          {topics.map((t) => (
            <li key={t.key} className="sp-bar">
              <span className="small sp-bar-l">{t.label}</span>
              <span className="sp-bar-track" aria-hidden="true"><span className="sp-bar-fill" style={{ width: `${Math.max(2, t.pct)}%` }} /></span>
              <span className="small sp-bar-v">{t.pct}% <span className="xs muted">· {t.students} students</span></span>
            </li>
          ))}
        </ol>
      )}
    </MeCard>
  );
}

/** nm7 Courses: students in a course, average lessons finished, and the hardest lessons by name. */

export function CourseProgress({ c }) {
  if (!c) return null;
  return (
    <MeCard title="Course progress" icon={<IcCap />} sub="nm7 Courses: SQL, step by step, DSA, visually, Excel for data analysts, How the web works and APIs, Aptitude, visually, AI basics for everyone and Git and GitHub basics. The hardest lessons took the most Try it runs before the right answer; a lesson shows once 3 students finished it." testid="sp-courses">
      {!c.students ? <Empty compact shape="college" tint="college" title="No lessons finished yet.">Course progress shows here once students finish lessons.</Empty> : (
        <div className="stack g12">
          <span className="small" data-testid="sp-course-line">{num(c.students)} student{c.students === 1 ? '' : 's'} in a course · {c.avgLessons} lessons finished on average</span>
          {c.hardest?.length > 0 && (
            <ol className="sp-bars" data-testid="sp-hardest">
              {c.hardest.map((h) => {
                const course = String(h.lesson).split('-')[0]; // sql-3-3, dsa-13-2, excel-9-1 (E3) web-8-2 (W3), aptitude-8-3 (A3) or ai-5-4 (I2)
                const l = lessonInfo(course, h.lesson);
                return (
                  <li key={h.lesson} className="sp-bar">
                    <span className="small sp-bar-l">{l ? `${COURSE_NAME[course] || course} ${l.chapter}.${l.n} ${l.title}` : h.lesson}</span>
                    <span className="small sp-bar-v">{h.avgTries} runs <span className="xs muted">· {h.students} students</span></span>
                  </li>
                );
              })}
            </ol>
          )}
        </div>
      )}
    </MeCard>
  );
}

export function MockAverages({ mocks, readyPct = 60 }) {
  return (
    <MeCard title="Mock averages" icon={<IcTrend />} sub={`Each student’s latest score on each company test. Placement-ready is ${readyPct}% or more.`} testid="sp-mocks">
      {!mocks.length ? <Empty compact shape="college" tint="college" title="No mock tests yet.">Company mock tests show here once students finish them.</Empty> : (
        <div className="table-wrap mtable-wrap" tabIndex={0} role="region" aria-label="Mock averages"><table className="table mtable">
          <thead><tr><th>Company test</th><th>Students</th><th>Average</th><th>{readyPct}% or more</th></tr></thead>
          <tbody>{mocks.map((m) => <tr key={m.testId}><td className="small" data-label="Company test">{m.name}</td><td className="small" data-label="Students">{m.students}</td><td className="small" data-label="Average">{pct(m.average)}</td><td className="small" data-label={`${readyPct}% or more`}>{m.ready}</td></tr>)}</tbody>
        </table></div>
      )}
    </MeCard>
  );
}

/** The filters above the table (controlled). */
export function Filters({ f, set, branches, groups }) {
  return (
    <div className="sp-filters" role="group" aria-label="Filter students">
      <label className="field sp-search"><span className="label">Search</span><span className="sp-search-in"><IcSearch size={16} /><input className="input" type="search" placeholder="Name or roll number" value={f.q} maxLength={80} onChange={(e) => set({ q: e.target.value })} data-testid="sp-q" /></span></label>
      {groups.length > 1 && <label className="field"><span className="label">Group</span><select className="input" value={f.group} onChange={(e) => set({ group: e.target.value })} data-testid="sp-group"><option value="">All groups</option>{groups.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}</select></label>}
      {branches.length > 0 && <label className="field"><span className="label">Branch</span><select className="input" value={f.branch} onChange={(e) => set({ branch: e.target.value })} data-testid="sp-branch"><option value="">All branches</option>{branches.map((b) => <option key={b} value={b}>{b}</option>)}</select></label>}
      <label className="field"><span className="label">Show</span><select className="input" value={f.status} onChange={(e) => set({ status: e.target.value })} data-testid="sp-status">{STATUS_OPTIONS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></label>
      <label className="field"><span className="label">Sort by</span><select className="input" value={f.sort} onChange={(e) => set({ sort: e.target.value })} data-testid="sp-sort">{SORT_OPTIONS.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></label>
    </div>
  );
}

const topicText = (t) => (t ? `${t.label} (${t.pct}%)` : '—');

export function StudentsTable({ rows }) {
  if (!rows.length) return <div data-testid="sp-empty"><Empty compact shape="college" tint="college" title="No students match.">Try another filter.</Empty></div>;
  return (
    <div className="table-wrap mtable-wrap" tabIndex={0} role="region" aria-label="Students table: scroll sideways to see all columns"><table className="table mtable sp-table" data-testid="sp-table">
      <thead><tr><th>Name</th><th>Points</th><th>Streak</th><th>Last active</th><th>Mock avg</th><th>Strongest topic</th><th>Weakest topic</th><th>Lessons</th></tr></thead>
      <tbody>{rows.map((r) => (
        <tr key={r.id} data-testid="sp-row">
          <td className="small" data-label="Name"><span className="stack">{r.name || '—'}<span className="xs faint">{[r.roll, r.branch, r.group].filter(Boolean).join(' · ')}</span></span></td>
          <td className="small" data-label="Points">{num(r.points)}<span className="xs faint"> · {num(r.weekPoints)} this week</span></td>
          <td className="small" data-label="Streak">{r.streak ? `${r.streak} day${r.streak === 1 ? '' : 's'}` : '—'}</td>
          <td className="small" data-label="Last active">{r.lastActive ? longDay(r.lastActive) : 'Never'}{r.quiet && <span className="mchip mchip-neutral sp-chip">Quiet</span>}</td>
          <td className="small" data-label="Mock avg">{pct(r.mockAvg)}{r.ready && <span className="mchip mchip-ok sp-chip">Ready</span>}</td>
          <td className="small" data-label="Strongest topic">{topicText(r.strongest)}</td>
          <td className="small" data-label="Weakest topic">{topicText(r.weakest)}</td>
          <td className="small" data-label="Lessons">{r.lessons ? num(r.lessons) : '—'}</td>
        </tr>
      ))}</tbody>
    </table></div>
  );
}

export function Pager({ page, pages, total, onPage }) {
  if (pages <= 1) return <span className="xs muted" data-testid="sp-total">{total} student{total === 1 ? '' : 's'}</span>;
  return (
    <div className="row g8 sp-pager" data-testid="sp-pager">
      <button type="button" className="btn btn-outline og-btn-sm" disabled={page <= 1} onClick={() => onPage(page - 1)}>Previous</button>
      <span className="xs muted" data-testid="sp-total">Page {page} of {pages} · {total} students</span>
      <button type="button" className="btn btn-outline og-btn-sm" disabled={page >= pages} onClick={() => onPage(page + 1)}>Next</button>
    </div>
  );
}

/** The students card: filters, table, pager and the CSV button (state lives here; data comes from the server). */
export function Students({ base, groups, branches, toast, group, setGroup }) {
  const [f, setF] = useState({ q: '', branch: '', status: 'all', sort: 'points' });
  const [q, setQ] = useState('');
  const [page, setPage] = useState(1);
  const [busy, run] = useAction(toast);
  useEffect(() => { const t = setTimeout(() => setQ(f.q), 300); return () => clearTimeout(t); }, [f.q]);
  const filters = { ...f, q, group };
  const st = useApi(`${base}/students?${practiceQuery({ ...filters, page, size: PAGE_SIZE })}`);
  const set = (patch) => {
    if ('group' in patch) setGroup(patch.group);
    setF((x) => ({ ...x, ...Object.fromEntries(Object.entries(patch).filter(([k]) => k !== 'group')) }));
    setPage(1);
  };
  const csv = () => run(async () => {
    const res = await fetch(`${API_BASE}${base}/students.csv?${practiceQuery(filters)}`, { credentials: 'include' });
    if (!res.ok) throw new Error((await res.json().catch(() => null))?.error?.message || 'The CSV couldn’t be made.');
    const day = new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Kolkata' }); // the server's IST day
    await savePdf(await res.blob(), `student_practice_${day}.csv`);
  }, 'CSV downloaded');
  return (
    <MeCard title="Students" icon={<IcUsers />} sub="Practice only. Tap a filter to narrow the list; the CSV has the same filters." testid="sp-students"
      actions={<button type="button" className="btn btn-outline og-btn-sm" disabled={busy} onClick={csv} data-testid="sp-csv"><IcDownload size={16} /> Download CSV</button>}>
      <Filters f={{ ...f, group }} set={set} branches={branches} groups={groups} />
      <Loading st={st}>{(d) => (
        <div className="stack g12">
          <StudentsTable rows={d.rows} />
          <Pager page={d.page} pages={d.pages} total={d.total} onPage={setPage} />
        </div>
      )}</Loading>
    </MeCard>
  );
}

/** features: the organization's switches (missing: Student practice only, as before C4). */
export default function StudentPractice({ orgId, features }) {
  const toast = useToast();
  const insights = features ? !!features.practiceInsights : true;
  const contests = !!features?.collegeContests;
  const base = `/api/org/${encodeURIComponent(orgId)}/practice-insights`;
  const [group, setGroup] = useState('');
  const st = useApi(insights ? `${base}${group ? `?${practiceQuery({ group })}` : ''}` : null);
  return (
    <div className="stack g16 sp-page">
      {insights && (
        <div className="mcard mcard-accent sp-intro">
          <span className="mcard-ic" aria-hidden="true"><IcChart /></span>
          <span className="stack g4"><strong>How your students practise on Nm7</strong><PrivacyLine /></span>
        </div>
      )}
      {insights && <Loading st={st}>{(d) => (
        <>
          <Overview o={d.overview} rules={d.rules} />
          <MeCard title="College activity" icon={<IcChart />} sub="Every day of the last year. Darker means a bigger share of your students practised that day." testid="sp-grid">
            <ActivityGrid grid={d.grid} label="College practice activity in the last year" />
          </MeCard>
          <div className="sp-two">
            <WeakTopics topics={d.weakTopics} />
            <MockAverages mocks={d.mocks} readyPct={d.rules?.readyPct} />
          </div>
          <CourseProgress c={d.courses} />
          <Students base={base} groups={d.groups} branches={d.branches} toast={toast} group={group} setGroup={setGroup} />
        </>
      )}</Loading>}
      <Suspense fallback={null}><CollegeCourses orgId={orgId} /></Suspense>
      {contests && <CollegeContests orgId={orgId} toast={toast} />}
    </div>
  );
}
