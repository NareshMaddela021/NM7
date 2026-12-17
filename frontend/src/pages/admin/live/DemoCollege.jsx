// Admin -> Demo college (Plan DEMO-READY, D3): the demo college for sales demos (backend app/orgs/demo.py and
// app/orgs/demo_story.py; status from GET /api/admin/demo-college). Reset (POST /api/admin/demo-org: deletes and
// rebuilds only the demo records, same data every time, in the audit log), "Open demo (college view)" and "Open demo
// (student view)" (POST /api/admin/views/demo: read-only, made-up people only, 2 hours, in the audit log; Back to
// Admin at the top comes back), and the 10-minute demo script page (/admin/demo-college/script).
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Dialog, useToast } from '../../../components/ui';
import { openDemo } from '../../../lib/adminViews';
import { Hero } from './SetupKit';
import { Loading, http, rupees, useAction, useApi, when } from './common';

const BAND = { ready: 'Placement ready', on_track: 'On track', building: 'Building up', starting: 'Getting started', no_data: 'Not enough data yet' };
const ORG = 'demo-engineering-college';

/** One student in the picker: "Name · CSE · 76 (Placement ready)". */
export function studentLabel(s) {
  const score = s.overall === null || s.overall === undefined ? BAND.no_data : `${s.overall} (${BAND[s.band] || s.band})`;
  return `${s.name} · ${s.dept} · ${score}${s.featured ? ' · featured in the script' : ''}`;
}

/** A college plan's price as Admin -> Organization plans has it now (never made up here). */
export function planPrice(p) {
  if (p.price === null || p.price === undefined) return 'Price set per college';
  if (!p.price) return 'Free';
  const per = p.periodMonths ? (p.periodMonths === 12 ? 'a year' : `${p.periodMonths} months`) : p.periodDays ? `${p.periodDays} days` : '';
  return `${rupees(p.price)}${per ? ` for ${per}` : ''} (plus GST)`;
}

/** The 10-minute walkthrough: minutes for each step, where it opens (college view, student view or a page). */
export const SCRIPT_STEPS = [
  { key: 'dashboard', minutes: 1, title: 'The college dashboard', view: 'college', to: `/org/${ORG}/dashboard`,
    say: 'Demo College has 30 students in two batches, CSE 2027 and ECE 2027. One screen shows who joined, who shares their resume and how ready the batch is for placements.' },
  { key: 'departments', minutes: 1.5, title: 'Readiness by department', view: 'college', to: `/org/${ORG}/dashboard`,
    say: 'Placement readiness has five parts: Aptitude, Coding, SQL, Resume and Interview. Filter by department: ECE sits a little behind CSE, and the 8-week trend shows both moving up.' },
  { key: 'atrisk', minutes: 1.5, title: 'At-risk students', view: 'college', to: `/org/${ORG}/dashboard`,
    say: 'The at-risk list says why each student is behind and what to do next. A coordinator can give a catch-up plan or a reminder in one click (the demo never sends one).' },
  { key: 'journey', minutes: 2.5, title: 'One student’s journey: course, practice, readiness', view: 'student',
    stops: [['The SQL course', '/me/courses/sql'], ['Practice and the activity squares', '/me/practice'], ['The college leaderboard', '/me/practice/leaderboard'], ['Placement readiness on Home', '/me']],
    say: 'Follow the featured student: 26 SQL lessons over 8 weeks, then steady practice, and readiness climbs from Building up to Placement ready. The college sees the same score.' },
  { key: 'testhall', minutes: 1, title: 'Test hall', view: 'college', to: `/org/${ORG}/test-hall`,
    say: 'A finished TCS NQT-style mock (Quantitative, Logical, Verbal and Coding from nm7’s own question banks): results, ranks, section scores and honesty flags, and an Excel export.' },
  { key: 'drive', minutes: 1, title: 'Hiring drive and offers', view: 'college', to: `/org/${ORG}/drives`,
    say: 'A made-up company runs a drive: eligible, opted in, shared, shortlisted, interviewed and offered. The offers land on the Offers page.' },
  { key: 'reports', minutes: 0.75, title: 'Reports', view: 'college', to: `/org/${ORG}/dashboard`,
    say: 'The readiness report as PDF or CSV, and the NAAC / NIRF numbers, made from the same data the dashboard shows.' },
  { key: 'price', minutes: 0.75, title: 'Price', view: null,
    say: 'Close with the college plans: start free with one batch, a Drive plan for one drive, or Campus for the whole year.' },
];

