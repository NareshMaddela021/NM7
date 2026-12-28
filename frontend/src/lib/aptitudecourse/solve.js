// Aptitude course (part 2): the generic verifier. Every question stores how its answer is worked out (`solve`), never
// only the answer: this works it out and gives the answer the question must store (an option's index, or a number).
// scripts/apt-answers.mjs writes the answers from it, solutions.test.js checks every stored answer against it, and the
// backend test (backend/tests/apt_solve.py) works the same specs out again in Python. WRITING.md lists the kinds:
//
//   expr      { vars?, expr }                       a number (lib/aptitudecourse/expr.js), the answer or the option
//                                                   whose value it is ("₹1,250", "3/8", "12.5%", "4√3 cm")
//   each      { vars?, of: [one per option], want } the option whose expression is the max, min, true or false
//   compare, sum, coefficient                       the bank-style quadratic equations of 3.2 (./quad.js)
//   arrange   { sets, slots?, circle?, rules, expr | of + want }   a seating, floor or order puzzle: every way of
//                                                   placing the sets is tried, exactly one must keep every rule
//   count     { shape, visual? }                    triangles, rectangles or squares in the question's figure
//   fig       { op, visual? }                       the option figure that is the question's figure after op
//                                                   ({ flip: "lr" } a mirror image, { flip: "tb" } a water image,
//                                                   { turn: 90 }; a list of changes for several)
//   edit      { parts, fixed }                      error spotting: the part that changes (or "No error")
//   fill      { text, fixed, none?, orig? }         the option that, put in the blank ___, gives the fixed sentence
//   order     { fixed }                             a para jumble: the option with the letters in that order
//   key       { answer, why }                       a judgement or vocabulary answer, named by its option text
//                                                   (only where WRITING.md allows it)
// Plain module (explicit .js imports) so node scripts can import it.
import { evalWithVars, evaluate, isQ, num, parse, sameValue, toQ, Q, compile } from './expr.js';
import { countShapes, figProblems, sameFigure } from './fig.js';
import { solveQuestion as solveQuad } from './quad.js';

export const KINDS = ['expr', 'each', 'compare', 'sum', 'coefficient', 'arrange', 'count', 'fig', 'edit', 'fill', 'order', 'key'];
const QUAD = ['compare', 'sum', 'coefficient'];

/* ---------- reading an option as a number ---------- */
const OPTION_NUM = /^(-?\d+(?:\.\d+)?)(?:\s+(\d+)\/(\d+)|\/(\d+(?:\.\d+)?))?\s*(?:√\s*(\d+(?:\.\d+)?))?\s*(%|[A-Za-z][A-Za-z ./²³]*)?$/;

/** An option as a number: "15", "₹1,250", "Rs. 400", "3/8", "2 1/2", "12.5%", "4√3 cm", "√2", "45 km/h" (null when
 *  it is not one). The unit or % sign is dropped: "12.5%" is 12.5. */
export function optionValue(text) {
  let t = String(text).trim().replace(/^(₹|Rs\.?)\s*/, '').replace(/(\d),(?=\d)/g, '$1');
  if (/^√/.test(t)) t = `1${t}`;
  const m = OPTION_NUM.exec(t);
  if (!m) return null;
  let v = toQ(Number(m[1]));
  if (m[2]) v = evaluate(`${m[1]} + ${m[2]} / ${m[3]}`);
  else if (m[4]) v = evaluate(`${m[1]} / ${m[4]}`);
  if (m[5]) v = evaluate(`v * sqrt(${m[5]})`, { v });
  return v;
}

/** The index of the one option whose value is `value` (throws when none or several are). */
export function optionFor(options, value) {
  const vals = options.map(optionValue);
  const hits = vals.map((v, k) => (v !== null && sameValue(v, value) ? k : -1)).filter((k) => k >= 0);
  if (hits.length !== 1) throw new Error(`${hits.length ? 'several options are' : 'no option is'} ${show(value)} (options: ${options.join(' | ')})`);
  const nums = vals.filter((v) => v !== null);
  for (let i = 0; i < nums.length; i += 1) for (let j = i + 1; j < nums.length; j += 1) if (sameValue(nums[i], nums[j])) throw new Error(`two options have the same value ${show(nums[i])}`);
  return hits[0];
}

/** A worked-out value as people write it: 15, 2.5, 3/8 (exact), 1.4142 (a decimal). */
export function show(v) {
  if (isQ(v)) {
    if (v.d === 1n) return String(v.n);
    let d = v.d;
    for (const p of [2n, 5n]) while (d % p === 0n) d /= p;
    return d === 1n && v.d <= 1000000n ? String(Number(v.n) / Number(v.d)) : `${v.n}/${v.d}`;
  }
  return String(Math.round(v * 1e6) / 1e6);
}

/* ---------- a question's data, for DI questions ---------- */
/** The functions that read a question's own table and chart: cell(row, col) is the table's body row and column
 *  (counted from 0, the first column included), pt(series, label) a chart's value. */
