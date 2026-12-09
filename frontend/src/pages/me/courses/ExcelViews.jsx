// nm7 Courses, Excel for data analysts (E3): the pictures drawn under the sheet for chapters 9 to 11, one per
// snapshot view kind (lib/excel/scenes.js records them, excelViews.js registers them): the pivot table's field wells
// with the source rows dropping into buckets and the slicer, charts that draw themselves from a range (column, bar,
// line, pie, combo), sparklines, dashboard number cards and Goal Seek's tries. nm7's own design (tokens and the sheet's
// reference colours), plain SVG, no chart library. Every number shown comes from the recorded snapshot. Phones: each
// picture fits the width (SVG viewBox) or wraps; prefers-reduced-motion turns the movement off (excel.css).
import { IcCheck, IcTarget } from '../../../components/icons';

const W = 560;
const H = 260;

/** Round tick steps: 0 to a nice top in 4 steps (1, 2, 2.5 or 5 times a power of ten). */
export function niceScale(max, min = 0) {
  const lo = Math.min(0, min);
  const span = Math.max(1e-9, Math.max(max, 0) - lo);
  const raw = span / 4;
  const p = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * p).find((s) => s >= raw);
  const bottom = Math.floor(lo / step) * step;
  const top = Math.max(step, Math.ceil(Math.max(max, 0) / step) * step);
  const ticks = [];
  for (let v = bottom; v <= top + step / 2; v += step) ticks.push(Number(v.toPrecision(12)));
  return { bottom, top, ticks };
}

const short = (n) => {
  const a = Math.abs(n);
  if (a >= 1e7) return `${Number((n / 1e7).toFixed(1))}Cr`;
  if (a >= 1e5) return `${Number((n / 1e5).toFixed(1))}L`;
  if (a >= 1e3) return `${Number((n / 1e3).toFixed(1))}k`;
  if (a > 0 && a < 1) return `${Math.round(n * 100)}%`;
  return String(Number(n.toFixed(2)));
};

/** What a screen reader hears for a chart: its type, title and every value drawn. */
export function chartWords(v) {
  const n = v.drawn;
  const parts = v.series.map((s) => `${s.name}: ${v.labels.slice(0, n).map((l, k) => `${l} ${s.texts[k]}`).join(', ')}`);
  return `${v.type} chart${v.title ? `, ${v.title}` : ''}. ${parts.join('. ')}`;
}

function Axes({ scale, x0, x1, y, side = 'left' }) {
  return scale.ticks.map((t) => (
    <g key={`${side}${t}`}>
      {side === 'left' && <line x1={x0} x2={x1} y1={y(t)} y2={y(t)} className="xl-ch-grid" />}
      <text x={side === 'left' ? x0 - 6 : x1 + 6} y={y(t) + 4} textAnchor={side === 'left' ? 'end' : 'start'} className="xl-ch-tick">{short(t)}</text>
    </g>
  ));
}

