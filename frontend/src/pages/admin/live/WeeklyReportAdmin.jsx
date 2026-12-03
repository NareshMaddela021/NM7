// Admin -> Auto Apply -> "Weekly report email" (P2e): how many weekly emails went each week (the weekly report and the
// Auto Apply week, one a person a week), how many people opted in, and a preview of one person's email as it would go
// now (their language and numbers, and why it would not go). The preview never contains the person's stop link.
import { useState } from 'react';
import { Panel } from '../AdminUI';
import { Loading, http, useApi } from './common';

const NUM = { textAlign: 'right', fontVariantNumeric: 'tabular-nums' };

export function WeeklyCounts({ d }) {
  return (
    <div className="stack g8" data-testid="weekly-counts">
      <span className="xs muted">{d.optedIn} job seeker{d.optedIn === 1 ? '' : 's'} opted in. Sent on Mondays from 10:00 IST, only when there is something to report. Time saved = applications x {d.minutesPerApplication} minutes (change it on this page: “Minutes one application takes by hand”).</span>
      <div className="table-wrap" tabIndex={0} role="region" aria-label="Weekly emails sent">
        <table className="table"><thead><tr><th scope="col">Week</th><th scope="col" style={NUM}>Weekly report</th><th scope="col" style={NUM}>Auto Apply week</th><th scope="col" style={NUM}>Nothing to report</th><th scope="col" style={NUM}>Failed</th></tr></thead>
          <tbody>{d.weeks.length === 0 ? <tr><td colSpan={5} className="small muted">None sent yet.</td></tr> : d.weeks.map((w) => (
            <tr key={w.week}><th scope="row" className="small" style={{ fontWeight: 400 }}>{w.week}</th><td style={NUM}>{w.sent}</td><td style={NUM}>{w.autoApply}</td><td style={NUM}>{w.empty}</td><td style={NUM}>{w.failed}</td></tr>
          ))}</tbody></table>
      </div>
    </div>
  );
}

export function WeeklyPreview({ p }) {
  return (
    <div className="stack g8" data-testid="weekly-preview">
      <strong className="small">{p.email} · {p.lang === 'te' ? 'Telugu' : p.lang === 'hi' ? 'Hindi' : 'English'}</strong>
      <span className="small" data-testid="weekly-preview-state">{p.wouldSend ? 'Would be sent this week.' : `Would not be sent: ${p.why.join(', ')}.`}</span>
      <span className="xs muted">Applied {p.numbers.applied} · replies {p.numbers.replies} · interviews {p.numbers.interviews} · time saved {p.numbers.minutesSaved} min</span>
      <span className="small">Subject: {p.subject}</span>
      <iframe title="Email preview" sandbox="" srcDoc={p.html} style={{ width: '100%', maxWidth: 480, height: 320, border: '1px solid var(--border)', borderRadius: 8, background: '#fff' }} />
    </div>
  );
}

export default function WeeklyReportAdmin() {
  const st = useApi('/api/admin/weekly-report');
  const [q, setQ] = useState('');
  const [p, setP] = useState(null);
  const [err, setErr] = useState('');
  const look = async (e) => {
    e.preventDefault(); setErr(''); setP(null);
    try { setP((await http(`/api/admin/weekly-report?user=${encodeURIComponent(q.trim())}`)).preview); } catch (x) { setErr(x.message || 'Not found.'); }
  };
  return (
    <Panel title="Weekly report email">
      <Loading st={st}>{(d) => <WeeklyCounts d={d} />}</Loading>
      <form className="row g8" style={{ flexWrap: 'wrap' }} onSubmit={look}>
        <label htmlFor="wr-q" className="sr-only">Job seeker email or id</label>
        <input id="wr-q" className="input" style={{ flex: '1 1 220px' }} placeholder="Job seeker email or id" value={q} onChange={(e) => setQ(e.target.value)} />
        <button type="submit" className="btn btn-outline" disabled={!q.trim()} data-testid="weekly-preview-go">Preview</button>
      </form>
      {err && <span role="alert" className="small" style={{ color: 'var(--danger)' }}>{err}</span>}
      {p && <WeeklyPreview p={p} />}
    </Panel>
  );
}
