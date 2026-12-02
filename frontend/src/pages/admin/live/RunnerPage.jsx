// Admin -> Code runner (Code Playground step B): Nm7's own runner server for C, C++, Java, Go and Node. The switch
// (default OFF), runs a minute / a day per person, whether each Render env var is set (never the value), "Check the
// runner now", a test run per language (works while the switch is off), the queue right now, runs per language,
// errors, average time and the estimated monthly cost, for the last 30 days. /api/admin/runner;
// set-up steps: docs/playground/runner-setup.md
import { useEffect, useState } from 'react';
import { useToast } from '../../../components/ui';
import { Hero } from './SetupKit';
import { Loading, http, useAction, useApi } from './common';
import { STATE_TEXT, costText, errorLabel, msText } from './runnerText';

/** The last 30 days: the queue now, runs per language, errors, average time and the estimated cost. */
export function RunnerNumbers({ n }) {
  return (
    <section className="card stack g12" aria-labelledby="rn-h2" data-testid="rn-numbers">
      <h2 id="rn-h2" className="h3" style={{ margin: 0 }}>Last {n.days} days</h2>
      <p className="small" style={{ margin: 0 }} data-testid="rn-queue">Queue now: {n.queue.running} running, {n.queue.waiting} waiting (at most {n.queue.concurrent} at once and {n.queue.maxWaiting} waiting; {n.queue.rejected} turned away as busy since the last restart).</p>
      <p className="small" style={{ margin: 0 }}>Runs: {n.total} ({n.last24h} in the last 24 hours) · average time {msText(n.avgMs)} · program errors {n.programErrors} · runner errors {n.runnerErrors}</p>
      <div style={{ overflowX: 'auto' }}>
        <table className="table small" data-testid="rn-langs"><thead><tr><th scope="col">Language</th><th scope="col">Runs</th><th scope="col">Average time</th></tr></thead>
          <tbody>{n.languages.map((l) => <tr key={l.key}><td>{l.label}</td><td>{l.runs}</td><td>{msText(l.avgMs)}</td></tr>)}</tbody></table>
      </div>
      {n.errors.length > 0 ? <ul className="small" style={{ margin: 0, paddingLeft: 18 }} data-testid="rn-errors">{n.errors.map((e) => <li key={`${e.status}-${e.kind}`}>{errorLabel(e)}: {e.count}</li>)}</ul> : <p className="small muted" style={{ margin: 0 }}>No errors.</p>}
      <p className="small" style={{ margin: 0 }} data-testid="rn-cost">Estimated cost: {costText(n.cost)}</p>
    </section>
  );
}

export function LiveCodeRunner() {
  const st = useApi('/api/admin/runner');
  const toast = useToast();
  const [busy, run] = useAction(toast);
  const [f, setF] = useState(null);
  const [health, setHealth] = useState(null);
  const [test, setTest] = useState(null);
  useEffect(() => { if (st.data) setF({ ...st.data.settings }); }, [st.data]);
  return (
    <div className="stack g16">
      <Hero icon="{ }" title="Code runner" sub="Runs C, C++, Java, Go and Node for the code playground on Nm7’s own server, never on this API server. Each run gets a fresh sandbox with no internet, 10 seconds and 256 MB." />
      <Loading st={st}>{(d) => {
        if (!f) return null;
        const n = d.numbers;
        const save = () => run(async () => { await http('/api/admin/runner', { method: 'PUT', body: f }); st.reload(); }, 'Saved');
        return (
          <>
            <section className="card stack g12" aria-labelledby="rn-h1" data-testid="rn-settings">
              <h2 id="rn-h1" className="h3" style={{ margin: 0 }}>Switch and limits</h2>
              <span className={`mchip ${d.state === 'ready' ? 'mchip-ok' : d.state === 'off' ? 'mchip-neutral' : 'mchip-warn'}`} role="status" style={{ whiteSpace: 'normal', alignSelf: 'flex-start' }} data-testid="rn-state">{STATE_TEXT[d.state]}</span>
              <label className="row g8 small" style={{ minHeight: 44, alignItems: 'center' }}><input type="checkbox" checked={f.on} onChange={(e) => setF({ ...f, on: e.target.checked })} data-testid="rn-on" />Let people run C, C++, Java, Go and Node (off by default)</label>
              <div className="row g8" style={{ flexWrap: 'wrap' }}>
                {[['runsPerMinute', 'Runs a minute (per person)'], ['runsPerDay', 'Runs a day (per person)']].map(([k, label]) => (
                  <div key={k} className="field" style={{ flex: '1 1 180px' }}><label className="label" htmlFor={`rn-${k}`}>{label}</label>
                    <input id={`rn-${k}`} type="number" className="input" min={d.bounds[k][0]} max={d.bounds[k][1]} value={f[k]} onChange={(e) => setF({ ...f, [k]: Number(e.target.value) })} data-testid={`rn-${k}`} />
                    <span className="xs muted">{d.bounds[k][0]}–{d.bounds[k][1]}</span></div>
                ))}
              </div>
              <div><button type="button" className="btn btn-outline" style={{ minHeight: 44 }} disabled={busy} onClick={save} data-testid="rn-save">Save</button></div>
              <div className="stack g4"><span className="label">Render &gt; nm7 API &gt; Environment</span>
                <ul className="small" style={{ margin: 0, paddingLeft: 18 }}>{Object.entries(d.keys).map(([k, v]) => <li key={k}><code>{k}</code>: {v ? 'set' : 'not set'}</li>)}</ul>
                <span className="xs muted">How to set up the server: docs/playground/runner-setup.md in the repository. Run records (language, time, result; never the code) are kept {d.recordDays} days.</span></div>
              <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
                <button type="button" className="btn btn-outline" style={{ minHeight: 44 }} disabled={busy} onClick={() => run(async () => setHealth(await http('/api/admin/runner/health', { method: 'POST' })))} data-testid="rn-health">Check the runner now</button>
                {health && <span className="small" role="status" data-testid="rn-health-out">{health.ok ? `Up · ${health.detail}${health.runtimes?.length ? `: ${health.runtimes.join(', ')}` : ''}` : `Not reachable · ${health.detail}`}</span>}
              </div>
              <div className="row g8" style={{ flexWrap: 'wrap', alignItems: 'center' }}>
                <span className="small">Test run:</span>
                {n.languages.map((l) => <button key={l.key} type="button" className="btn btn-ghost btn-sm" style={{ minHeight: 44 }} disabled={busy || d.state === 'not_set_up'} onClick={() => run(async () => setTest({ label: l.label, ...(await http('/api/admin/runner/test', { method: 'POST', body: { language: l.key } })) }))} data-testid={`rn-test-${l.key}`}>{l.label}</button>)}
                {test && <span className="small" role="status" data-testid="rn-test-out">{test.label}: {test.passed ? `works (${msText(test.totalMs)})` : `${test.status} ${test.stderr || test.compileOutput || ''}`.trim()}</span>}
              </div>
            </section>
            <RunnerNumbers n={n} />
          </>
        );
      }}</Loading>
    </div>
  );
}