function Cartesian({ v }) {
  const right = v.series.some((s) => s.axis === 'right');
  const L = 52; const R = right ? W - 52 : W - 16; const T = 14; const B = H - 46;
  const leftS = v.series.filter((s) => s.axis !== 'right');
  const rightS = v.series.filter((s) => s.axis === 'right');
  const all = (list) => list.flatMap((s) => s.values);
  const sl = niceScale(Math.max(0, ...all(leftS)), Math.min(0, ...all(leftS)));
  const sr = rightS.length ? niceScale(Math.max(0, ...all(rightS)), Math.min(0, ...all(rightS))) : null;
  const yOf = (s) => (val) => B - ((val - s.bottom) / (s.top - s.bottom)) * (B - T);
  const n = v.labels.length;
  const band = (R - L) / Math.max(1, n);
  const cols = v.series.filter((s) => s.as === 'column');
  const lines = v.series.filter((s) => s.as === 'line');
  const bw = Math.min(46, (band * 0.7) / Math.max(1, cols.length));
  const cx = (k) => L + band * k + band / 2;
  return (
    <>
      <Axes scale={sl} x0={L} x1={R} y={yOf(sl)} />
      {sr && <Axes scale={sr} x0={L} x1={R} y={yOf(sr)} side="right" />}
      <line x1={L} x2={R} y1={yOf(sl)(0)} y2={yOf(sl)(0)} className="xl-ch-axis" />
      {v.labels.map((l, k) => <text key={l + k} x={cx(k)} y={B + 18} textAnchor="middle" className="xl-ch-lab">{l.length > 9 ? `${l.slice(0, 8)}.` : l}</text>)}
      {cols.map((s, j) => s.values.slice(0, v.drawn).map((val, k) => {
        const y = yOf(sl);
        const top = Math.min(y(val), y(0));
        const x = cx(k) - (bw * cols.length) / 2 + j * bw;
        return <rect key={`${s.name}${k}`} x={x + 1} y={top} width={bw - 2} height={Math.max(1, Math.abs(y(0) - y(val)))} rx="3" className={`xl-ch-bar xl-c${s.c % 6}`} data-testid="xl-ch-bar" />;
      }))}
      {lines.map((s) => {
        const y = s.axis === 'right' ? yOf(sr) : yOf(sl);
        const pts = s.values.slice(0, v.drawn).map((val, k) => [cx(k), y(val)]);
        return (
          <g key={s.name} className={`xl-c${s.c % 6}`}>
            {pts.length > 1 && <polyline points={pts.map((p) => p.join(',')).join(' ')} className="xl-ch-line" />}
            {pts.map(([x, yy], k) => <circle key={k} cx={x} cy={yy} r="4.5" className="xl-ch-dot" data-testid="xl-ch-dot" />)}
          </g>
        );
      })}
    </>
  );
}

function Bars({ v }) {
  const L = 96; const R = W - 24; const T = 10; const B = H - 30;
  const s0 = v.series;
  const sc = niceScale(Math.max(0, ...s0.flatMap((s) => s.values)));
  const n = v.labels.length;
  const band = (B - T) / Math.max(1, n);
  const bh = Math.min(26, (band * 0.7) / s0.length);
  const x = (val) => L + ((val - sc.bottom) / (sc.top - sc.bottom)) * (R - L);
  return (
    <>
      {sc.ticks.map((t) => <g key={t}><line x1={x(t)} x2={x(t)} y1={T} y2={B} className="xl-ch-grid" /><text x={x(t)} y={B + 16} textAnchor="middle" className="xl-ch-tick">{short(t)}</text></g>)}
      {v.labels.map((l, k) => <text key={l + k} x={L - 8} y={T + band * k + band / 2 + 4} textAnchor="end" className="xl-ch-lab">{l.length > 12 ? `${l.slice(0, 11)}.` : l}</text>)}
      {s0.map((s, j) => s.values.slice(0, v.drawn).map((val, k) => (
        <rect key={`${s.name}${k}`} x={L} y={T + band * k + band / 2 - (bh * s0.length) / 2 + j * bh} width={Math.max(1, x(val) - L)} height={bh - 2} rx="3" className={`xl-ch-hbar xl-c${s.c % 6}`} data-testid="xl-ch-bar" />
      )))}
    </>
  );
}

function Pie({ v }) {
  const s = v.series[0];
  const total = s.values.reduce((a, b) => a + b, 0) || 1;
  const cx = 130; const cy = H / 2; const r = 100;
  let a0 = -Math.PI / 2;
  const slices = s.values.map((val, k) => {
    const a1 = a0 + (val / total) * Math.PI * 2;
    const big = a1 - a0 > Math.PI ? 1 : 0;
    const p = (a) => `${cx + r * Math.cos(a)},${cy + r * Math.sin(a)}`;
    const d = val >= total ? `M${cx - r},${cy}A${r},${r} 0 1 1 ${cx + r},${cy}A${r},${r} 0 1 1 ${cx - r},${cy}Z` : `M${cx},${cy}L${p(a0)}A${r},${r} 0 ${big} 1 ${p(a1)}Z`;
    a0 = a1;
    return { d, k, pct: Math.round((val / total) * 1000) / 10 };
  });
  return (
    <>
      {slices.slice(0, v.drawn).map((sl) => <path key={sl.k} d={sl.d} className={`xl-ch-slice xl-c${sl.k % 6}`} data-testid="xl-ch-slice" />)}
      {v.labels.slice(0, v.drawn).map((l, k) => (
        <g key={l + k} className={`xl-c${k % 6}`}>
          <rect x={268} y={24 + k * 30} width="14" height="14" rx="3" fill="currentColor" />
          <text x={290} y={36 + k * 30} className="xl-ch-leg">{l}: {s.texts[k]} ({slices[k].pct}%)</text>
        </g>
      ))}
    </>
  );
}

