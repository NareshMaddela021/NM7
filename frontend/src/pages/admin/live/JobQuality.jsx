// Admin -> Jobs -> Data quality (round Q): the one-time tidy of careers-site jobs already on the board. Dry run shows
// how many titles, cities, work types and experience levels would change, the experience bands before and after,
// and 30 sample jobs, without writing anything. Apply (asked to confirm) writes the same changes. Both go a batch at a
// time on the server and carry on where they stopped, so this page keeps asking until the run is done.
// 29 Nov: the dry run also lists the 20 biggest experience changes (old and new level, where the old one came from,
// the sentence the new one was read from), and Apply can write titles, cities and work types only (experience later).
// 30 Nov: a job the server can't write no longer stops Apply; it is listed under "Not written".
import { useState } from 'react';
import { useToast } from '../../../components/ui';
import { Kpi } from '../AdminUI';
import { Loading, http, useAction, useApi } from './common';

export const BANDS = ['fresher', '0-2', '2-5', '5-10', '10+', 'not stated'];
const BAND_NAME = { fresher: 'Fresher', '0-2': '0–2 years', '2-5': '2–5 years', '5-10': '5–10 years', '10+': '10+ years', 'not stated': 'Not stated' };
const WORK = { onsite: 'On-site', hybrid: 'Hybrid', remote: 'Remote' };
const num = (n) => Number(n || 0).toLocaleString('en-IN');

/** "remote->onsite" -> "Remote to On-site" */
export const moveText = (k) => k.split('->').map((w) => WORK[w] || w).join(' to ');

/** What changed in one sample row, as "field: before -> after" lines. */
export function sampleDiff(s) {
  const show = { title: (v) => v, cities: (v) => (v.length ? v.join(', ') : 'none'), workType: (v) => WORK[v] || v, experience: (v) => v };
  return Object.keys(show).filter((k) => JSON.stringify(s.before[k]) !== JSON.stringify(s.after[k])).map((k) => ({ field: k, before: show[k](s.before[k]), after: show[k](s.after[k]) }));
}

export const LEVEL = { internship: 'Internship', fresher: 'Fresher', '0_1': '0–1 years', '1_3': '1–3 years', '3_5': '3–5 years', '5_8': '5–8 years', '8_12': '8–12 years', '12_15': '12–15 years', '15_plus': '15+ years', '3_plus': '3+ years', not_stated: 'Not stated' };
export const level = (v) => LEVEL[v] || v;

