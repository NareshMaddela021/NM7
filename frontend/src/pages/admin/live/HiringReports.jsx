// Admin -> Hiring reports (G3): the monthly Nm7 Fresher Hiring Report. The automation pass makes each month's draft on
// the 1st (07:00 IST); here Admin previews it exactly as the public page will show it, makes it again while it is a
// draft, and presses Publish. A published report is frozen: its numbers never change again. Nothing is published
// without Admin. Every action is in the audit log.
import { useState } from 'react';
import { useToast } from '../../../components/ui';
import { PageHead } from '../AdminUI';
import { ReportBody } from '../../reports/Reports';
import { reportPath } from '../../../lib/reports';
import { Loading, day, http, useAction, useApi } from './common';

const STATUS = { draft: 'Draft (not public)', published: 'Published', withdrawn: 'Taken down' };
const base = (m) => `/api/admin/public-reports/fresher-hiring/${m}`;

export function ReportRow({ r, open, busy, onPublish, onGenerate, onWithdraw }) {
  return (
    <li className="card-sm stack g4" data-testid="hr-row">
      <strong className="small">{r.label} · {STATUS[r.status] || r.status} · {r.fresherJobs.toLocaleString('en-IN')} fresher jobs</strong>
      <span className="xs muted">Made {day(r.generatedAt)}{r.publishedAt ? ` · published ${day(r.publishedAt)}` : ''}</span>
      <div className="row g8" style={{ flexWrap: 'wrap' }}>
        <button type="button" className="btn btn-outline btn-sm" onClick={() => open(r.month)} data-testid="hr-preview">Preview</button>
        {r.status === 'draft' && <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={() => onGenerate(r.month)}>Make the draft again</button>}
        {r.status !== 'published' && <button type="button" className="btn btn-signal btn-sm" disabled={busy || !r.canPublish} onClick={() => onPublish(r.month)} data-testid="hr-publish">Publish</button>}
        {r.status === 'published' && <a className="btn btn-outline btn-sm" href={reportPath(r.month)} target="_blank" rel="noreferrer">Open on nm7.si</a>}
        {r.status === 'published' && <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={() => onWithdraw(r.month)}>Take down</button>}
      </div>
      {!r.canPublish && r.status !== 'published' && <span className="xs muted">Too few fresher jobs to publish.</span>}
    </li>
  );
}

export function LiveHiringReports() {
  const st = useApi('/api/admin/public-reports');
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const [month, setMonth] = useState('');
  const pv = useApi(month ? base(month) : null);
  const after = (m) => { st.reload(); if (m === month) pv.reload(); };
  const generate = (m) => run(async () => { await http(`${base(m)}/generate`, { method: 'POST', timeout: 120_000 }); setMonth(m); after(m); }, 'Draft made');
  const publish = (m) => {
    if (!window.confirm('Publish this report on nm7.si? Its numbers are frozen from now on and cannot be changed.')) return undefined;
    return run(async () => { await http(`${base(m)}/publish`, { method: 'POST' }); after(m); }, 'Published');
  };
  const withdraw = (m) => {
    if (!window.confirm('Take this report off nm7.si? Its numbers stay frozen; you can publish it again.')) return undefined;
    return run(async () => { await http(`${base(m)}/withdraw`, { method: 'POST' }); after(m); }, 'Taken down');
  };
  return (
    <div className="adx stack g16">
      <PageHead title="Hiring reports" sub="The monthly Nm7 Fresher Hiring Report, from our own job data. A draft is made on the 1st of each month; check it here and press Publish. Once published, its numbers are frozen." />
      <Loading st={st}>{(d) => (
        <div className="stack g8">
          <span className="xs muted">Needs at least {d.minPublish} fresher jobs to publish. Drafts are deleted after {d.draftDays} days; reports after {d.retainMonths} months.</span>
          {!d.items.some((r) => r.month === d.lastMonth) && (
            <button type="button" className="btn btn-outline btn-sm" style={{ alignSelf: 'flex-start' }} disabled={busy} onClick={() => generate(d.lastMonth)} data-testid="hr-make">Make the draft for {d.lastMonth} now</button>
          )}
          <ul className="stack g8" style={{ listStyle: 'none', padding: 0, margin: 0 }}>
            {!d.items.length && <li className="small muted">No reports yet.</li>}
            {d.items.map((r) => <ReportRow key={r.month} r={r} open={setMonth} busy={busy} onPublish={publish} onGenerate={generate} onWithdraw={withdraw} />)}
          </ul>
        </div>
      )}</Loading>
      {month && (
        <section className="card stack g8" aria-label="Preview" data-testid="hr-preview-box">
          <strong className="small">Preview: what the public page will show</strong>
          <Loading st={pv}>{(d) => <ReportBody d={d} preview />}</Loading>
        </section>
      )}
    </div>
  );
}