export function dataFuncs(q) {
  const vis = q?.visuals || [];
  const table = vis.find((v) => v.table)?.table;
  const chart = vis.find((v) => v.chart)?.chart;
  return {
    cell: (r, c) => {
      const x = table?.rows?.[num(r)]?.[num(c)];
      if (typeof x !== 'number') throw new Error(`cell(${num(r)}, ${num(c)}) is not a number in the question's table`);
      return toQ(x);
    },
    pt: (s, k) => {
      const x = chart?.series?.[num(s)]?.values?.[num(k)];
      if (typeof x !== 'number') throw new Error(`pt(${num(s)}, ${num(k)}) is not a value of the question's chart`);
      return toQ(x);
    },
  };
}

/* ---------- arrange: seating, floors, order ---------- */
function* perms(list) {
  if (list.length <= 1) { yield list; return; }
  for (let k = 0; k < list.length; k += 1) for (const rest of perms([...list.slice(0, k), ...list.slice(k + 1)])) yield [list[k], ...rest];
}

/** Every placement that keeps all the rules: [{ name: place }] (places 1 to slots). Each set ({ people: [...],
 *  colours: [...] }) is placed one item per place; an item named in a rule stands for its place. In a circle, cw(a, b)
 *  is how many seats clockwise b is from a, and near(a, b) is 1 when they sit side by side. */
export function arrangements(spec) {
  const sets = Object.values(spec.sets || {});
  if (!sets.length) throw new Error('arrange needs sets');
  const slots = spec.slots ?? sets[0].length;
  const names = sets.flat();
  if (new Set(names).size !== names.length) throw new Error('arrange: every item has its own name');
  if (sets.some((s) => s.length > slots) || slots > 9) throw new Error('arrange: at most 9 places, and no set longer');
  const funcs = {
    cw: (a, b) => Q((((num(b) - num(a)) % slots) + slots) % slots),
    near: (a, b) => { const d = Math.abs(num(a) - num(b)); return Q(d === 1 || (spec.circle && d === slots - 1) ? 1 : 0); },
  };
  const rules = (spec.rules || []).map((r) => ({ r, f: compile(parse(r)), uses: [...new Set(String(r).match(/[A-Za-z_][A-Za-z_0-9]*/g) || [])] }));
  for (const { r, uses } of rules) for (const u of uses) if (!names.includes(u) && !funcs[u] && !['and', 'or', 'not', 'abs', 'min', 'max'].includes(u)) throw new Error(`arrange rule "${r}": unknown name ${u}`);
  const places = Array.from({ length: slots }, (_, k) => k + 1);
  const out = [];
  const step = (k, env) => {
    if (k === sets.length) { out.push({ ...env }); return; }
    const seen = new Set(sets.slice(0, k + 1).flat());
    const ready = rules.filter((x) => x.uses.every((u) => !names.includes(u) || seen.has(u)) && x.uses.some((u) => sets[k].includes(u)));
    for (const p of perms(places)) {
      const e = { ...env };
      sets[k].forEach((name, i) => { e[name] = Q(p[i]); });
      if (ready.every((x) => num(x.f({ names: e, funcs })) !== 0)) step(k + 1, e);
    }
  };
  step(0, {});
  // a set shorter than the places leaves some empty: the same placement is tried once per way of the empty places
  const uniq = new Map(out.map((e) => [JSON.stringify(Object.entries(e).map(([k, v]) => [k, num(v)])), e]));
  return { list: [...uniq.values()], funcs };
}

/* ---------- the verifier ---------- */
const lower = (s) => String(s).trim().replace(/\s+/g, ' ');

/** The answer a question's spec gives: { answer, value?, detail? }. `q` is the whole question (its options, visuals and
 *  type). Throws, with the reason, when the spec does not give exactly one answer. */
