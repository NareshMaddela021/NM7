// Data interpretation: a question's table as a real <table>, and its bar / line / pie chart drawn as inline SVG from
// the data in the page (no images, no chart library). Every chart has role="img" with a short summary for screen
// readers, a visually hidden table with every value, and the values printed on the chart so they can be read exactly.
const COLORS = ['#2563EB', '#16A34A', '#D97706', '#9333EA', '#DC2626', '#0891B2', '#DB2777', '#65A30D'];
const W = 360;
const H = 220;
const PAD = { l: 44, r: 12, t: 16, b: 36 };

const num = (v) => (typeof v === 'number' ? v.toLocaleString('en-IN') : String(v ?? ''));
/** The top of the value axis: a round number at or above max, so 4 grid lines fall on easy values. */
export function niceMax(max) {
  if (!(max > 0)) return 1;
  const raw = max / 4;
  const p = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 1.5, 2, 2.5, 5, 10].map((m) => m * p).find((s) => s >= raw);
  return step * 4;
}

/** "Bar chart: Runs in five matches. 5 values, M1 to M5, one series. Every value is in the table that follows." */
export function chartSummary(c) {
  const kind = { bar: 'Bar chart', line: 'Line chart', pie: 'Pie chart' }[c.type] || 'Chart';
  const series = c.series.length > 1 ? `${c.series.length} series: ${c.series.map((s) => s.name).join(', ')}` : 'one series';
  return `${kind}: ${c.title}. ${c.labels.length} values, ${c.labels[0]} to ${c.labels[c.labels.length - 1]}, ${series}. Every value is in the table that follows.`;
}

