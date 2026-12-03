// G3: Nm7's own reports. /reports lists the published ones; /reports/fresher-hiring/<month> is one monthly Fresher
// Hiring Report: key findings first, the tables, the methodology, the CSV download, the previous / next month.
// Every number comes from the report's frozen snapshot (GET /api/public/reports/...); only published reports load.
import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import Header from '../../components/Header';
import SiteFooter from '../../components/SiteFooter';
import { headerLabels, useLang } from '../../lib/i18n';
import { usePageMeta } from '../../lib/meta';
import { http } from '../../services/http';
import { AUTHOR, REPORTS_DESC, REPORTS_TITLE, cell, csvPath, header, methodology, monthLabel, monthOk, reportJsonLd, reportMeta, reportPath } from '../../lib/reports';

/** Adds JSON-LD to the head while the page shows (removed when it goes). */
function useReportJsonLd(data) {
  const json = data ? JSON.stringify(data) : '';
  useEffect(() => {
    if (!json) return undefined;
    const el = document.createElement('script');
    el.type = 'application/ld+json';
    el.dataset.nm7 = 'report';
    el.textContent = json;
    document.head.appendChild(el);
    return () => el.remove();
  }, [json]);
}

function Frame({ children }) {
  const [t, lang] = useLang();
  return (
    <>
      <Header labels={headerLabels(t)} lang={lang} />
      <main id="main" className="app-wide stack g16" data-testid="reports" style={{ maxWidth: 960 }}>{children}</main>
      <SiteFooter />
    </>
  );
}