export function ChartView({ view: v, t }) {
  const legend = v.type !== 'pie' && v.series.length > 1;
  return (
    <figure className="xl-chart" data-testid="xl-chart" data-type={v.type} data-drawn={v.drawn}>
      <figcaption className="xl-h"><span>{v.title || t('xl.chart')}</span><span className="xl-trk-cell">{t('xl.chartFrom', { r: v.range })}</span></figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={chartWords(v)} className="xl-ch-svg">
        {v.type === 'pie' ? <Pie v={v} /> : v.type === 'bar' ? <Bars v={v} /> : <Cartesian v={v} />}
      </svg>
      {legend && (
        <ul className="xl-ch-legend">
          {v.series.map((s) => <li key={s.name} className={`xl-c${s.c % 6}`}><span className="xl-ch-key" data-as={s.as} />{s.name}{s.axis === 'right' ? ` (${t('xl.rightAxis')})` : ''}</li>)}
        </ul>
      )}
    </figure>
  );
}

export function PivotView({ view: v, t }) {
  const wells = [['xl.pvFilters', v.wells.filter], ['xl.pvCols', v.wells.cols], ['xl.pvRows', v.wells.rows], ['xl.pvValues', v.wells.values]];
  return (
    <section className="xl-pv" aria-label={t('xl.pvFields')} data-testid="xl-pivot">
      <h3 className="xl-h">{t('xl.pvFields')}<span className="xl-trk-cell">{t('xl.pvAt', { r: v.src, c: v.at })}</span></h3>
      <div className="xl-pv-wells">
        {wells.map(([k, val]) => (
          <div key={k} className="xl-pv-well" data-empty={!val || undefined}>
            <span className="xs muted">{t(k)}</span>
            {val ? <span className="xl-pv-chip" data-testid={`xl-pv-${k.slice(5).toLowerCase()}`}>{val}</span> : <span className="xs muted">{t('xl.pvNone')}</span>}
          </div>
        ))}
      </div>
      {v.slicer && (
        <div className="xl-slicer" role="group" aria-label={t('xl.slicer', { f: v.slicer.field })} data-testid="xl-slicer">
          <span className="xs xl-slicer-h">{t('xl.slicer', { f: v.slicer.field })}</span>
          {v.slicer.items.map((it) => <span key={it.t} className="xl-slicer-b" data-on={it.on || undefined} aria-pressed={it.on}>{it.t}</span>)}
        </div>
      )}
      {v.buckets && (
        <div className="stack g8">
          <span className="xs muted">{v.done ? t('xl.pvDone') : t('xl.pvDrop')}</span>
          <ol className="xl-buckets">
            {v.buckets.map((b) => (
              <li key={b.k} className="xl-bucket" data-now={v.drop?.k === b.k || undefined} data-testid="xl-bucket">
                {v.drop?.k === b.k && <span className="xl-drop xs" key={v.drop.row}>{t('xl.pvRow', { n: v.drop.row })}</span>}
                <strong className="small">{b.k}</strong>
                <span className="xl-bucket-dots" aria-label={t('xl.pvRowsIn', { n: b.n })}>{Array.from({ length: b.n }, (_, k) => <i key={k} />)}</span>
                <span className="xl-bucket-v">{b.v}</span>
              </li>
            ))}
          </ol>
        </div>
      )}
    </section>
  );
}

