// Admin -> Daily report: the whole business on one page, updated every day. Five plain lines and a "Needs attention"
// list at the top, then the job collector, site health, users and business, the vetting engine and Auto Apply (A7). Each number has
// its change vs yesterday and a tiny 30-day sparkline. ONE request loads it all (GET /api/admin/daily-report);
// "Refresh now" recomputes today on the server and answers with the same report. Numbers: docs/admin/daily-report.md.
import { Suspense, lazy, useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Spinner, useToast } from '../../../components/ui';
import { http, when } from './common';
import BackupTile from './BackupTile';
import { bandWord, change, dayShort, inr, msText, num, pct, reasonList, shortCommit, sourceRows, sparkPoints, trendWords } from './dailyReportText';
import '../../../styles/me-kit.css';
import '../../../styles/admin-daily.css';

// loaded with the report's own chunk's import map (not the main bundle's): shared with Admin -> Auto Apply
const REFRESH_MS = 150_000;
const sleep = (ms) => new Promise((r) => { setTimeout(r, ms); });
/** The report once today's snapshot is newer than `before` (checked every 10 s, for up to 2 minutes), else null. */
export async function waitForNewer(before, still, get = () => http('/api/admin/daily-report'), every = 10_000) {
  for (let i = 0; i < 12 && still(); i += 1) {
    await sleep(every);
    try {
      const d = await get();
      if ((d?.today?.at || 0) > before) return d;
    } catch { /* try again */ }
  }
  return null;
}

const AutoApplyNumbers = lazy(() => import('./AutoApplyNumbers'));
const SetupFunnel = lazy(() => import('./SetupFunnel')); // profile setup P4: users reaching each checklist step, per role
const PlanGoals = lazy(() => import('./PlanGoals')); // the plan's ten numbers, each with its definition
const TimeToHireNumbers = lazy(() => import('./TimeToHireNumbers')); // Vetting Trust T13 (internal: admins, demo left out)
const PageSpeedSection = lazy(() => import('./PageSpeedSection')); // weekly PageSpeed (mobile) + Search Console checks

function Sparkline({ series, fmt = num, label }) {
  const runs = sparkPoints(series, 120, 32);
  return (
    <svg className="dr-spark" viewBox="0 0 120 32" preserveAspectRatio="none" role="img" aria-label={`${label}. ${trendWords(series, fmt)}`}>
      <line x1="0" y1="31" x2="120" y2="31" className="dr-spark-base" />
      {runs.map((p) => (p.includes(' ') ? <polyline key={p} points={p} className="dr-spark-line" /> : <circle key={p} cx={p.split(',')[0]} cy={p.split(',')[1]} r="1.8" className="dr-spark-dot" />))}
    </svg>
  );
}

/** One number: today, up/down vs yesterday, a 30-day sparkline. `state` numbers have no history on backfilled days. */
function Tile({ m, k, label, fmt = num, lower = false, note, to, empty = 'No data yet' }) {
  const x = m[k] || { value: null, prev: null, series: [] };
  const c = change(x.value, x.prev, { lowerIsBetter: lower, fmt });
  return (
    <div className="dr-tile" data-testid={`dr-tile-${k}`}>
      <span className="dr-tile-l">{label}</span>
      <span className="dr-tile-v">{x.value == null ? <span className="dr-tile-none">{empty}</span> : fmt(x.value)}</span>
      <span className={`dr-delta dr-delta-${c.tone}`} data-dir={c.dir}>{c.text}</span>
      <Sparkline series={x.series} fmt={fmt} label={label} />
      {note && <span className="xs muted">{note}</span>}
      {to && <Link to={to} className="dr-tile-link small">Open</Link>}
    </div>
  );
}

