// College Dashboard reports (Plan C, C5), on Org > Dashboard under the readiness parts: Download PDF (a printable
// readiness report of the view, made on the server, so nothing is added to the web app), Export CSV (one row per
// student, written to the college's Activity log), the NAAC / NIRF-friendly numbers (counts only, labelled as nm7
// activity data, with their own CSV) and, for the Owner and coordinators who see every group, the Monday email switch.
// The server (…/readiness/reports, /report.pdf, /export.csv, /stats.csv, /weekly-email) counts only students who
// share with the college, inside the viewer's groups and the page's group, batch and department; it also decides
// who may download what. This file only draws and asks.
import { Spinner, useToast } from '../../components/ui';
import { IcChart, IcDownload, IcFile, IcMail } from '../../components/icons';
import { downloadFrom } from '../../lib/fileDownload';
import { http, useAction, useApi } from '../admin/live/common';
import { readinessQuery } from './CollegeReadiness';
import { rp } from './collegeReportStrings';
import '../../styles/college-reports.css';

const num = (v) => (v == null ? '–' : Number(v).toLocaleString('en-IN'));
const dateText = (iso) => new Date(iso).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });

/** The download paths and file names for these filters. */
export function reportFiles(base, filters, today) {
  const q = readinessQuery(filters);
  return {
    pdf: [`${base}/readiness/report.pdf${q}`, `readiness_report_${today}.pdf`],
    csv: [`${base}/readiness/export.csv${q}`, `readiness_students_${today}.csv`],
    stats: [`${base}/readiness/stats.csv${q}`, `readiness_stats_${today}.csv`],
  };
}

/** The measures of the numbers table, in order: [key, label, value]. */
export function statRows(t, s) {
  const a = s.activities;
  return [
    ['students', t('rp.students'), s.seats ? t('rp.ofSeats', { n: num(s.students), seats: num(s.seats) }) : num(s.students)],
    ['active', t('rp.active'), t('rp.withPct', { n: num(s.active), pct: s.activePct })],
    ['ready', t('rp.ready'), t('rp.withPct', { n: num(s.ready), pct: s.readyPct })],
    ...s.bands.map((b) => [`band-${b.key}`, t('rp.band', { label: b.label }), t('rp.withPct', { n: num(b.n), pct: b.pct })]),
    ['recent', t('rp.recent'), num(a.recent)],
    ['year', t('rp.year'), num(a.year)],
    ['days', t('rp.days'), num(a.days)],
    ['plans', t('rp.plans'), num(a.plans)],
    ['sprints', t('rp.sprints'), num(a.sprints)],
  ];
}

function Stats({ t, s, can, busy, onStats }) {
  return (
    <section className="rp-box stack g8" aria-label={t('rp.statsTitle')} data-testid="rp-stats">
      <span className="row between g8 rp-box-h">
        <strong className="small">{t('rp.statsTitle')}</strong>
        {can && <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={onStats} data-testid="rp-stats-csv"><IcDownload size={16} aria-hidden="true" />{t('rp.statsCsv')}</button>}
      </span>
      <span className="xs muted" data-testid="rp-stats-note">{t('rp.statsNote')}</span>
      {s.students === 0 && <span className="small muted">{t('rp.noStudents')}</span>}
      <div className="rp-tables">
        <table className="rp-table" data-testid="rp-measures">
          <colgroup><col className="rp-col-m" /><col /></colgroup>
          <thead><tr><th scope="col">{t('rp.measure')}</th><th scope="col">{t('rp.value')}</th></tr></thead>
          <tbody>{statRows(t, s).map(([k, label, v]) => <tr key={k} data-testid={`rp-m-${k}`}><th scope="row">{label}</th><td>{v}</td></tr>)}</tbody>
        </table>
        {s.departments.length > 0 && (
          <table className="rp-table rp-depts" data-testid="rp-depts">
            <colgroup><col className="rp-col-d" /><col /><col /><col /><col /></colgroup>
            <thead><tr><th scope="col">{t('rp.department')}</th><th scope="col">{t('rp.deptStudents')}</th><th scope="col">{t('rp.deptActive')}</th><th scope="col">{t('rp.deptReady')}</th><th scope="col">{t('rp.deptAvg')}</th></tr></thead>
            <tbody>{s.departments.map((d) => <tr key={d.dept}><th scope="row">{d.dept}</th><td>{num(d.students)}</td><td>{num(d.active)}</td><td>{t('rp.withPct', { n: num(d.ready), pct: d.readyPct })}</td><td>{num(d.avg)}</td></tr>)}</tbody>
          </table>
        )}
      </div>
    </section>
  );
}

