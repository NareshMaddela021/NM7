// College Dashboard readiness parts (Plan C, C2), on Org > Dashboard above the resume numbers: six key numbers, the
// department x skill grid (pick a department to filter the whole page), the ready bar and the 8-week trend. The
// server (GET …/readiness/dashboard?group=&batch=&dept=) counts only students who share with the college, inside the
// viewer's groups; this file only draws what it sends. Colours always come with the number and a legend.
import { useState } from 'react';
import { IcChart, IcCheckCircle, IcClock, IcFlag, IcSpark, IcStar, IcTarget, IcUsers } from '../../components/icons';
import { ct } from './collegeReadinessStrings';
import '../../styles/college-readiness.css';

export const BAND_KEYS = ['starting', 'building', 'on_track', 'ready'];
export const STATUS_KEYS = ['ready', 'almost', 'needs_work', 'at_risk', 'no_data'];
const SKILLS = ['aptitude', 'coding', 'sql', 'resume', 'interview', 'overall'];

/** The readiness query string for these filters (empty values left out). */
export function readinessQuery({ group, batch, dept } = {}) {
  const q = new URLSearchParams();
  if (group) q.set('group', group);
  if (batch) q.set('batch', String(batch));
  if (dept) q.set('dept', dept);
  const s = q.toString();
  return s ? `?${s}` : '';
}

/** The filters kept in the page address (?group=&batch=&dept=), so a copied link opens the same view. */
export function filtersFrom(params) {
  return { group: params.get('group') || '', batch: params.get('batch') || '', dept: params.get('dept') || '' };
}