const minutesText = (m) => {
  const whole = Math.floor(m);
  const sec = Math.round((m - whole) * 60);
  return sec ? `${whole}:${String(sec).padStart(2, '0')}` : `${whole}:00`;
};

/** When each step starts, "0:00", "1:00", "2:30", … and the total in minutes. */
export function timeline(steps = SCRIPT_STEPS) {
  let at = 0;
  const starts = steps.map((s) => { const t = minutesText(at); at += s.minutes; return t; });
  return { starts, total: at };
}

/** The page's status and buttons (no data loading: the tests render this). */
export function DemoCollegeView({ d, busy, onReset, onOpen }) {
  const [pick, setPick] = useState(d.featuredId);
  const featured = d.students.find((s) => s.featured);
  return (
    <div className="stack g16" data-testid="demo-college">
      <section className="card stack g12" aria-labelledby="dc-h1">
        <h2 id="dc-h1" className="h3" style={{ margin: 0 }}>{d.name}</h2>
        {d.exists ? (
          <p className="small" style={{ margin: 0 }} data-testid="dc-status">{d.counts.students} made-up students in {d.counts.groups} batches (CSE 2027 and ECE 2027) · {d.test ? `${d.test.name}: ${d.counts.testTaken} took it` : 'no test'} · {d.drive ? `hiring drive with ${d.drive.company}` : 'no hiring drive'} · last reset {when(d.resetAt)}</p>
        ) : <p className="small" style={{ margin: 0 }} data-testid="dc-status">Not made yet. Reset makes it (a few seconds), and opening a view makes it too.</p>}
        <p className="xs muted" style={{ margin: 0 }}>Every person, score and company in it is made up. It is marked Demo and left out of every real number and report, nobody in it can sign in, and nothing is ever emailed to it. The views below are read-only, last up to 2 hours, and each opening is in the audit log. Back to Admin at the top of the page comes back here.</p>
        <div className="row g8" style={{ flexWrap: 'wrap' }}>
          <button type="button" className="btn btn-signal" style={{ minHeight: 44 }} disabled={busy} onClick={() => onOpen('college')} data-testid="dc-open-college">Open demo (college view)</button>
          <button type="button" className="btn btn-outline" style={{ minHeight: 44 }} disabled={busy} onClick={onReset} data-testid="dc-reset">Reset demo data</button>
          <Link className="btn btn-outline" style={{ minHeight: 44, display: 'inline-flex', alignItems: 'center' }} to="/admin/demo-college/script" data-testid="dc-script-link">Demo script (10 minutes)</Link>
        </div>
      </section>
      <section className="card stack g12" aria-labelledby="dc-h2">
        <h2 id="dc-h2" className="h3" style={{ margin: 0 }}>Open demo (student view)</h2>
        <p className="small" style={{ margin: 0 }}>See the student side as one of the demo college’s students: Home, courses, practice, readiness, the leaderboard, the hiring drive. {featured ? `${featured.name} is the student the demo script follows.` : ''}</p>
        {d.students.length > 0 && (
          <div className="field" style={{ maxWidth: '100%' }}>
            <label className="label" htmlFor="dc-student">Student</label>
            <select id="dc-student" className="input" style={{ width: '100%', maxWidth: 520 }} value={pick} onChange={(e) => setPick(e.target.value)} data-testid="dc-student">
              {d.students.map((s) => <option key={s.id} value={s.id}>{studentLabel(s)}</option>)}
            </select>
          </div>
        )}
        <div><button type="button" className="btn btn-signal" style={{ minHeight: 44 }} disabled={busy} onClick={() => onOpen('student', d.students.length ? pick : undefined)} data-testid="dc-open-student">Open demo (student view)</button></div>
      </section>
    </div>
  );
}