function Weekly({ t, w, busy, onWeekly }) {
  return (
    <section className="rp-box stack g8" aria-label={t('rp.weeklyTitle')} data-testid="rp-weekly">
      <span className="row between g8 rp-box-h">
        <span className="row g8 small"><IcMail size={16} aria-hidden="true" /><strong>{t('rp.weeklyTitle')}</strong></span>
        <label className="row g8 small rp-switch">
          <input type="checkbox" role="switch" aria-label={t('rp.weeklyLabel')} checked={!!w.on} disabled={busy} onChange={(e) => onWeekly(e.target.checked)} data-testid="rp-weekly-switch" />
          {w.on ? t('rp.weeklyOn') : t('rp.weeklyOff')}
        </label>
      </span>
      <span className="xs muted">{t('rp.weeklySub')}</span>
      {w.lastSent && <span className="xs muted" data-testid="rp-weekly-last">{t('rp.weeklyLast', { date: dateText(w.lastSent) })}</span>}
    </section>
  );
}

/** Everything the Reports card shows, from the server's answer `d` (pure). */
export function ReportsView({ d, busy = false, onPdf, onCsv, onStats, onWeekly, lang = 'en' }) {
  const t = rp(lang);
  return (
    <section className="mcard rp" aria-label={t('rp.title')} data-testid="rp">
      <header className="mcard-h">
        <span className="mcard-ic" aria-hidden="true"><IcFile /></span>
        <span className="mcard-ht"><strong className="mcard-title">{t('rp.title')}</strong><span className="mcard-sub">{t('rp.sub')}</span></span>
      </header>
      <div className="rp-actions" role="group" aria-label={t('rp.title')}>
        {d.can.pdf && <button type="button" className="btn btn-signal" disabled={busy} onClick={onPdf} title={t('rp.pdfHelp')} data-testid="rp-pdf">{busy ? <Spinner /> : <IcChart size={16} aria-hidden="true" />}{t('rp.pdf')}</button>}
        {d.can.csv && <button type="button" className="btn btn-outline" disabled={busy} onClick={onCsv} title={t('rp.csvHelp')} data-testid="rp-csv"><IcDownload size={16} aria-hidden="true" />{t('rp.csv')}</button>}
        <span className="xs muted rp-help">{d.can.csv ? t('rp.csvHelp') : t('rp.pdfHelp')}</span>
      </div>
      <div className={d.weekly?.eligible ? 'rp-two' : ''}>
        <Stats t={t} s={d.stats} can={d.can.stats} busy={busy} onStats={onStats} />
        {d.weekly?.eligible && <Weekly t={t} w={d.weekly} busy={busy} onWeekly={onWeekly} />}
      </div>
    </section>
  );
}

/** The Reports card for this Dashboard view. `filters`: {group, batch, dept} from the page address. */
export default function CollegeReports({ base, filters }) {
  const toast = useToast();
  const st = useApi(`${base}/readiness/reports${readinessQuery(filters)}`);
  const [busy, run] = useAction(toast);
  if (st.error) return st.error.status === 404 ? null : <div className="mcard mcard-bad" role="alert">{rp()('rp.loadError')} {st.error.message}</div>;
  if (!st.data?.can || !st.data.stats) return null; // loading (or an answer without the reports parts)
  const t = rp();
  const files = reportFiles(base, filters, st.data.today);
  const save = (k, ok) => run(() => downloadFrom(...files[k]), ok);
  const weekly = (on) => run(async () => { await http(`${base}/readiness/weekly-email`, { method: 'PUT', body: { on } }); st.reload(); }, on ? t('rp.weeklyOnDone') : t('rp.weeklyOffDone'));
  return <ReportsView d={st.data} busy={busy} onPdf={() => save('pdf', t('rp.pdfDone'))} onCsv={() => save('csv', t('rp.csvDone'))} onStats={() => save('stats', t('rp.csvDone'))} onWeekly={weekly} />;
}