export function Biggest({ rows }) {
  if (!rows?.length) return null;
  return (
    <section className="card stack g8" aria-label="Biggest experience changes" data-testid="dq-biggest">
      <strong>Biggest experience changes ({rows.length})</strong>
      <span className="small muted">The largest jumps in the years asked, largest first. Check a few before you apply experience.</span>
      <div style={{ overflowX: 'auto' }}>
        <table className="small" style={{ borderCollapse: 'collapse', width: '100%' }}>
          <thead><tr><th style={{ textAlign: 'left' }}>Job</th><th style={{ textAlign: 'left' }}>Before</th><th style={{ textAlign: 'left' }}>After</th><th style={{ textAlign: 'left' }}>Old level came from</th><th style={{ textAlign: 'left' }}>Sentence it read</th></tr></thead>
          <tbody>
            {rows.map((b) => (
              <tr key={b.id} data-testid="dq-big-row" style={{ verticalAlign: 'top', borderTop: '1px solid var(--line, #e5e5e5)' }}>
                <td style={{ overflowWrap: 'anywhere', minWidth: 160 }}>
                  <a href={`/jobs/${b.slug}`} target="_blank" rel="noreferrer"><strong>{b.title}</strong></a>
                  <div className="xs">{b.company}{b.applyUrl && <> · <a href={b.applyUrl} target="_blank" rel="noreferrer">company page</a></>}</div>
                </td>
                <td>{level(b.before)}</td>
                <td><strong>{level(b.after)}</strong></td>
                <td>{b.from}</td>
                <td className="xs" style={{ overflowWrap: 'anywhere', minWidth: 200 }}>{b.sentence ? `"${b.sentence}"` : <span className="muted">none</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

/** Jobs Apply could not write (the run went on without them). */
export function NotWritten({ r }) {
  if (!(r?.failed > 0)) return null;
  return (
    <section className="card stack g8" aria-label="Jobs not written" data-testid="dq-failed" role="alert">
      <strong>Not written: {num(r.failed)} jobs</strong>
      <span className="small muted">The run went on without them. Open one, fix it by hand or send it to the developer.</span>
      <ul className="stack g4" style={{ listStyle: 'none', margin: 0, padding: 0 }}>
        {(r.failures || []).map((f) => <li key={f.id} className="xs" style={{ overflowWrap: 'anywhere' }}><strong>{f.id}</strong>: {f.why}</li>)}
      </ul>
    </section>
  );
}

function Report({ r }) {
  const what = r.mode === 'dry' ? 'would change' : 'changed';
  return (
    <div className="stack g12" data-testid={`dq-report-${r.mode}`}>
      <div className="ad-kpis">
        <Kpi label="Careers-site jobs read" value={num(r.scanned)} sub={r.done ? 'Finished' : 'Still going…'} />
        <Kpi label={`Jobs that ${what}`} value={num(r.changed)} />
        <Kpi label="Titles" value={num(r.counts.titles)} sub={what} />
        <Kpi label="Cities" value={num(r.counts.cities)} sub={what} />
        <Kpi label="Work types" value={num(r.counts.workTypes)} sub={Object.entries(r.workMoves).map(([k, n]) => `${moveText(k)} ${num(n)}`).join(' · ') || what} />
        <Kpi label="Experience" value={num(r.counts.experience)} sub={what} />
      </div>
      <section className="card stack g8" aria-label="Experience bands">
        <strong>Experience bands</strong>
        <table className="small" style={{ borderCollapse: 'collapse', maxWidth: 420 }}>
          <thead><tr><th style={{ textAlign: 'left' }}>Band</th><th style={{ textAlign: 'right' }}>Before</th><th style={{ textAlign: 'right' }}>After</th></tr></thead>
          <tbody>{BANDS.map((b) => <tr key={b} data-testid={`dq-band-${b}`}><td>{BAND_NAME[b]}</td><td style={{ textAlign: 'right' }}>{num(r.bandsBefore[b])}</td><td style={{ textAlign: 'right' }}>{num(r.bandsAfter[b])}</td></tr>)}</tbody>
        </table>
      </section>
      <NotWritten r={r} />
      {r.mode === 'dry' && <Biggest rows={r.biggest} />}
      <section className="card stack g8" aria-label="Sample jobs">
        <strong>Sample jobs ({r.samples.length})</strong>
        {r.samples.length === 0 ? <span className="small">Nothing to change.</span> : (
          <ul className="stack g8" style={{ listStyle: 'none', margin: 0, padding: 0 }}>
            {r.samples.map((s) => (
              <li key={s.id} className="stack g4" style={{ overflowWrap: 'anywhere' }}>
                <a className="small" href={`/jobs/${s.slug}`} target="_blank" rel="noreferrer"><strong>{s.company}</strong></a>
                {sampleDiff(s).map((d) => <span key={d.field} className="xs">{d.field}: <span className="muted">{d.before}</span> to <strong>{d.after}</strong></span>)}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

export default function JobQuality() {
  const toast = useToast();
  const st = useApi('/api/admin/jobs-quality');
  const [busy, run] = useAction(toast);
  const [live, setLive] = useState(null);
  const [sure, setSure] = useState(false);
  const [safe, setSafe] = useState(false); // titles, cities and work types only (experience later)
  const go = (mode) => run(async () => {
    const path = mode === 'dry' ? '/api/admin/jobs-quality/dry-run' : '/api/admin/jobs-quality/apply';
    const parts = safe ? 'safe' : 'all';
    let body = mode === 'dry' ? { restart: true } : { confirm: 'apply', parts };
    let r = await http(path, { method: 'POST', body });
    setLive(r);
    for (let i = 0; !r.done && i < 500; i += 1) { // the server does a batch at a time and keeps its place
      body = mode === 'dry' ? { restart: false } : { confirm: 'apply', parts };
      r = await http(path, { method: 'POST', body });
      setLive(r);
    }
    setSure(false);
    st.reload();
    return r;
  }, mode === 'dry' ? 'Dry run finished: nothing was written' : safe ? 'Applied titles, cities and work types' : 'Applied');
  return (
    <Loading st={st}>{(d) => {
      const dry = live?.mode === 'dry' ? live : d.dry;
      const applied = live?.mode === 'apply' ? live : d.apply;
      return (
        <div className="stack g12" data-testid="data-quality">
          <section className="card stack g8" aria-label="Data quality">
            <strong>Data quality: careers-site jobs</strong>
            <span className="small muted">Clean titles (the title as posted stays for search), remote or hybrid only when the posting says so, the city the title names, and the years the summary asks for. Dry run writes nothing; Apply writes the same changes and can be run again safely.</span>
            <div className="row g8" style={{ flexWrap: 'wrap' }}>
              <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={() => go('dry')} data-testid="dq-dry">Dry run</button>
              {sure
                ? <><button type="button" className="btn btn-signal btn-sm" disabled={busy} onClick={() => go('apply')} data-testid="dq-apply-yes">Yes, apply to the live jobs</button><button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={() => setSure(false)}>Cancel</button></>
                : <button type="button" className="btn btn-outline btn-sm" disabled={busy || !d.dry?.done} title={d.dry?.done ? '' : 'Do a dry run first'} onClick={() => setSure(true)} data-testid="dq-apply">Apply</button>}
            </div>
            <label className="row g8 small" style={{ alignItems: 'center' }}>
              <input type="checkbox" checked={safe} disabled={busy} onChange={(e) => setSafe(e.target.checked)} data-testid="dq-safe" />
              Apply titles, cities and work types only (leave experience for later)
            </label>
            {sure && <span className="small" role="alert">{safe ? 'This changes titles, cities and work types on the live jobs; experience is left as it is' : `This changes the live jobs${dry ? ` (the dry run found ${num(dry.changed)})` : ''}`}. It is in the audit log.</span>}
          </section>
          {dry ? <><strong>Last dry run</strong><Report r={dry} /></> : <span className="small muted">No dry run yet.</span>}
          {applied && <><strong>{applied.parts === 'safe' ? 'Last apply (titles, cities and work types only)' : 'Last apply'}</strong><Report r={applied} /></>}
        </div>
      );
    }}</Loading>
  );
}