function Bars({ title, rows, empty }) {
  const max = Math.max(1, ...rows.map((r) => r[1]));
  return (
    <div className="dr-bars stack g6">
      <h3 className="dr-h3">{title}</h3>
      {rows.length === 0 ? <span className="small muted">{empty}</span> : (
        <ul className="dr-bar-list">
          {rows.map(([name, n]) => (
            <li key={name} className="dr-bar-row">
              <span className="dr-bar-name">{name}</span>
              <span className="dr-bar-track" aria-hidden="true"><span className="dr-bar-fill" style={{ width: `${Math.round((100 * n) / max)}%` }} /></span>
              <span className="dr-bar-n">{num(n)}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function Section({ id, title, sub, right, children }) {
  return (
    <section className="dr-section stack g12" aria-labelledby={id}>
      <div className="dr-section-h">
        <div className="stack g4"><h2 id={id} className="dr-h2">{title}</h2>{sub && <span className="small muted">{sub}</span>}</div>
        {right}
      </div>
      {children}
    </section>
  );
}

function RunChip({ run }) {
  if (run.arrived && run.ok === false) return <span className="mchip mchip-bad" data-testid="dr-run">Failed · {when(run.at)}</span>;
  if (run.arrived) return <span className="mchip mchip-ok" data-testid="dr-run">Arrived · {when(run.at)}</span>;
  if (run.late) return <span className="mchip mchip-bad" data-testid="dr-run">No run by 7:00 AM · needs attention</span>;
  return <span className="mchip mchip-neutral" data-testid="dr-run">No run yet today</span>;
}

/** Is the collector's AI working? Today's summaries and API errors, Anthropic's last error, and "Test the AI now". */
function CollectorAi({ ai }) {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const [res, setRes] = useState(null);
  const a = ai || {};
  const test = async () => {
    setBusy(true);
    try {
      const out = await http('/api/admin/daily-report/ai-check', { method: 'POST' });
      setRes(out);
      toast(out.ok ? (out.summaryOk === false ? 'The AI answers, but the test summary failed a check' : 'The AI wrote a test summary: it works') : 'The AI test failed');
    } catch (e) {
      setRes({ ok: false, kind: 'request', error: e.message || 'The test could not run.' });
    } finally {
      setBusy(false);
    }
  };
  const bad = (a.errorsToday > 0 && !a.okToday) || a.paused;
  return (
    <div className="dr-tile" data-testid="dr-collector-ai">
      <span className="dr-tile-l">Collector AI</span>
      <span className="dr-tile-v">{a.okToday > 0 ? 'Working' : a.errorsToday > 0 ? 'Failing' : 'No calls yet today'}</span>
      <span className={`dr-delta dr-delta-${bad ? 'bad' : 'good'}`}>{num(a.okToday || 0)} written · {num(a.errorsToday || 0)} API errors today</span>
      {a.lastErrorKind && <span className="xs muted dr-wrap" data-testid="dr-ai-last-error">Last error {when(a.lastErrorAt)}: {a.lastErrorKind}{a.lastError ? ` — ${a.lastError}` : ''}</span>}
      <button type="button" className="btn btn-outline btn-sm" onClick={test} disabled={busy} aria-busy={busy} data-testid="dr-ai-test">{busy ? 'Testing…' : 'Test the AI now'}</button>
      {res && <span className={`small dr-wrap ${res.ok ? '' : 'dr-err'}`} role="status" data-testid="dr-ai-test-result">{res.ok ? (res.summaryOk === false ? `The key works (${res.model}), but the test summary failed the ${res.kind} check.` : `Works (${res.model}): a test summary was written.`) : `Failed: ${res.kind}${res.error ? ` — ${res.error}` : ''}`}</span>}
    </div>
  );
}

function RecentErrors({ rows }) {
  if (!rows || rows.length === 0) return null;
  return (
    <div className="dr-bars stack g6" data-testid="dr-recent-errors">
      <h3 className="dr-h3">Today's server errors (latest first)</h3>
      <ul className="dr-err-list">
        {rows.map((e) => (
          <li key={`${e.at}-${e.rid}`} className="small dr-wrap"><span className="dr-mono">{e.method} {e.path}</span> · {e.error}{e.message ? `: ${e.message}` : ''} · {when(e.at)}</li>
        ))}
      </ul>
    </div>
  );
}

/** Fresher / 0-2 year jobs each source (company careers site) added per day, last 7 days, busiest first. */
function FreshBySource({ fresh }) {
  const [todayOnly, setTodayOnly] = useState(false);
  if (!fresh) return null;
  const rows = sourceRows(fresh, { todayOnly });
  return (
    <div className="stack g6" data-testid="dr-fresh-sources">
      <div className="dr-section-h">
        <h3 className="dr-h3">Fresher and 0–2 year jobs added, by source (last 7 days)</h3>
        <label className="small"><input type="checkbox" checked={todayOnly} onChange={(e) => setTodayOnly(e.target.checked)} /> Only sources with jobs today</label>
      </div>
      {rows.length === 0 ? <span className="small muted">No fresher or 0–2 year jobs added in these days.</span> : (
        <div className="dr-table-wrap">
          <table className="dr-table small">
            <thead><tr><th scope="col">Source</th>{fresh.days.map((d) => <th key={d} scope="col">{dayShort(d)}</th>)}<th scope="col">7 days</th></tr></thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.source}><th scope="row">{r.source}</th>{r.days.map((n, i) => <td key={fresh.days[i]}>{num(n)}</td>)}<td><strong>{num(r.total)}</strong></td></tr>
              ))}
            </tbody>
            <tfoot><tr><th scope="row">All sources ({num(fresh.sources)})</th>{fresh.perDay.map((n, i) => <td key={fresh.days[i]}>{num(n)}</td>)}<td><strong>{num(fresh.perDay.reduce((a, b) => a + b, 0))}</strong></td></tr></tfoot>
          </table>
        </div>
      )}
      {fresh.sources > fresh.rows.length && <span className="xs muted">Showing the {num(fresh.rows.length)} busiest of {num(fresh.sources)} sources.</span>}
    </div>
  );
}

/** Company career sites (PR CJ): new jobs from the companies' own boards today, companies whose read failed, blocked ones. */
export function CareerSites({ cs }) {
  if (!cs) return null;
  return (
    <div className="stack g6" data-testid="dr-career-sites">
      <div className="dr-section-h"><h3 className="dr-h3">Company career sites</h3><Link to="/admin/integrations" className="small">Open Integrations</Link></div>
      {!cs.on && <span className="small muted">Off: nothing is read until Admin, Settings, Integrations has the company job boards switch on.</span>}
      <span className="small">{num(cs.newJobs)} new jobs today from {num(cs.read)} companies read ({num(cs.companies)} on the list). {num(cs.failed)} failed, {num(cs.blocked)} blocked.</span>
      {cs.failedList.length > 0 && <span className="xs">Failed today: {cs.failedList.map((x) => `${x.name} (${x.error})`).join(', ')}</span>}
      {cs.blockedList.length > 0 && <span className="xs">Blocked: {cs.blockedList.map((x) => `${x.name} (${x.why})`).join(', ')}</span>}
    </div>
  );
}

const MSTATE = { met: ['mchip-ok', 'Met'], miss: ['mchip-bad', 'Not met'], none: ['mchip-neutral', 'No data yet'] };
const LEVELS = ['L0', 'L1', 'L2', 'L3', 'L4'];

function Report({ d, toast }) {
  const m = d.metrics;
  const t = d.today || {};
  const col = t.collector || {};
  const vet = t.vetting || {};
  const payReady = t.payments ? t.payments.ready : null;
  const gh = d.health.github || { connected: false, runs: [] };
  const ai = t.ai || {};
  const aa = t.autoApply;
  return (
    <div className="stack g20">
      <div className="dr-top">
        <section className="glass dr-words stack g8" aria-labelledby="dr-words-h">
          <h2 id="dr-words-h" className="dr-h2">Today in plain words</h2>
          <ul className="dr-lines" data-testid="dr-summary">{d.summary.map((l) => <li key={l}>{l}</li>)}</ul>
          {d.shares && <p className="small dr-wrap" style={{ margin: 0 }} data-testid="dr-shares">{d.shares.text}</p>}
        </section>
        <section className="dr-attn stack g8" aria-labelledby="dr-attn-h" data-testid="dr-attention">
          <h2 id="dr-attn-h" className="dr-h2">Needs attention</h2>
          {d.attention.length === 0 ? <span className="small muted">Nothing needs attention today.</span> : (
            <ul className="dr-attn-list">
              {d.attention.map((a) => (
                <li key={a.key} className={`dr-attn-item dr-attn-${a.level}`} data-testid="dr-attn-item">
                  <span className={`mchip ${a.level === 'bad' ? 'mchip-bad' : 'mchip-warn'}`}>{a.level === 'bad' ? 'Urgent' : 'Check'}</span>
                  <span className="dr-attn-text">{a.text}</span>
                  {a.link && <Link to={a.link} className="small">Open</Link>}
                </li>
              ))}
            </ul>
          )}
          {vet.switchOn === false && <span className="xs muted">For information: the vetting switch is OFF (new skill checks are hidden from the public).</span>}
        </section>
      </div>

      <Section id="dr-pg-h" title="Plan goals" sub="The numbers the plan is judged by. Press ? for what each one counts. Demo and test accounts are never counted.">
        <Suspense fallback={<Spinner />}><PlanGoals p={t.planGoals} /></Suspense>
      </Section>

      <Section id="dr-col" title="Job collector" right={<RunChip run={d.collectorRun} />}
        sub={col.fromRuns ? 'From the collector’s run reports.' : 'From nm7.si’s own records (the collector hasn’t sent run reports today).'}>
        <div className="dr-tiles">
          <Tile m={m} k="colSent" label="Jobs sent" />
          <Tile m={m} k="colCreated" label="New jobs created" />
          <Tile m={m} k="colUpdated" label="Jobs updated" />
          <Tile m={m} k="colReview" label="Sent to review" lower />
          <Tile m={m} k="colRejected" label="Rejected" lower />
          <Tile m={m} k="colClosed" label="Closed (link check)" />
          <Tile m={m} k="liveJobs" label="Live jobs on nm7.si" />
          <Tile m={m} k="reviewQueue" label="Review queue" lower to="/admin/jobs?tab=collector" note={`Needs attention above ${d.limits.reviewQueue}.`} />
        </div>
        <div className="dr-grid2">
          <Bars title="Why jobs went to review" rows={reasonList(col.reviewReasons)} empty="No jobs went to review today." />
          <Bars title="Why jobs were rejected" rows={reasonList(col.rejectedReasons)} empty="No jobs rejected today." />
          <Bars title="New jobs by city" rows={(col.byCity || []).map((r) => [r.name, r.n])} empty="No new jobs today." />
          <Bars title="New jobs by experience" rows={(col.byBand || []).map((r) => [bandWord(r.name), r.n])} empty="No new jobs today." />
        </div>
        <FreshBySource fresh={d.freshBySource} />
        <CareerSites cs={d.careerSites} />
        {col.linkCheck && (col.linkCheck.checked > 0 || col.linkCheck.closed > 0) && (
          <span className="small muted" data-testid="dr-linkcheck">Link check: {num(col.linkCheck.checked)} links checked, {num(col.linkCheck.dead)} dead, {num(col.linkCheck.closed)} jobs closed.</span>
        )}
      </Section>

      <Section id="dr-health" title="Site health">
        <div className="dr-tiles">
          <div className="dr-tile" data-testid="dr-api">
            <span className="dr-tile-l">API</span>
            <span className="dr-tile-v">{d.health.up ? 'Up' : 'Down'}</span>
            <span className={`dr-delta dr-delta-${!d.health.up || d.health.dbMs > d.health.slowMs ? 'bad' : 'good'}`}>Database answered in {msText(d.health.dbMs)}</span>
            <Sparkline series={m.apiMs.series} fmt={msText} label="Database response time at each daily snapshot" />
          </div>
          <div className="dr-tile" data-testid="dr-deploy">
            <span className="dr-tile-l">Last deploy</span>
            <span className="dr-tile-v dr-mono">{shortCommit(d.health.commit)}</span>
            <span className="xs muted">Server running since {when(d.health.startedAt)}</span>
          </div>
          <div className="dr-tile" data-testid="dr-github">
            <span className="dr-tile-l">Nightly and smoke-live tests</span>
            {gh.connected ? (gh.runs.length ? (
              <ul className="dr-gh">{gh.runs.map((r) => (
                <li key={r.name}><span className={`mchip ${r.conclusion === 'success' ? 'mchip-ok' : r.conclusion === 'failure' ? 'mchip-bad' : 'mchip-neutral'}`}>{r.name}: {r.conclusion}</span></li>
              ))}</ul>
            ) : <span className="small muted">No runs found.</span>) : <span className="dr-tile-v dr-tile-none">Not connected</span>}
            {!gh.connected && <span className="xs muted">Set GITHUB_STATUS_TOKEN on the server to show them.</span>}
          </div>
          <BackupTile gh={gh} when={when} />
          <Tile m={m} k="errors" label="Server errors" lower />
          <Tile m={m} k="aiUsed" label="AI calls used today" note={ai.cap ? `Daily allowance ${num(ai.cap)}` : undefined} />
          <Tile m={m} k="aiCollector" label="Collector AI summaries" note={ai.collectorLimit ? `Daily allowance ${num(ai.collectorLimit)}` : undefined} />
          <CollectorAi ai={d.collectorAi} />
        </div>
        <RecentErrors rows={d.recentErrors} />
      </Section>

      <Section id="dr-psi-h" title="PageSpeed and Search Console" sub="Google PageSpeed Insights on mobile for 6 key pages, once a week, and simple checks Search Console cares about.">
        <Suspense fallback={<Spinner />}><PageSpeedSection p={d.pagespeed} http={http} toast={toast} when={when} /></Suspense>
      </Section>

      <Section id="dr-users" title="Users and business" sub="Demo accounts and demo colleges are never counted.">
        <div className="dr-tiles">
          <Tile m={m} k="signups" label="New sign-ups" note={`${num(m.signupSeekers.value)} job seekers · ${num(m.signupCompanies.value)} companies · ${num(m.signupColleges.value)} colleges`} />
          <Tile m={m} k="signupSeekers" label="Job seekers" />
          <Tile m={m} k="signupStudents" label="Students joined colleges" />
          <Tile m={m} k="signupCompanies" label="Companies" />
          <Tile m={m} k="signupColleges" label="Colleges" />
          <Tile m={m} k="activeUsers" label="Active users" note="Signed in and used the site today" />
          <Tile m={m} k="applications" label="Applications" />
          <Tile m={m} k="autoApplyUsers" label="Auto Apply runs" note={`${num(m.autoApplications.value)} applications by Auto Apply`} />
          <Tile m={m} k="companyJobs" label="Jobs posted by companies" />
          <Tile m={m} k="interviewsBooked" label="Interviews booked" />
          {payReady === false ? (
            <div className="dr-tile" data-testid="dr-payments-soon">
              <span className="dr-tile-l">Orders and revenue</span>
              <span className="dr-tile-v dr-tile-none">Payments coming soon</span>
              <span className="xs muted">Razorpay keys aren’t set on the server yet.</span>
            </div>
          ) : (
            <>
              <Tile m={m} k="paidOrders" label="Paid orders" />
              <Tile m={m} k="revenue" label="Revenue" fmt={inr} />
            </>
          )}
          <Tile m={m} k="refunds" label="Refunds" lower note={`${inr(m.refundAmount.value)} refunded`} />
        </div>
      </Section>

      <Section id="dr-vet" title="Vetting engine"
        right={<span className={`mchip ${vet.switchOn ? 'mchip-ok' : 'mchip-neutral'}`} data-testid="dr-switch">Vetting switch: {vet.switchOn ? 'ON' : 'OFF'}</span>}>
        <div className="dr-tiles">
          <Tile m={m} k="checksStarted" label="Skill checks started" />
          <Tile m={m} k="checksPassed" label="Skill checks passed" />
          <Tile m={m} k="passRate" label="Pass rate" fmt={pct} />
          <Tile m={m} k="readyNow" label="Ready now" />
          <Tile m={m} k="aiInterviews" label="AI interviews" />
          <Tile m={m} k="l4Checks" label="L4 checks requested" />
          <Tile m={m} k="appealsOpen" label="Appeals open" lower />
          <Tile m={m} k="fraudOpen" label="Fraud flags open" lower to="/admin/skill-tests?tab=fraud" />
        </div>
        <div className="dr-levels" data-testid="dr-levels">
          {LEVELS.map((l) => (
            <div key={l} className="dr-level"><span className="dr-level-l">{(vet.levels || []).find((x) => `L${x.level}` === l)?.label || l}</span><span className="dr-level-v">{num(m[l.toLowerCase()]?.value)}</span></div>
          ))}
        </div>
        <div className="stack g8">
          <h3 className="dr-h3">Success measures</h3>
          {(vet.measures || []).length === 0 ? <span className="small muted">No data yet.</span> : (
            <ul className="dr-measures" data-testid="dr-measures">
              {vet.measures.map((x) => (
                <li key={x.key} className="dr-measure" data-testid="dr-measure" data-state={x.state}>
                  <span className="dr-measure-l">{x.label}</span>
                  <span className="dr-measure-v">{x.value == null ? '—' : num(x.value)}<span className="xs muted"> / target {x.lowerIsBetter ? 'at most' : 'at least'} {num(x.target)}</span></span>
                  <span className={`mchip ${MSTATE[x.state][0]}`}>{MSTATE[x.state][1]}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </Section>

      <Section id="dr-aa-h" title="Auto Apply" sub="Auto Apply 2.0 by channel, last 7 days (rates over 30 days). Demo accounts are never counted."
        right={aa ? <span className={`mchip ${aa.switchOn ? 'mchip-ok' : 'mchip-neutral'}`} data-testid="dr-aa-switch">Auto Apply 2.0: {aa.switchOn ? 'public' : 'testers only'}</span> : null}>
        <Suspense fallback={<Spinner />}><AutoApplyNumbers aa={aa} /></Suspense>
      </Section>

      <Section id="dr-tth-h" title="Time to hire" sub="From a company job being posted to the first shortlist, contact, interview and offer. Demo companies, demo jobs and test accounts are never counted.">
        <Suspense fallback={<Spinner />}><TimeToHireNumbers tth={t.timeToHire} http={http} toast={toast} /></Suspense>
      </Section>

      <Section id="dr-sf-h" title="Profile setup" sub="For each role: how many reached each step of the setup checklist, and how many dropped off between steps. Updated with the daily snapshot.">
        <Suspense fallback={<Spinner />}><SetupFunnel f={t.setupFunnel} /></Suspense>
      </Section>
    </div>
  );
}

export default function DailyReport() {
  const toast = useToast();
  const [st, setSt] = useState({ data: null, error: null, loading: true });
  const [busy, setBusy] = useState(false);
  // only the newest request may set the report: the first look of the day computes it (slowly, under the heavy lease),
  // and a "Refresh now" pressed meanwhile must not be overwritten by that older answer arriving after it
  const seq = useRef(0);
  const load = useCallback(() => {
    const n = ++seq.current;
    setSt((s) => ({ ...s, loading: true, error: null }));
    http('/api/admin/daily-report').then((data) => { if (n === seq.current) setSt({ data, error: null, loading: false }); },
      (error) => { if (n === seq.current) setSt({ data: null, error, loading: false }); });
  }, []);
  useEffect(() => { load(); }, [load]);
  const refresh = async () => {
    if (busy) return;
    setBusy(true);
    const n = ++seq.current;
    const before = st.data?.today?.at || 0;
    try {
      // item 38: the whole snapshot (the setup funnel too) can take longer than a normal request on the live server
      const data = await http('/api/admin/daily-report/refresh', { method: 'POST', timeout: REFRESH_MS });
      if (n === seq.current) setSt({ data, error: null, loading: false });
      toast('Report refreshed');
    } catch (e) {
      // the answer was lost (a timeout or the server's gateway) but the job goes on: wait for the new snapshot here
      const lost = e.status === 0 || e.status >= 500;
      const data = lost ? await waitForNewer(before, () => n === seq.current) : null;
      if (data && n === seq.current) { setSt({ data, error: null, loading: false }); toast('Report refreshed'); }
      else toast(e.message || 'That didn’t work. Please try again.');
    } finally {
      setBusy(false);
    }
  };
  const d = st.data;
  const updated = d?.today?.at;
  return (
    <div className="stack g20 dr-page">
      <div className="dr-head">
        <div className="stack g4">
          <h1 className="display dr-h1">Daily report</h1>
          <span className="small muted" data-testid="dr-updated">
            {d ? (updated ? `Updated ${when(updated)}` : 'Not computed yet') : 'Loading…'} · runs every day at 6:30 AM IST
          </span>
        </div>
        <button type="button" className="btn btn-primary dr-refresh" onClick={refresh} disabled={busy} aria-busy={busy} data-testid="dr-refresh">
          {busy ? <><Spinner /> Refreshing…</> : 'Refresh now'}
        </button>
      </div>
      {st.loading && !d && <div className="row g12 muted" role="status" style={{ padding: 24 }}><Spinner /> Loading…</div>}
      {st.error && (
        <div className="card stack g8" role="alert">
          <strong>{st.error.status === 403 ? 'No access' : 'Couldn’t load the report'}</strong>
          <span className="small muted">{st.error.message}</span>
          {st.error.status !== 403 && <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} onClick={load}>Try again</button>}
        </div>
      )}
      {d && d.busy && <div className="well small" role="status">Another big job is running on the server. Today’s numbers appear in a minute (press Refresh now).</div>}
      {d && <Report d={d} toast={toast} />}
    </div>
  );
}
