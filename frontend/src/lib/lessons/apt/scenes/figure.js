// Aptitude scenes for the long-format course (part 2): fig (a figure from lib/aptitudecourse/fig.js, for geometry,
// mensuration, clocks, seating plans, Venn diagrams and non-verbal reasoning) and sentence (an English sentence in
// parts, for error spotting and sentence improvement; chapter 21). As with every scene, each value the tracker shows is
// worked out from the view's own data:
//   fig: { kind: "fig", fig, op?, show?: ["after"], choices?: [fig, ...], facts?: [[label, expression], ...] }
//     op is a change ({ flip: "lr" } a mirror image, { flip: "tb" } a water image, { turn: 90 }); with show "after" the
//     changed figure is drawn next to the first. choices are answer figures labelled (a), (b), ...; the value `answer`
//     is the label of the one that is the figure after op. facts are worked out by lib/aptitudecourse/expr.js
//     ("180 - 50 - 60"), each a value named by its label. The values triangles, rectangles and squares are counted
//     from the figure's lines.
//   sentence: { kind: "sentence", parts: [...], fixed: [...], show?: ["error", "fix"] }
//     the value `error` is the label of the part that changes, (a) to (d), or "No error"; `fixed` the right sentence.
import { evaluate, num } from '../../../aptitudecourse/expr.js';
import { countShapes, figProblems, sameFigure } from '../../../aptitudecourse/fig.js';
import { show } from '../num.js';

export const LETTERS = ['(a)', '(b)', '(c)', '(d)', '(e)', '(f)'];

/** A change in words, as a student would say it. */
export function opWords(op) {
  if (!op) return 'none';
  const out = [];
  if (op.flip === 'lr') out.push('mirror image: left and right swap, top and bottom stay');
  if (op.flip === 'tb') out.push('water image: top and bottom swap, left and right stay');
  if (op.turn) out.push(`turned ${Math.abs(op.turn)} degrees ${op.turn > 0 ? 'clockwise' : 'anticlockwise'}`);
  return out.join(', then ') || 'none';
}

const after = (fig, op) => ({ w: fig.w, h: fig.h, items: [{ g: fig.items, t: op }] });

const fig = {
  compute(v) {
    const values = {};
    const tracker = [];
    if (v.op) { values.change = opWords(v.op); tracker.push(['Change', values.change]); }
    const names = {};
    for (const [label, e] of v.facts || []) {
      const x = num(evaluate(e, names));
      values[label] = x;
      tracker.push([label, show(x)]);
    }
    for (const shape of v.count || []) {
      const n = countShapes(v.fig, shape.replace(/s$/, ''));
      values[shape] = n;
      tracker.push([`${shape[0].toUpperCase()}${shape.slice(1)}`, String(n)]);
    }
    let answer = null;
    if (v.choices) {
      const hits = v.choices.map((c, k) => (sameFigure(after(v.fig, v.op), c) ? k : -1)).filter((k) => k >= 0);
      answer = hits.length === 1 ? LETTERS[hits[0]] : null;
      values.answer = answer;
      if ((v.show || []).includes('answer')) tracker.push(['Answer', answer || 'none']);
    }
    if (!tracker.length) tracker.push(['Shapes', String(v.fig.items.length)]);
    const shownAfter = (v.show || []).includes('after') && v.op ? after(v.fig, v.op) : null;
    return { fig: v.fig, after: shownAfter, choices: v.choices || [], answer, showAnswer: (v.show || []).includes('answer'), values, tracker };
  },
  check(v) {
    const out = figProblems(v.fig, 'fig');
    for (const c of v.choices || []) out.push(...figProblems(c, 'choice'));
    if (v.choices && (v.choices.length < 2 || v.choices.length > 4)) out.push('2 to 4 choices');
    if (v.choices && !out.length) {
      const hits = v.choices.filter((c) => sameFigure(after(v.fig, v.op), c)).length;
      if (hits !== 1) out.push(`exactly one choice must be the figure after the change (${hits} are)`);
    }
    for (const s of v.show || []) if (!['after', 'answer'].includes(s)) out.push(`show ${s}: after or answer`);
    for (const c of v.count || []) if (!['triangles', 'rectangles', 'squares'].includes(c)) out.push('count: triangles, rectangles or squares');
    try { for (const [, e] of v.facts || []) evaluate(e); } catch (e) { out.push(`facts: ${e.message}`); }
    return out;
  },
};

const sentence = {
  compute(v) {
    const parts = v.parts || [];
    const fixed = v.fixed || parts;
    const k = parts.findIndex((p, i) => p.trim() !== String(fixed[i]).trim());
    const error = k < 0 ? 'No error' : LETTERS[k];
    const shown = v.show || [];
    const tracker = [['Parts', String(parts.length)]];
    if (shown.includes('error')) tracker.push(['Error in', error]);
    if (shown.includes('fix') && k >= 0) tracker.push(['Correct part', fixed[k]]);
    return { parts, fixed, at: shown.includes('error') ? k : -1, fix: shown.includes('fix') ? fixed.join(' ') : null, values: { error, fixed: fixed.join(' ') }, tracker };
  },
  check(v) {
    const out = [];
    if (!Array.isArray(v.parts) || v.parts.length < 3 || v.parts.length > 5) out.push('needs 3 to 5 parts');
    if (v.fixed && (!Array.isArray(v.fixed) || v.fixed.length !== (v.parts || []).length)) out.push('fixed has one entry per part');
    if (v.fixed && v.fixed.filter((p, i) => p.trim() !== String(v.parts[i]).trim()).length > 1) out.push('only one part may change');
    for (const s of v.show || []) if (!['error', 'fix'].includes(s)) out.push(`show ${s}: error or fix`);
    return out;
  },
};

export const SCENES = { fig, sentence };