export function DataTable({ table, hidden = false }) {
  return (
    <div className={hidden ? 'sr-only' : 'ap-table-wrap'}>
      <table className="ap-table">
        {table.caption && <caption>{table.caption}</caption>}
        <thead><tr>{table.columns.map((c) => <th key={c} scope="col">{c}</th>)}</tr></thead>
        <tbody>
          {table.rows.map((r, i) => (
            <tr key={i}>{r.map((v, k) => (k === 0 ? <th key={k} scope="row">{num(v)}</th> : <td key={k}>{num(v)}</td>))}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Axes({ top, labelsX, xLabel, yLabel }) {
  const ticks = [0, 1, 2, 3, 4].map((k) => (top / 4) * k);
  const y = (v) => H - PAD.b - (v / top) * (H - PAD.t - PAD.b);
  return (
    <g className="ap-axes">
      {ticks.map((v) => (
        <g key={v}>
          <line x1={PAD.l} x2={W - PAD.r} y1={y(v)} y2={y(v)} stroke="currentColor" strokeOpacity={v ? 0.12 : 0.4} />
          <text x={PAD.l - 6} y={y(v) + 4} textAnchor="end" fontSize="10" fill="currentColor">{num(v)}</text>
        </g>
      ))}
      {labelsX.map(([x, l]) => <text key={l} x={x} y={H - PAD.b + 14} textAnchor="middle" fontSize="10" fill="currentColor">{l}</text>)}
      {xLabel && <text x={(PAD.l + W - PAD.r) / 2} y={H - 4} textAnchor="middle" fontSize="10" fill="currentColor" opacity="0.75">{xLabel}</text>}
      {yLabel && <text x={10} y={PAD.t - 4} fontSize="10" fill="currentColor" opacity="0.75">{yLabel}</text>}
    </g>
  );
}

function Bars({ c }) {
  const top = niceMax(Math.max(...c.series.flatMap((s) => s.values)));
  const slot = (W - PAD.l - PAD.r) / c.labels.length;
  const bw = Math.min(36, (slot * 0.7) / c.series.length);
  const y = (v) => H - PAD.b - (v / top) * (H - PAD.t - PAD.b);
  const cx = (i) => PAD.l + slot * i + slot / 2;
  return (
    <>
      <Axes top={top} labelsX={c.labels.map((l, i) => [cx(i), l])} xLabel={c.xLabel} yLabel={c.yLabel} />
      {c.series.map((s, k) => s.values.map((v, i) => {
        const x = cx(i) - (bw * c.series.length) / 2 + bw * k;
        return (
          <g key={`${k}-${i}`}>
            <rect x={x} y={y(v)} width={bw - 2} height={Math.max(0, H - PAD.b - y(v))} fill={COLORS[k % COLORS.length]} rx="2" />
            <text x={x + (bw - 2) / 2} y={y(v) - 3} textAnchor="middle" fontSize="9" fill="currentColor">{num(v)}</text>
          </g>
        );
      }))}
    </>
  );
}

function Lines({ c }) {
  const top = niceMax(Math.max(...c.series.flatMap((s) => s.values)));
  const step = (W - PAD.l - PAD.r - 24) / Math.max(1, c.labels.length - 1);
  const x = (i) => PAD.l + 12 + step * i;
  const y = (v) => H - PAD.b - (v / top) * (H - PAD.t - PAD.b);
  return (
    <>
      <Axes top={top} labelsX={c.labels.map((l, i) => [x(i), l])} xLabel={c.xLabel} yLabel={c.yLabel} />
      {c.series.map((s, k) => (
        <g key={s.name}>
          <polyline fill="none" stroke={COLORS[k % COLORS.length]} strokeWidth="2.5" strokeDasharray={k % 2 ? '6 4' : undefined} points={s.values.map((v, i) => `${x(i)},${y(v)}`).join(' ')} />
          {s.values.map((v, i) => (
            <g key={i}>
              <circle cx={x(i)} cy={y(v)} r="3.5" fill={COLORS[k % COLORS.length]} />
              <text x={x(i)} y={y(v) + (k % 2 ? 14 : -7)} textAnchor="middle" fontSize="9" fill="currentColor">{num(v)}</text>
            </g>
          ))}
        </g>
      ))}
    </>
  );
}

function Pie({ c }) {
  const vals = c.series[0].values;
  const sum = vals.reduce((a, b) => a + b, 0) || 1;
  const r = 80;
  const cx = W / 2;
  const cy = H / 2;
  let a0 = -Math.PI / 2;
  return vals.map((v, i) => {
    const a1 = a0 + (v / sum) * Math.PI * 2;
    const mid = (a0 + a1) / 2;
    const large = a1 - a0 > Math.PI ? 1 : 0;
    const p = (a) => `${cx + r * Math.cos(a)},${cy + r * Math.sin(a)}`;
    const d = vals.length === 1 ? `M ${cx - r},${cy} a ${r},${r} 0 1,0 ${2 * r},0 a ${r},${r} 0 1,0 ${-2 * r},0` : `M ${cx},${cy} L ${p(a0)} A ${r},${r} 0 ${large} 1 ${p(a1)} Z`;
    a0 = a1;
    return (
      <g key={c.labels[i]}>
        <path d={d} fill={COLORS[i % COLORS.length]} stroke="var(--card, #fff)" strokeWidth="1.5" />
        <text x={cx + (r + 14) * Math.cos(mid)} y={cy + (r + 14) * Math.sin(mid) + 3} textAnchor={Math.cos(mid) >= 0 ? 'start' : 'end'} fontSize="10" fill="currentColor">{num(v)}{c.unit === '%' ? '%' : ''}</text>
      </g>
    );
  });
}

export function Chart({ chart: c }) {
  const table = {
    caption: `${c.title}${c.unit && c.unit !== '%' ? ` (${c.unit})` : ''}`,
    columns: [c.xLabel || 'Item', ...c.series.map((s) => (c.type === 'pie' && c.unit === '%' ? `${s.name} (%)` : s.name))],
    rows: c.labels.map((l, i) => [l, ...c.series.map((s) => s.values[i])]),
  };
  const legend = c.type === 'pie' ? c.labels.map((l, i) => [l, `${num(c.series[0].values[i])}${c.unit === '%' ? '%' : ''}`]) : c.series.length > 1 ? c.series.map((s) => [s.name, '']) : [];
  return (
    <figure className="ap-chart" data-testid={`ap-chart-${c.type}`}>
      <figcaption className="small" style={{ fontWeight: 700 }}>{c.title}</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={chartSummary(c)} focusable="false">
        {c.type === 'bar' ? <Bars c={c} /> : c.type === 'line' ? <Lines c={c} /> : <Pie c={c} />}
      </svg>
      {legend.length > 0 && (
        <ul className="ap-legend" aria-hidden="true">
          {legend.map(([name, v], i) => <li key={name}><span className="ap-swatch" style={{ background: COLORS[i % COLORS.length] }} />{name}{v && <span className="muted"> {v}</span>}</li>)}
        </ul>
      )}
      <DataTable table={table} hidden />
    </figure>
  );
}

/** The data of a DI question: { table } and / or { chart }. */
export default function DataView({ data }) {
  if (!data) return null;
  return (
    <div className="stack g12">
      {data.table && <DataTable table={data.table} />}
      {data.chart && <Chart chart={data.chart} />}
    </div>
  );
}