export function LiveDemoCollege() {
  const st = useApi('/api/admin/demo-college');
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const [ask, setAsk] = useState(false);
  const open = (view, userId) => run(async () => { await openDemo(view, userId); });
  const reset = () => run(async () => { await http('/api/admin/demo-org', { method: 'POST' }); setAsk(false); st.reload(); }, 'Demo data reset');
  return (
    <div className="stack g16">
      <Hero icon="D" title="Demo college" sub="A made-up college for sales demos: 30 students, practice, readiness, a finished Test hall mock, a hiring drive and the leaderboard." />
      <Loading st={st}>{(d) => <DemoCollegeView d={d} busy={busy} onReset={() => setAsk(true)} onOpen={open} />}</Loading>
      {ask && (
        <Dialog title="Reset demo data" showTitle onClose={() => setAsk(false)}>
          <p className="small" style={{ margin: 0 }}>This deletes the demo college’s data and makes it again, the same as at the start. Only demo records are touched. Anyone viewing the demo sees the fresh data on their next click.</p>
          <div className="row g8" style={{ justifyContent: 'flex-end', flexWrap: 'wrap' }}>
            <button type="button" className="btn btn-outline" disabled={busy} onClick={() => setAsk(false)}>Cancel</button>
            <button type="button" className="btn btn-signal" disabled={busy} onClick={reset} data-testid="dc-reset-yes">{busy ? 'Resetting…' : 'Reset'}</button>
          </div>
        </Dialog>
      )}
    </div>
  );
}

/** The demo script (no data loading: the tests render this). onOpen(view, userId, to) opens a view at a page. */
export function DemoScriptView({ d, busy, onOpen }) {
  const { starts, total } = timeline();
  const featured = d.students.find((s) => s.featured);
  return (
    <div className="stack g16" data-testid="demo-script">
      <section className="card stack g8">
        <p className="small" style={{ margin: 0 }}>{total} minutes, for Naresh. Before you start: <Link to="/admin/demo-college">Reset demo data</Link> so the dates are fresh. Each step opens the demo read-only in this tab; use Back to Admin at the top to come back here for the next step.</p>
        {!d.exists && <p className="small" style={{ margin: 0 }} data-testid="ds-missing">The demo college isn’t made yet: the first Open makes it (a few seconds).</p>}
      </section>
      <ol className="stack g12" style={{ listStyle: 'none', margin: 0, padding: 0 }}>
        {SCRIPT_STEPS.map((s, i) => (
          <li key={s.key} className="card stack g8" data-testid={`ds-step-${s.key}`}>
            <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'baseline' }}>
              <span className="mchip mchip-neutral">{starts[i]}</span>
              <h2 className="h3" style={{ margin: 0, overflowWrap: 'anywhere' }}>{i + 1}. {s.title}</h2>
              <span className="xs muted">{minutesText(s.minutes)} min</span>
            </div>
            <p className="small" style={{ margin: 0 }}>{s.key === 'journey' && featured ? `${featured.name}: ` : ''}{s.say}</p>
            {s.view === 'college' && <div><button type="button" className="btn btn-outline" style={{ minHeight: 44 }} disabled={busy} onClick={() => onOpen('college', undefined, s.to)}>Open in college view</button></div>}
            {s.stops && (
              <div className="row g8" style={{ flexWrap: 'wrap' }}>
                {s.stops.map(([label, to]) => <button key={to} type="button" className="btn btn-outline" style={{ minHeight: 44 }} disabled={busy} onClick={() => onOpen('student', d.featuredId, to)}>{label}</button>)}
              </div>
            )}
            {s.key === 'price' && (
              <div className="stack g8" data-testid="ds-plans">
                <ul className="small" style={{ margin: 0, paddingLeft: 18 }}>
                  {d.plans.map((p) => <li key={p.id}><strong>{p.name}</strong>: {planPrice(p)}{p.blurb ? ` · ${p.blurb}` : ''}</li>)}
                </ul>
                <span className="xs muted">From Admin, <Link to="/admin/plans">Organization plans</Link>. The public plans table is on <a href="/for-orgs">For colleges</a>.</span>
              </div>
            )}
          </li>
        ))}
      </ol>
    </div>
  );
}

export function LiveDemoScript() {
  const st = useApi('/api/admin/demo-college');
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const open = (view, userId, to) => run(async () => { await openDemo(view, userId, to); });
  return (
    <div className="stack g16">
      <Hero icon="D" title="Demo script" sub="A 10-minute walkthrough of the demo college: dashboard, readiness by department, at-risk students, one student’s journey, Test hall, reports and price." />
      <Loading st={st}>{(d) => <DemoScriptView d={d} busy={busy} onOpen={open} />}</Loading>
    </div>
  );
}