function Spark({ r, type }) {
  const w = 120; const h = 30;
  const max = Math.max(...r.values); const min = Math.min(...r.values);
  const y = (val) => (max === min ? h / 2 : h - 4 - ((val - min) / (max - min)) * (h - 8));
  const x = (k) => 4 + (k * (w - 8)) / Math.max(1, r.values.length - 1);
  if (type === 'column') {
    const bw = (w - 8) / r.values.length;
    const base = Math.min(0, min);
    const yc = (val) => h - 2 - ((val - base) / ((max - base) || 1)) * (h - 6);
    return <svg viewBox={`0 0 ${w} ${h}`} className="xl-spark" aria-hidden="true">{r.values.map((val, k) => <rect key={k} x={4 + k * bw + 1} y={yc(val)} width={bw - 2} height={h - 2 - yc(val)} className={k === r.hi ? 'xl-sp-hi' : k === r.lo ? 'xl-sp-lo' : 'xl-sp-bar'} />)}</svg>;
  }
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="xl-spark" aria-hidden="true">
      <polyline points={r.values.map((val, k) => `${x(k)},${y(val)}`).join(' ')} className="xl-sp-line" />
      <circle cx={x(r.hi)} cy={y(r.values[r.hi])} r="3" className="xl-sp-hi" />
      <circle cx={x(r.lo)} cy={y(r.values[r.lo])} r="3" className="xl-sp-lo" />
    </svg>
  );
}

export function SparkView({ view: v, t }) {
  return (
    <section className="xl-sparks" data-testid="xl-sparks">
      <h3 className="xl-h">{t('xl.sparks', { c: v.in })}<span className="xl-trk-cell">{t('xl.chartFrom', { r: v.range })}</span></h3>
      <ul>
        {v.rows.map((r) => (
          <li key={r.cell} data-testid="xl-spark-row">
            <span className="xl-trk-cell">{r.cell}</span>
            <span className="small xl-sp-label">{r.label}</span>
            <Spark r={r} type={v.type} />
            <span className="xs muted">{t('xl.spHiLo', { hi: r.values[r.hi], lo: r.values[r.lo] })}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

export function KpiView({ view: v, t }) {
  return (
    <section className="xl-kpis" aria-label={t('xl.kpis')} data-testid="xl-kpis">
      {v.cards.map((c) => (
        <div key={c.cell} className="xl-kpi" data-testid="xl-kpi">
          <span className="xs muted">{c.label}</span>
          <strong className="xl-kpi-v">{c.v}</strong>
          <span className="xl-trk-cell">{c.cell}</span>
        </div>
      ))}
    </section>
  );
}

export function GoalView({ view: v, t }) {
  return (
    <section className="xl-goal" aria-label={t('xl.goal')} data-testid="xl-goal">
      <h3 className="xl-h"><IcTarget size={16} />{t('xl.goal')}</h3>
      <dl className="xl-goal-form">
        <div><dt className="xs muted">{t('xl.goalSet')}</dt><dd>{v.set}</dd></div>
        <div><dt className="xs muted">{t('xl.goalTo')}</dt><dd>{v.to}</dd></div>
        <div><dt className="xs muted">{t('xl.goalBy')}</dt><dd>{v.by}</dd></div>
      </dl>
      {v.tries.length > 0 && (
        <ol className="xl-goal-tries">
          {v.tries.map((x, k) => (
            <li key={k} data-last={v.done && k === v.tries.length - 1 ? true : undefined}>
              <span className="xs muted">{v.done && k === v.tries.length - 1 ? t('xl.goalDone') : t('xl.goalTry', { n: k + 1 })}</span>
              <code>{v.by} = {x.x}</code>
              <span className="small">{t('xl.goalGives', { c: v.set, v: x.y })}</span>
              {v.done && k === v.tries.length - 1 && <IcCheck size={16} label={t('xl.goalDone')} />}
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
