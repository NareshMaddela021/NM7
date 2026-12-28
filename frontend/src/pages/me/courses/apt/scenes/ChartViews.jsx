// Aptitude scene drawn: chart (bar, line, pie or table, for data interpretation). Shares and angles come from
// compute() (lib/lessons/apt/scenes/charts.js); a focused label is lit.
import { show } from '../../../../../lib/lessons/apt/num';

const TONE_COLORS = ['var(--viz-1)', 'var(--viz-2)', 'var(--viz-3)', '#9b55f2', '#c2410c', '#0369a1', '#a16207', '#be185d', '#4d7c0f', '#6d28d9'];

function Chart({ d }) {
  if (d.type === 'table') {
    return (
      <figure className="ax-stack" data-testid="ax-chart">
        <figcaption className="ax-cap">{d.title}</figcaption>
        <table className="ax-table">
          <thead><tr><th scope="col" />{d.series.map((s) => <th key={s.name} scope="col">{s.name}</th>)}</tr></thead>
          <tbody>{d.labels.map((l, k) => <tr key={l} data-on={l === d.focus || undefined}><th scope="row">{l}</th>{d.series.map((s) => <td key={s.name}>{show(s.values[k])}</td>)}</tr>)}</tbody>
        </table>
      </figure>
    );
  }
  if (d.type === 'pie') {
    const vals = d.series[0].values;
    let at = 0;
    const stops = vals.map((x, k) => { const a = at; at += (360 * x) / d.total; return `${TONE_COLORS[k % TONE_COLORS.length]} ${a}deg ${at}deg`; });
    return (
      <figure className="ax-pierow" data-testid="ax-chart">
        <span className="ax-pie" style={{ background: `conic-gradient(${stops.join(', ')})` }} role="img" aria-label={d.title} />
        <ul className="ax-legend ax-legend-col">
          <li className="ax-cap">{d.title}</li>
          {d.labels.map((l, k) => <li key={l} data-on={l === d.focus || undefined}><i style={{ background: TONE_COLORS[k % TONE_COLORS.length] }} />{l}: {show((100 * vals[k]) / d.total)}%</li>)}
        </ul>
      </figure>
    );
  }
  if (d.type === 'line') {
    const n = d.labels.length;
    const x = (k) => 6 + (88 * k) / Math.max(1, n - 1);
    const y = (v) => 52 - (46 * v) / d.max;
    return (
      <figure className="ax-stack" data-testid="ax-chart">
        <figcaption className="ax-cap">{d.title}</figcaption>
        <svg className="ax-line" viewBox="0 0 100 62" role="img" aria-label={d.title}>
          {d.series.map((s, j) => <polyline key={s.name} points={s.values.map((v, k) => `${x(k)},${y(v)}`).join(' ')} style={{ stroke: TONE_COLORS[j] }} />)}
          {d.series.map((s, j) => s.values.map((v, k) => <circle key={`${s.name}${k}`} cx={x(k)} cy={y(v)} r="1.6" style={{ fill: TONE_COLORS[j] }} />))}
          {d.labels.map((l, k) => <text key={l} x={x(k)} y="60" data-on={l === d.focus || undefined}>{l}</text>)}
        </svg>
        {d.series.length > 1 && <ul className="ax-legend">{d.series.map((s, j) => <li key={s.name}><i style={{ background: TONE_COLORS[j] }} />{s.name}</li>)}</ul>}
      </figure>
    );
  }
  if (d.type === 'mixed') return <Mixed d={d} />;
  return (
    <figure className="ax-stack" data-testid="ax-chart">
      <figcaption className="ax-cap">{d.title}</figcaption>
      <div className="ax-columns">
        {d.labels.map((l, k) => (
          <div key={l} className="ax-col ax-colgroup" data-on={l === d.focus || undefined}>
            <span className="ax-pair">{d.series.map((s, j) => <span key={s.name} className="ax-mbar" style={{ '--h': s.values[k] / d.max, background: TONE_COLORS[j] }} title={`${s.name}: ${show(s.values[k])}`}><b>{show(s.values[k])}</b></span>)}</span>
            <span className="ax-col-l">{l}</span>
          </div>
        ))}
      </div>
      {d.series.length > 1 && <ul className="ax-legend">{d.series.map((s, j) => <li key={s.name}><i style={{ background: TONE_COLORS[j] }} />{s.name}</li>)}</ul>}
    </figure>
  );
}

/** Mixed: the first series as bars, the others as lines with their values, on one scale (Aptitude course part 2). */
function Mixed({ d }) {
  const n = d.labels.length;
  const slot = 88 / n;
  const x = (k) => 8 + slot * (k + 0.5);
  const y = (v) => 52 - (44 * v) / d.max;
  const [bars, ...lines] = d.series;
  return (
    <figure className="ax-stack" data-testid="ax-chart">
      <figcaption className="ax-cap">{d.title}</figcaption>
      <svg className="ax-line ax-mixed" viewBox="0 0 100 62" role="img" aria-label={d.title}>
        {bars.values.map((v, k) => <rect key={d.labels[k]} x={x(k) - slot * 0.3} y={y(v)} width={slot * 0.6} height={52 - y(v)} style={{ fill: TONE_COLORS[0], stroke: 'none' }} />)}
        {bars.values.map((v, k) => <text key={`b${d.labels[k]}`} x={x(k)} y={y(v) - 1.2} className="ax-val">{show(v)}</text>)}
        {lines.map((s, j) => <polyline key={s.name} points={s.values.map((v, k) => `${x(k)},${y(v)}`).join(' ')} style={{ stroke: TONE_COLORS[j + 1] }} />)}
        {lines.map((s, j) => s.values.map((v, k) => <circle key={`${s.name}${k}`} cx={x(k)} cy={y(v)} r="1.6" style={{ fill: TONE_COLORS[j + 1] }} />))}
        {lines.map((s) => s.values.map((v, k) => <text key={`v${s.name}${k}`} x={x(k) + 2.4} y={y(v) - 2} className="ax-val">{show(v)}</text>))}
        {d.labels.map((l, k) => <text key={l} x={x(k)} y="60">{l}</text>)}
      </svg>
      <ul className="ax-legend">{d.series.map((s, j) => <li key={s.name}><i style={{ background: TONE_COLORS[j] }} />{s.name}{j ? ' (line)' : ' (bars)'}</li>)}</ul>
    </figure>
  );
}

export const VIEWS = { chart: Chart };
