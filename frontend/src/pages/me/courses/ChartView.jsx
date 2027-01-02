// A step-through's graph (lib/gecourse/frames.js step.chart, the "chart" view of DsaScene.jsx): bars or a line drawn
// as a small SVG from the step's own numbers, one colour per series, with the value on every bar or point, an optional
// level line (the alarm line at 0.2) and a legend when there is more than one series. The Stage puts the code on the
// left and this graph on the right (stacked on phones). Screen readers get every number in the label.
//   { kind: 'chart', chart: 'bars' | 'line', name, labels: [...], series: [{ name, values }], line?: { name, value } }

const W = 360;
const H = 200;
const PAD = { l: 8, r: 8, t: 22, b: 30 };
const COLORS = ['var(--viz-1, #5b5bd6)', 'var(--viz-2, #f59e0b)', 'var(--viz-3, #10b981)'];
const show = (v) => (Number.isInteger(v) ? String(v) : String(Math.round(v * 100) / 100));

/** The numbers in words: "Jan 2.6, Mar 3.0 ..." per series, then the level line. */
export function chartLabel(v) {
  const parts = (v.series || []).map((s) => `${s.name}: ${(v.labels || []).map((l, k) => `${l} ${show(s.values[k])}`).join(', ')}`);
  if (v.line) parts.push(`${v.line.name}: ${show(v.line.value)}`);
  return `${v.name}. ${parts.join('. ')}`;
}

export function ChartView({ v }) {
  const labels = v.labels || [];
  const series = v.series || [];
  const all = [...series.flatMap((s) => s.values), ...(v.line ? [v.line.value] : [])];
  const top = Math.max(...all, 0) || 1;
  const low = Math.min(0, ...all);
  const iw = W - PAD.l - PAD.r;
  const ih = H - PAD.t - PAD.b;
  const y = (n) => PAD.t + ih - ((n - low) / (top - low)) * ih;
  const slot = iw / Math.max(labels.length, 1);
  const cx = (k) => PAD.l + slot * k + slot / 2;
  const bw = Math.min(34, (slot * 0.7) / Math.max(series.length, 1));
  return (
    <figure className="dx-view dx-chart" data-testid="dx-chart" data-chart={v.chart}>
      <figcaption className="dx-name">{v.name}</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={chartLabel(v)} className="dx-chart-svg">
        <line x1={PAD.l} x2={W - PAD.r} y1={y(0)} y2={y(0)} className="dx-chart-axis" />
        {v.chart === 'line'
          ? series.map((s, j) => (
            <g key={s.name} style={{ color: COLORS[j % COLORS.length] }}>
              <polyline fill="none" stroke="currentColor" strokeWidth="2.5" points={s.values.map((n, k) => `${cx(k)},${y(n)}`).join(' ')} />
              {s.values.map((n, k) => (
                <g key={k}>
                  <circle cx={cx(k)} cy={y(n)} r="3.5" fill="currentColor" />
                  <text x={cx(k)} y={y(n) - 7} textAnchor="middle" className="dx-chart-val">{show(n)}</text>
                </g>
              ))}
            </g>
          ))
          : series.map((s, j) => (
            <g key={s.name} style={{ color: COLORS[j % COLORS.length] }}>
              {s.values.map((n, k) => {
                const x = cx(k) - (bw * series.length) / 2 + bw * j;
                return (
                  <g key={k}>
                    <rect x={x + 1} width={bw - 2} y={Math.min(y(n), y(0))} height={Math.max(1, Math.abs(y(0) - y(n)))} fill="currentColor" rx="3" />
                    <text x={x + bw / 2} y={Math.min(y(n), y(0)) - 4} textAnchor="middle" className="dx-chart-val">{show(n)}</text>
                  </g>
                );
              })}
            </g>
          ))}
        {v.line && (
          <g className="dx-chart-level">
            <line x1={PAD.l} x2={W - PAD.r} y1={y(v.line.value)} y2={y(v.line.value)} strokeDasharray="5 4" />
            <text x={W - PAD.r} y={y(v.line.value) - 4} textAnchor="end" className="dx-chart-val">{v.line.name}</text>
          </g>
        )}
        {labels.map((l, k) => <text key={k} x={cx(k)} y={H - 10} textAnchor="middle" className="dx-chart-lab">{l}</text>)}
      </svg>
      {series.length > 1 && (
        <ul className="dx-chart-keys" aria-hidden="true">
          {series.map((s, j) => <li key={s.name}><i style={{ background: COLORS[j % COLORS.length] }} />{s.name}</li>)}
        </ul>
      )}
    </figure>
  );
}
