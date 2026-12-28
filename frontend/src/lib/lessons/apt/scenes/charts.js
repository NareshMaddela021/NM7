// Aptitude scene for data interpretation: chart. A bar chart, a line chart, a pie chart, a mixed chart (the first
// series as bars, the others as lines; Aptitude course part 2, chapter 20) or a table from labels and series. Totals, each label's share of the total (per cent), pie angles and the biggest and smallest are worked out
// from the numbers, so a question's answer can be checked against the chart itself.
import { show } from '../num.js';

const TYPES = ['bar', 'line', 'pie', 'table', 'mixed'];

const chart = {
  compute(v) {
    const labels = v.labels || [];
    const series = v.series || [];
    const first = series[0]?.values || [];
    const total = first.reduce((s, x) => s + x, 0);
    const values = { total, max: Math.max(...first), min: Math.min(...first) };
    labels.forEach((l, k) => {
      values[`value.${l}`] = first[k];
      values[`share.${l}`] = total ? (100 * first[k]) / total : 0;
      values[`angle.${l}`] = total ? (360 * first[k]) / total : 0;
    });
    series.forEach((s) => { values[`total.${s.name}`] = s.values.reduce((a, x) => a + x, 0); });
    const top = labels[first.indexOf(values.max)];
    const tracker = [['Total', show(total)], ['Biggest', `${top} (${show(values.max)})`]];
    if (v.focus !== undefined && labels.includes(v.focus)) {
      const k = labels.indexOf(v.focus);
      tracker.push([v.focus, v.type === 'pie' ? `${show(values[`share.${v.focus}`])}% = ${show(values[`angle.${v.focus}`])} degrees` : show(first[k])]);
    }
    const max = Math.max(1, ...series.flatMap((s) => s.values));
    return { type: v.type, title: v.title || '', labels, series, total, max, focus: v.focus, values, tracker };
  },
  check(v) {
    const out = [];
    if (!TYPES.includes(v.type)) out.push(`type is ${TYPES.join(', ')}`);
    if (!Array.isArray(v.labels) || v.labels.length < 2 || v.labels.length > 10) out.push('needs 2 to 10 labels');
    if (!Array.isArray(v.series) || !v.series.length || v.series.length > 3) out.push('needs 1 to 3 series');
    if (v.type === 'pie' && (v.series || []).length !== 1) out.push('a pie has one series');
    if (v.type === 'mixed' && (v.series || []).length < 2) out.push('a mixed chart has bars and at least one line');
    for (const s of v.series || []) {
      if (!s.name || !Array.isArray(s.values) || s.values.length !== (v.labels || []).length) out.push('each series needs a name and one value per label');
      if ((s.values || []).some((x) => typeof x !== 'number' || x < 0)) out.push('values are numbers >= 0');
    }
    if (!v.title) out.push('needs a title');
    return out;
  },
};

export const SCENES = { chart };