const pct = (n, of) => (of ? Math.round((100 * n) / of) : 0);
const num = (v) => (v == null ? '–' : Number(v).toLocaleString('en-IN'));
const dayLabel = (day) => new Date(`${day}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });

export function changeText(t, change) {
  if (change == null) return t('cr.noChange');
  if (change > 0) return t('cr.up', { n: change });
  if (change < 0) return t('cr.down', { n: -change });
  return t('cr.same');
}

/** The six key numbers, in order: [testid, label, value, line under it, icon, bar %]. */
export function keyNumbers(t, n) {
  return [
    ['cr-joined', t('cr.joined'), num(n.joined), n.seats != null ? t('cr.ofSeats', { n: num(n.seats) }) : t('cr.noSeatLimit'), <IcUsers key="i" />, n.seats ? pct(n.joined, n.seats) : null],
    ['cr-active', t('cr.active'), num(n.active), t('cr.activeSub', { pct: pct(n.active, n.joined) }), <IcClock key="i" />, n.joined ? pct(n.active, n.joined) : null],
    ['cr-avg', t('cr.avg'), n.avg == null ? '–' : t('cr.outOf', { n: n.avg }), `${changeText(t, n.avgChange)} · ${t('cr.avgOf', { n: n.avgOf })}`, <IcTarget key="i" />, n.avg],
    ['cr-ready', t('cr.ready'), num(n.ready), t('cr.readySub'), <IcCheckCircle key="i" />, null],
    ['cr-risk', t('cr.risk'), num(n.atRisk), t('cr.riskSub'), <IcFlag key="i" />, null],
    ['cr-points', t('cr.points'), num(n.weekPoints), t('cr.pointsSub'), <IcStar key="i" />, null],
  ];
}

function Numbers({ t, n }) {
  return (
    <div className="cr-nums" data-testid="cr-numbers">
      {keyNumbers(t, n).map(([id, label, value, sub, icon, bar]) => (
        <div key={id} className="pld-tile cr-tile" data-testid={id}>
          <span className="pld-tile-top"><span className="pld-tile-ic" aria-hidden="true">{icon}</span><span className="pld-tile-label">{label}</span></span>
          <strong className="pld-tile-num" data-testid={`${id}-n`}>{value}</strong>
          {bar != null && <span className="pld-mini" aria-hidden="true"><span style={{ width: `${Math.max(0, Math.min(100, bar))}%` }} /></span>}
          <span className="pld-tile-sub">{sub}</span>
        </div>
      ))}
    </div>
  );
}

function Legend({ t }) {
  return (
    <div className="cr-legend" aria-label={t('cr.legend')} role="group" data-testid="cr-legend">
      {BAND_KEYS.map((b) => <span key={b} className="cr-key"><span className="cr-swatch" data-band={b} aria-hidden="true" />{t(`cr.band.${b}`)}</span>)}
      <span className="cr-key"><span className="cr-swatch" data-band="no_data" aria-hidden="true" />{t('cr.noData')}</span>
    </div>
  );
}

function Cell({ t, dept, skill, c }) {
  if (c.score == null) {
    return <td className="cr-td" data-band="no_data" aria-label={t('cr.cellNone', { dept, skill })}><span className="cr-none">{t('cr.noData')}</span></td>;
  }
  return <td className="cr-td" data-band={c.band} aria-label={t('cr.cell', { dept, skill, score: c.score, label: c.label, n: c.n })} title={c.label}><strong>{c.score}</strong></td>;
}

function Grid({ t, grid, dept, onDept }) {
  const names = Object.fromEntries(grid.columns.map((c) => [c.key, c.name]));
  const row = (r, foot) => (
    <tr key={r.dept} className={foot ? 'cr-total' : r.filter && dept && r.filter.toLowerCase() === dept.toLowerCase() ? 'cr-on' : ''}>
      <th scope="row" className="cr-dept">
        {r.filter && onDept ? (
          <button type="button" className="cr-pick" aria-pressed={!!dept && r.filter.toLowerCase() === dept.toLowerCase()} aria-label={dept ? t('cr.unpick') : t('cr.pick', { dept: r.filter })} onClick={() => onDept(dept ? '' : r.filter)} data-testid={`cr-dept-${r.filter}`}>
            {r.dept}
          </button>
        ) : <span>{r.dept}</span>}
        <span className="cr-n">{t('cr.students', { n: r.n })}</span>
      </th>
      {SKILLS.map((k) => <Cell key={k} t={t} dept={r.dept} skill={names[k]} c={r.cells[k]} />)}
      <td className="cr-td cr-pts">{num(r.points)}</td>
    </tr>
  );
  return (
    <section className="mcard cr-card" aria-label={t('cr.gridTitle')} data-testid="cr-grid">
      <span className="row between g8 cr-card-h">
        <span className="pld-card-h"><span className="pld-card-ic" aria-hidden="true"><IcSpark /></span><span className="stack g4"><strong className="pld-card-title">{t('cr.gridTitle')}</strong><span className="xs muted">{t('cr.gridSub')}</span></span></span>
        <Legend t={t} />
      </span>
      <div className="cr-wrap" role="region" aria-label={t('cr.gridTitle')} tabIndex={0}>
        <table className="cr-table" data-testid="cr-table">
          <colgroup><col className="cr-col-dept" />{SKILLS.map((k) => <col key={k} />)}<col /></colgroup>
          <thead><tr><th scope="col">{t('cr.department')}</th>{SKILLS.map((k) => <th key={k} scope="col">{names[k]}</th>)}<th scope="col">{t('cr.avgPoints')}</th></tr></thead>
          <tbody>{grid.rows.map((r) => row(r, false))}</tbody>
          {grid.total && grid.rows.length > 1 && <tfoot>{row(grid.total, true)}</tfoot>}
        </table>
      </div>
    </section>
  );
}

function ReadyBar({ t, bar }) {
  const total = bar.reduce((s, b) => s + b.n, 0);
  const shown = bar.filter((b) => b.key !== 'no_data' || b.n > 0);
  const summary = shown.map((b) => `${t(`cr.st.${b.key}`)} ${b.n}`).join(', ');
  return (
    <section className="mcard cr-card" aria-label={t('cr.barTitle')} data-testid="cr-bar">
      <span className="pld-card-h"><span className="pld-card-ic" aria-hidden="true"><IcChart /></span><span className="stack g4"><strong className="pld-card-title">{t('cr.barTitle')}</strong><span className="xs muted">{t('cr.barSub')}</span></span></span>
      <div className="cr-bar" role="img" aria-label={summary}>
        {total > 0 && shown.map((b) => (b.n ? <span key={b.key} data-status={b.key} style={{ flex: `${b.n} 0 0` }} /> : null))}
      </div>
      <ul className="cr-bar-keys">
        {shown.map((b) => (
          <li key={b.key} data-testid={`cr-st-${b.key}`}>
            <span className="cr-swatch" data-status={b.key} aria-hidden="true" />
            <span className="cr-bar-l">{t(`cr.st.${b.key}`)}<span className="xs muted"> · {t(`cr.stHelp.${b.key}`)}</span></span>
            <strong className="cr-bar-n">{b.n}</strong>
          </li>
        ))}
      </ul>
    </section>
  );
}

/** Points of the trend line in the 640 x 180 drawing (null averages leave a gap). */
export function trendPath(points, W = 640, H = 180, pad = { l: 34, r: 12, t: 10, b: 24 }) {
  const step = points.length > 1 ? (W - pad.l - pad.r) / (points.length - 1) : 0;
  const y = (v) => pad.t + (H - pad.t - pad.b) * (1 - v / 100);
  const xy = points.map((p, i) => (p.avg == null ? null : { x: pad.l + i * step, y: y(p.avg), p }));
  let d = ''; let pen = false;
  for (const q of xy) {
    if (!q) { pen = false; continue; }
    d += `${pen ? 'L' : 'M'}${q.x.toFixed(1)} ${q.y.toFixed(1)} `;
    pen = true;
  }
  return { d: d.trim(), xy, y, pad, step };
}

function Trend({ t, trend }) {
  const [table, setTable] = useState(false);
  const W = 640; const H = 180;
  const { d, xy, y, pad } = trendPath(trend, W, H);
  const has = trend.some((p) => p.avg != null);
  return (
    <section className="mcard cr-card" aria-label={t('cr.trendTitle')} data-testid="cr-trend">
      <span className="row between g8">
        <span className="pld-card-h"><span className="pld-card-ic" aria-hidden="true"><IcTarget /></span><span className="stack g4"><strong className="pld-card-title">{t('cr.trendTitle')}</strong><span className="xs muted">{t('cr.trendSub')}</span></span></span>
        {has && <button type="button" className="link-btn xs" onClick={() => setTable(!table)}>{table ? t('cr.chart') : t('cr.table')}</button>}
      </span>
      {!has ? <span className="small muted" data-testid="cr-trend-none">{t('cr.trendNone')}</span> : table ? (
        <table className="table xs" data-testid="cr-trend-table"><thead><tr><th>{t('cr.week')}</th><th>{t('cr.average')}</th><th>{t('cr.withScore')}</th></tr></thead>
          <tbody>{trend.map((p) => <tr key={p.day}><td>{dayLabel(p.day)}</td><td>{p.avg == null ? '–' : p.avg}</td><td>{p.n}</td></tr>)}</tbody></table>
      ) : (
        <svg viewBox={`0 0 ${W} ${H}`} className="cr-svg" role="img" aria-label={t('cr.trendLabel', { a: dayLabel(trend[0].day), b: dayLabel(trend[trend.length - 1].day) })}>
          {[0, 40, 60, 75, 100].map((v) => <g key={v}><line x1={pad.l} x2={W - pad.r} y1={y(v)} y2={y(v)} stroke="var(--viz-grid)" strokeWidth="1" /><text x={pad.l - 6} y={y(v) + 4} textAnchor="end" fontSize="10" fill="var(--text3)">{v}</text></g>)}
          <path d={d} fill="none" stroke="var(--viz-3)" strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" data-testid="cr-trend-line" />
          {xy.map((q, i) => q && <g key={trend[i].day}><circle cx={q.x} cy={q.y} r="4" fill="var(--surface)" stroke="var(--viz-3)" strokeWidth="2"><title>{`${dayLabel(trend[i].day)}: ${trend[i].avg}`}</title></circle>{i === xy.length - 1 && <text x={q.x} y={q.y - 10} textAnchor="end" fontSize="12" fontWeight="700" fill="var(--text)">{Math.round(trend[i].avg)}</text>}</g>)}
          {trend.map((p, i) => <text key={p.day} x={pad.l + i * ((W - pad.l - pad.r) / Math.max(1, trend.length - 1))} y={H - 6} textAnchor="middle" fontSize="10" fill="var(--text3)">{dayLabel(p.day)}</text>)}
        </svg>
      )}
    </section>
  );
}

/** Everything the readiness parts show, from the server's answer `d`. onDept(dept | ''): a department picked. */
export function ReadinessView({ d, dept = '', onDept, lang = 'en' }) {
  const t = ct(lang);
  return (
    <div className="stack g16 cr" data-testid="cr">
      <section className="mcard cr-card" aria-label={t('cr.title')}>
        <header className="mcard-h">
          <span className="mcard-ic" aria-hidden="true"><IcTarget /></span>
          <span className="mcard-ht"><strong className="mcard-title">{t('cr.title')}</strong><span className="mcard-sub">{t('cr.sub')}</span></span>
        </header>
        {d.small && <p className="cr-note" role="note" data-testid="cr-small">{t('cr.small', { n: d.rules?.smallGroup ?? 3 })}</p>}
        {d.numbers.joined === 0 && <p className="cr-note" data-testid="cr-none">{t('cr.none')}</p>}
        <Numbers t={t} n={d.numbers} />
      </section>
      <Grid t={t} grid={d.grid} dept={dept} onDept={onDept} />
      <div className="cr-two">
        <ReadyBar t={t} bar={d.bar} />
        <Trend t={t} trend={d.trend} />
      </div>
    </div>
  );
}
