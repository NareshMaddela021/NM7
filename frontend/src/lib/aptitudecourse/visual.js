// Aptitude course (part 2): what a question can show besides its words (WRITING.md, "Tables, charts and figures").
// A visual is one of
//   { "table": { "title": "...", "head": ["Year", "Sales", ...], "rows": [["2021", 120, ...], ...] } }
//   { "chart": { "type": "bar" | "line" | "pie" | "mixed", "title": "...", "labels": [...], "series": [{ "name", "values" }] } }
//              (the Aptitude scenes' chart, lib/lessons/apt/scenes/charts.js; "mixed" draws the first series as bars and
//              the others as lines)
//   { "fig": { ...a figure, lib/aptitudecourse/fig.js } }
// A question has up to 3 in `visuals` (shown under its prompt), one in `solutionVisual` (shown with the worked
// solution) and, for a figure question, `optionFigs` (one figure per option). The step-through draws the same chart and
// figure data as scenes (kinds "chart" and "fig"). Plain module (explicit .js imports).
import { figProblems } from './fig.js';
import { SCENES as CHARTS } from '../lessons/apt/scenes/charts.js';

const cellOk = (x) => (typeof x === 'number' && Number.isFinite(x)) || (typeof x === 'string' && x.length <= 40);

/** Everything wrong with one visual (empty when it is fine). */
export function visualProblems(v, where = 'visual') {
  if (!v || typeof v !== 'object') return [`${where}: a table, chart or figure`];
  const kinds = ['table', 'chart', 'fig'].filter((k) => v[k] !== undefined);
  if (kinds.length !== 1 || Object.keys(v).length !== 1) return [`${where}: exactly one of table, chart or fig`];
  if (v.fig) return figProblems(v.fig, `${where}.fig`);
  if (v.chart) return CHARTS.chart.check({ kind: 'chart', ...v.chart }).map((x) => `${where}.chart: ${x}`);
  const t = v.table;
  const bad = [];
  for (const k of Object.keys(t)) if (!['title', 'head', 'rows'].includes(k)) bad.push(`${where}.table: unknown key ${k}`);
  if (t.title !== undefined && !(typeof t.title === 'string' && t.title.length <= 120)) bad.push(`${where}.table.title: up to 120 characters`);
  const cols = t.head?.length;
  if (!Array.isArray(t.head) || cols < 2 || cols > 8 || !t.head.every((h) => typeof h === 'string' && h.length <= 30)) bad.push(`${where}.table.head: 2 to 8 column names`);
  if (!Array.isArray(t.rows) || !t.rows.length || t.rows.length > 12) bad.push(`${where}.table.rows: 1 to 12 rows`);
  else t.rows.forEach((r, k) => { if (!Array.isArray(r) || r.length !== cols || !r.every(cellOk)) bad.push(`${where}.table.rows.${k}: one number or short text per column`); });
  return bad;
}