export function solveSpec(spec, q = {}) {
  const kind = spec?.kind;
  if (!KINDS.includes(kind)) throw new Error(`solve.kind: one of ${KINDS.join(', ')}`);
  const choice = q.type === 'choice';
  const options = q.options || [];
  const asAnswer = (value) => ({ answer: choice ? optionFor(options, value) : num(value), value });
  if (QUAD.includes(kind)) return solveQuad(spec);
  if (kind === 'expr') {
    const { value } = evalWithVars(spec, dataFuncs(q));
    return asAnswer(value);
  }
  if (kind === 'each') {
    if (!choice || !Array.isArray(spec.of) || spec.of.length !== options.length) throw new Error('each: one expression per option');
    const { names } = evalWithVars({ vars: spec.vars }, dataFuncs(q));
    const vals = spec.of.map((e) => evaluate(e, names, dataFuncs(q)));
    return { answer: pickOne(vals, spec.want), value: vals };
  }
  if (kind === 'arrange') {
    const { list, funcs } = arrangements(spec);
    if (!list.length) throw new Error('arrange: no placement keeps every rule');
    if (list.length > 1 && spec.unique !== false) throw new Error(`arrange: ${list.length} placements keep every rule; add a rule so exactly one does`);
    const at = (e) => (spec.of ? spec.of.map((x) => evaluate(x, e, funcs)) : [evaluate(spec.expr, e, funcs)]);
    const results = list.map(at);
    if (spec.of) {
      if (!choice || spec.of.length !== options.length) throw new Error('arrange: one expression per option');
      const answers = new Set(results.map((vals) => pickOne(vals, spec.want)));
      if (answers.size !== 1) throw new Error('arrange: the placements that keep every rule give different answers');
      return { answer: [...answers][0], value: results[0], detail: list[0] };
    }
    if (!results.every((r) => sameValue(r[0], results[0][0]))) throw new Error('arrange: the placements that keep every rule give different answers');
    return { ...asAnswer(results[0][0]), detail: list[0] };
  }
  if (kind === 'count') {
    const fig = figureOf(q, spec.visual);
    return asAnswer(Q(countShapes(fig, spec.shape)));
  }
  if (kind === 'fig') {
    const fig = figureOf(q, spec.visual);
    const ops = Array.isArray(spec.op) ? spec.op : [spec.op];
    if (!choice || !Array.isArray(q.optionFigs) || q.optionFigs.length !== options.length) throw new Error('fig: a choice question with one figure per option (optionFigs)');
    const after = ops.reduce((f, op) => ({ w: fig.w, h: fig.h, items: [{ g: f.items, t: op }] }), fig);
    const hits = q.optionFigs.map((f, k) => (sameFigure(after, f) ? k : -1)).filter((k) => k >= 0);
    if (hits.length !== 1) throw new Error(`fig: ${hits.length} option figures are the figure after the change`);
    return { answer: hits[0] };
  }
  if (kind === 'edit') {
    const { parts, fixed } = spec;
    if (!Array.isArray(parts) || !Array.isArray(fixed) || parts.length !== fixed.length || parts.length < 3) throw new Error('edit: parts and fixed, the same number (3 or more)');
    if (!choice || options.length !== parts.length + 1) throw new Error('edit: options are the parts, in order, then "No error"');
    parts.forEach((p, k) => { if (lower(options[k]) !== lower(p)) throw new Error(`edit: option ${k + 1} must be part ${k + 1}`); });
    const changed = parts.map((p, k) => (lower(p) !== lower(fixed[k]) ? k : -1)).filter((k) => k >= 0);
    if (changed.length > 1) throw new Error('edit: only one part may change');
    return { answer: changed.length ? changed[0] : parts.length, value: fixed.join(' ') };
  }
  if (kind === 'fill') {
    if (!choice || !String(spec.text).includes('___')) throw new Error('fill: a choice question and text with ___');
    const hits = options.map((o, k) => {
      const put = spec.none && lower(o) === lower(spec.none) ? spec.orig : o;
      return put !== undefined && lower(String(spec.text).replace('___', put)) === lower(spec.fixed) ? k : -1;
    }).filter((k) => k >= 0);
    if (hits.length !== 1) throw new Error(`fill: ${hits.length} options give the fixed sentence`);
    return { answer: hits[0], value: spec.fixed };
  }
  if (kind === 'order') {
    const want = String(spec.fixed).replace(/[^A-Z]/g, '');
    const hits = options.map((o, k) => (String(o).replace(/[^A-Z]/g, '') === want ? k : -1)).filter((k) => k >= 0);
    if (hits.length !== 1) throw new Error(`order: ${hits.length} options are ${want}`);
    return { answer: hits[0], value: want };
  }
  // key
  if (!spec.why || !String(spec.why).trim()) throw new Error('key: say why in `why`');
  const hits = options.map((o, k) => (lower(o) === lower(spec.answer) ? k : -1)).filter((k) => k >= 0);
  if (!choice || hits.length !== 1) throw new Error('key: the answer is one option\'s text');
  return { answer: hits[0] };
}

function pickOne(vals, want) {
  let hits;
  if (want === 'max' || want === 'min') {
    const best = vals.reduce((m, v) => ((want === 'max' ? num(v) > num(m) : num(v) < num(m)) ? v : m));
    hits = vals.map((v, k) => (sameValue(v, best) ? k : -1));
  } else if (want === 'true' || want === 'false') hits = vals.map((v, k) => ((num(v) !== 0) === (want === 'true') ? k : -1));
  else throw new Error('want: max, min, true or false');
  hits = hits.filter((k) => k >= 0);
  if (hits.length !== 1) throw new Error(`${hits.length} options are the ${want}`);
  return hits[0];
}

function figureOf(q, k) {
  const figs = (q.visuals || []).filter((v) => v.fig).map((v) => v.fig);
  const fig = figs[k ?? 0];
  if (!fig) throw new Error('the question has no figure to work on');
  const bad = figProblems(fig);
  if (bad.length) throw new Error(bad[0]);
  return fig;
}