export function ReportTable({ t }) {
  return (
    <section className="stack g8" aria-labelledby={`t-${t.id}`} data-testid={`report-table-${t.id}`}>
      <h2 id={`t-${t.id}`} style={{ fontSize: 20, margin: 0 }}>{t.title}</h2>
      {t.rows.length ? (
        <div className="table-wrap card" style={{ padding: 0 }}>
          <table className="table">
            <thead><tr>{t.columns.map((c) => <th key={c} scope="col">{header(c)}</th>)}</tr></thead>
            <tbody>
              {t.rows.map((r) => (
                <tr key={String(r[0])}>{r.map((v, i) => (i === 0 ? <th key={t.columns[i]} scope="row" style={{ textAlign: 'left', fontWeight: 600 }}>{cell(v, t.columns[i])}</th> : <td key={t.columns[i]}>{cell(v, t.columns[i])}</td>))}</tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : <p className="small muted" style={{ margin: 0 }}>Too few jobs to show this table.</p>}
      {t.note && <p className="xs muted" style={{ margin: 0 }}>{t.note}</p>}
    </section>
  );
}

const dateText = (iso) => (iso ? new Date(iso).toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Asia/Kolkata' }) : '');

export function ReportBody({ d, preview = false }) {
  return (
    <article className="stack g16" data-testid="report">
      {!preview && <nav aria-label="Breadcrumb" className="small"><Link to="/">Home</Link> / <Link to="/reports">Reports</Link> / <span>{d.label}</span></nav>}
      <h1 className="display" style={{ fontSize: 30, margin: 0 }}>{d.title}</h1>
      <p className="small muted" style={{ margin: 0 }}>By {d.author || AUTHOR}{d.publishedAt ? ` · Published ${dateText(d.publishedAt)}` : ''} · Data for {d.period.start} to {d.period.end}</p>
      <section className="card stack g8" aria-labelledby="key-findings" data-testid="report-findings">
        <h2 id="key-findings" style={{ fontSize: 20, margin: 0 }}>Key findings</h2>
        <ul className="stack g8" style={{ margin: 0, paddingLeft: 20 }}>{(d.summary || []).map((s) => <li key={s}>{s}</li>)}</ul>
      </section>
      <p style={{ margin: 0 }}><a className="btn btn-outline btn-sm" href={preview && d.csv ? `data:text/csv;charset=utf-8,${encodeURIComponent(d.csv)}` : csvPath(d.month)} download={`nm7-fresher-hiring-${d.month}.csv`} data-testid="report-csv">Download the data (CSV)</a></p>
      {(d.tables || []).map((t) => <ReportTable key={t.id} t={t} />)}
      <section className="stack g8" aria-labelledby="methodology" data-testid="report-methodology">
        <h2 id="methodology" style={{ fontSize: 20, margin: 0 }}>Methodology</h2>
        <dl className="stack g8" style={{ margin: 0 }}>
          {methodology(d).map(([h, text]) => <div key={h}><dt style={{ fontWeight: 600 }}>{h}</dt><dd className="small" style={{ margin: 0 }}>{text}</dd></div>)}
        </dl>
      </section>
      {!preview && (
        <nav aria-label="Other months" className="row g16 small" style={{ flexWrap: 'wrap' }}>
          {d.prev && <Link to={reportPath(d.prev)} rel="prev" data-testid="report-prev">Previous: {monthLabel(d.prev)}</Link>}
          {d.next && <Link to={reportPath(d.next)} rel="next" data-testid="report-next">Next: {monthLabel(d.next)}</Link>}
          <Link to="/reports">All reports</Link>
        </nav>
      )}
    </article>
  );
}

export function FresherReport() {
  const { month } = useParams();
  const [st, setSt] = useState({ d: null, err: '' });
  const ok = monthOk(month);
  useEffect(() => {
    if (!ok) return undefined;
    let on = true;
    setSt({ d: null, err: '' });
    http(`/api/public/reports/fresher-hiring/${month}`).then((d) => on && setSt({ d, err: '' }), (e) => on && setSt({ d: null, err: e.status === 404 ? 'missing' : e.message }));
    return () => { on = false; };
  }, [month, ok]);
  const d = st.d;
  const missing = !ok || st.err === 'missing';
  const m = d ? reportMeta(d) : { title: missing ? 'Report not found' : 'Fresher hiring report', description: REPORTS_DESC };
  usePageMeta({ ...m, noindex: !d, follow: true });
  useReportJsonLd(d ? reportJsonLd(d) : null);
  return (
    <Frame>
      {d && <ReportBody d={d} />}
      {missing && <div className="stack g8" data-testid="report-missing"><h1 style={{ margin: 0 }}>There is no report for this month yet</h1><Link to="/reports">See all reports</Link></div>}
      {!d && !missing && (st.err ? <p className="error" role="alert">{st.err}</p> : <p className="muted" role="status">Loading the report…</p>)}
    </Frame>
  );
}

export function ReportsIndex() {
  const [st, setSt] = useState({ d: null, err: '' });
  useEffect(() => {
    let on = true;
    http('/api/public/reports').then((d) => on && setSt({ d, err: '' }), (e) => on && setSt({ d: null, err: e.message }));
    return () => { on = false; };
  }, []);
  const items = st.d?.items || [];
  usePageMeta({ title: REPORTS_TITLE, description: REPORTS_DESC, noindex: !items.length, follow: true });
  return (
    <Frame>
      <nav aria-label="Breadcrumb" className="small"><Link to="/">Home</Link> / <span>Reports</span></nav>
      <h1 className="display" style={{ fontSize: 30, margin: 0 }}>Reports</h1>
      <p className="small muted" style={{ margin: 0, maxWidth: '72ch' }}>{REPORTS_DESC} Made by {AUTHOR} from job posts on Nm7 only.</p>
      {st.err && <p className="error" role="alert">{st.err}</p>}
      {!st.d && !st.err && <p className="muted" role="status">Loading…</p>}
      {st.d && !items.length && <p data-testid="reports-empty">The first report is on its way.</p>}
      {items.length > 0 && (
        <ul className="stack g12" style={{ listStyle: 'none', padding: 0, margin: 0 }} data-testid="reports-list">
          {items.map((i) => (
            <li key={i.month} className="card stack g4">
              <Link to={i.path} style={{ fontWeight: 600 }}>{i.title}</Link>
              {i.summary && <span className="small muted">{i.summary}</span>}
            </li>
          ))}
        </ul>
      )}
    </Frame>
  );
}
