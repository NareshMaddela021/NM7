// Aptitude course (part 2): a question's table, chart or figure (lib/aptitudecourse/visual.js). Loaded only when a
// question has one (AptExercise loads this file lazily), so the course page and the other questions never carry it.
import { show } from '../../../../lib/lessons/apt/num';
import { SCENES } from '../../../../lib/lessons/apt/scenes/charts';
import { VIEWS } from './scenes/ChartViews';
import Figure from './Figure';

export function Table({ t }) {
  return (
    <table className="apt-table" data-testid="apt-table">
      {t.title && <caption>{t.title}</caption>}
      <thead><tr>{t.head.map((h) => <th key={h} scope="col">{h}</th>)}</tr></thead>
      <tbody>{t.rows.map((r, k) => <tr key={`${r[0]}${k}`}>{r.map((c, j) => (j === 0 ? <th key={`${j}${c}`} scope="row">{c}</th> : <td key={`${j}${c}`}>{typeof c === 'number' ? show(c) : c}</td>))}</tr>)}</tbody>
    </table>
  );
}

/** One visual: { table } | { chart } | { fig }. */
export function Visual({ v, size }) {
  if (v.table) return <Table t={v.table} />;
  if (v.chart) { const Chart = VIEWS.chart; return <Chart d={SCENES.chart.compute({ kind: 'chart', ...v.chart })} />; }
  return <Figure fig={v.fig} size={size || Math.min(320, (v.fig.w ?? 100) * 2.4)} />;
}

/** A list of visuals, one under the other. */
export default function AptVisuals({ list, testid = 'apt-visuals' }) {
  return <div className="apt-visuals" data-testid={testid}>{list.map((v, k) => <Visual key={k} v={v} />)}</div>;
}

export { Figure };
