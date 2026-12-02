// Admin -> Daily report -> "PageSpeed and Search Console": the weekly Google PageSpeed Insights run (mobile) for 6 key
// pages, the trend per page, and simple Search Console-ready checks (robots.txt, sitemaps, the sitemap index, title and
// canonical in the raw HTML). Flags (performance below 85, CLS above 0.1, failed checks) also show in "Needs attention".
// Backend: app/admin/pagespeed.py. Its own chunk and stylesheet.
import { useState } from 'react';
import { clsText, groupChecks, isBad, msv, score, secs, trendText } from './psiText';
import { sparkPoints } from './dailyReportText';
import '../../../styles/admin-psi.css';

const COLS = [
  ['perf', 'Performance', score], ['lcpMs', 'LCP', secs], ['cls', 'CLS', clsText], ['tbtMs', 'TBT', msv],
  ['inpMs', 'INP (real users)', msv], ['seo', 'SEO', score], ['a11y', 'Accessibility', score],
];

function Trend({ rows, label }) {
  const runs = sparkPoints((rows || []).map((r) => r.perf), 80, 24);
  return (
    <svg className="psi-spark" viewBox="0 0 80 24" preserveAspectRatio="none" role="img" aria-label={`${label}. ${trendText(rows)}`}>
      {runs.map((p) => (p.includes(' ') ? <polyline key={p} points={p} className="dr-spark-line" /> : <circle key={p} cx={p.split(',')[0]} cy={p.split(',')[1]} r="1.8" className="dr-spark-dot" />))}
    </svg>
  );
}

function Chip({ c }) {
  if (!c) return <span className="mchip mchip-neutral">-</span>;
  return <span className={`mchip ${c.ok ? 'mchip-ok' : 'mchip-bad'}`}>{c.ok ? 'Yes' : 'No'}</span>;
}

export default function PageSpeedSection({ p, http, toast, when }) {
  const [busy, setBusy] = useState(false);
  const [started, setStarted] = useState(false);
  if (!p) return <span className="small muted">No data yet.</span>;
  const run = p.latest;
  const going = p.running || started;
  const measure = async () => {
    setBusy(true);
    try {
      await http('/api/admin/daily-report/pagespeed/run', { method: 'POST' });
      setStarted(true);
      toast('Measuring now. Results appear in about 5 minutes: press Refresh now then.');
    } catch (e) {
      toast(e.message || 'That didn’t work. Please try again.');
    } finally {
      setBusy(false);
    }
  };
  const { site, rows } = groupChecks(run?.checks, run?.pages);
  return (
    <div className="stack g12" data-testid="psi">
      <div className="psi-bar">
        <span className="small muted" data-testid="psi-when">
          {run ? `Last measured ${when(run.startedAt)}${run.by === 'admin' ? ' (by hand)' : ''}.` : 'Not measured yet.'}
          {p.weekly ? ` Runs once a week${p.nextAt ? `, next after ${when(p.nextAt)}` : ''}.` : ' The weekly run is off (PAGESPEED_WEEKLY).'}
          {' '}Flags: performance below {p.limits.perfMin}, CLS above {p.limits.clsMax}.
        </span>
        <button type="button" className="btn btn-outline btn-sm" onClick={measure} disabled={busy || going} aria-busy={busy} data-testid="psi-run">
          {going ? 'Measuring…' : 'Measure now'}
        </button>
      </div>
      {!p.keySet && <span className="xs muted">No PAGESPEED_API_KEY set: Google’s shared free quota is used and can run out. The key is optional.</span>}
      {run && (
        <div className="psi-scroll" tabIndex={0} role="region" aria-label="PageSpeed results per page">
          <table className="psi-table" data-testid="psi-table">
            <caption className="sr-only">Mobile PageSpeed results per page from the latest run</caption>
            <thead>
              <tr><th scope="col">Page</th>{COLS.map(([k, l]) => <th key={k} scope="col">{l}</th>)}<th scope="col">Trend</th></tr>
            </thead>
            <tbody>
              {run.pages.map((row) => (
                <tr key={row.key} data-testid="psi-row" data-flagged={row.flags.length > 0 ? 'yes' : 'no'}>
                  <th scope="row">{row.url ? <a href={row.url} target="_blank" rel="noopener noreferrer">{row.label}</a> : row.label}</th>
                  {row.error ? <td colSpan={COLS.length} className="psi-err">{row.error}</td> : COLS.map(([k, , fmt]) => (
                    <td key={k} className={isBad(k, row[k], p.limits) ? 'psi-bad' : undefined}>
                      {fmt(row[k])}{isBad(k, row[k], p.limits) && <span className="sr-only"> (flagged)</span>}
                    </td>
                  ))}
                  <td><Trend rows={p.trend[row.key]} label={row.label} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {run && (
        <div className="stack g8">
          <h3 className="dr-h3">Search Console checks</h3>
          <ul className="dr-measures" data-testid="psi-checks">
            {site.map((c) => (
              <li key={c.key} className="dr-measure" data-testid="psi-check" data-ok={c.ok ? 'yes' : 'no'}>
                <span className="dr-measure-l">{c.label}{c.detail ? <span className="xs muted"> · {c.detail}</span> : null}</span>
                <span className={`mchip ${c.ok ? 'mchip-ok' : 'mchip-bad'}`}>{c.ok ? 'OK' : 'Fix'}</span>
              </li>
            ))}
          </ul>
          <div className="psi-scroll" tabIndex={0} role="region" aria-label="Title and canonical per page">
            <table className="psi-table">
              <caption className="sr-only">Title and canonical link in the raw HTML of each key page</caption>
              <thead><tr><th scope="col">Page</th><th scope="col">Title in raw HTML</th><th scope="col">Canonical link</th></tr></thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.key}>
                    <th scope="row">{r.label}</th>
                    <td><Chip c={r.title} /></td>
                    <td><Chip c={r.canonical} />{r.canonical?.detail ? <span className="xs muted"> {r.canonical.detail}</span> : null}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
