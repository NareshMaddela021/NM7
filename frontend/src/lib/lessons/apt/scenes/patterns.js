// Aptitude scenes for chapter 8 (A3): series (a row of terms with the gaps under them, the gaps of the gaps or the
// multiples, and the next term worked out from the rule the terms follow) and code (a word and its code letter by
// letter, by a shift, a reverse, the opposite letter or letter places as numbers). Letters count as their places in
// the alphabet (A = 1 ... Z = 26). Every number shown comes from the view's own data (compute).
import { show } from '../num.js';

const A = 'A'.charCodeAt(0);
/** A letter's place in the alphabet: A = 1 ... Z = 26. */
export const placeOf = (c) => String(c).toUpperCase().charCodeAt(0) - A + 1;
/** The letter at a place, going round after Z (27 is A again, 0 is Z). */
export const letterAt = (n) => String.fromCharCode(A + ((((Math.round(n) - 1) % 26) + 26) % 26));

const diffs = (xs) => xs.slice(1).map((x, k) => x - xs[k]);
const allSame = (xs) => xs.length > 0 && xs.every((x) => Math.abs(x - xs[0]) < 1e-9);

/** The rule a list of numbers follows and its next term: { rule, next, gap?, step?, ratio? } (rule null when none of
 *  the four rules fits: same gap, same gap of gaps, same multiple, gaps that grow by the same multiple). */
export function seriesRule(nums) {
  const g = diffs(nums);
  if (allSame(g)) return { rule: 'gap', next: nums[nums.length - 1] + g[0], gap: g[0] };
  const g2 = diffs(g);
  if (g.length >= 3 && allSame(g2)) return { rule: 'gaps2', next: nums[nums.length - 1] + g[g.length - 1] + g2[0], step: g2[0] };
  if (nums.every((x) => x !== 0)) {
    const r = nums.slice(1).map((x, k) => x / nums[k]);
    if (allSame(r)) return { rule: 'times', next: nums[nums.length - 1] * r[0], ratio: r[0] };
  }
  if (g.length >= 3 && g.every((x) => x !== 0)) {
    const gr = g.slice(1).map((x, k) => x / g[k]);
    if (allSame(gr)) return { rule: 'gapTimes', next: nums[nums.length - 1] + g[g.length - 1] * gr[0], ratio: gr[0] };
  }
  return { rule: null, next: null };
}

const RULE_TEXT = { gap: 'same gap', gaps2: 'gaps grow by the same step', times: 'same multiple', gapTimes: 'gaps grow by the same multiple' };

const series = {
  compute(v) {
    const letters = Array.isArray(v.letters);
    const nums = letters ? v.letters.map(placeOf) : v.terms || [];
    const upto = v.upto === undefined ? nums.length : v.upto;
    const r = seriesRule(nums);
    const next = r.next === null ? null : letters ? letterAt(r.next) : r.next;
    const gaps = diffs(nums);
    const values = { next, rule: r.rule };
    if (r.gap !== undefined) values.gap = r.gap;
    if (r.ratio !== undefined) values.ratio = r.ratio;
    if (r.step !== undefined) values.step = r.step;
    const shownTerms = (letters ? v.letters : nums).slice(0, upto);
    const tracker = [['Terms', `${shownTerms.join(', ')}${upto < nums.length ? ', ...' : ''}${v.ask ? ', ?' : ''}`]];
    if (letters) tracker.push(['Letter places', nums.slice(0, upto).map((n, k) => `${v.letters[k]} ${n}`).join(', ')]);
    const show2 = v.show || 'gaps';
    if (show2 !== 'none') tracker.push(['Gaps', gaps.slice(0, Math.max(0, upto - 1)).map((x) => (x >= 0 ? `+${show(x)}` : show(x))).join(', ') || 'none yet']);
    if (show2 === 'gaps2' && upto === nums.length) tracker.push(['Gaps of the gaps', diffs(gaps).map((x) => (x >= 0 ? `+${show(x)}` : show(x))).join(', ')]);
    if (show2 === 'ratio' && upto === nums.length) tracker.push(['Each term / the one before', nums.slice(1).map((x, k) => show(x / nums[k])).join(', ')]);
    if (v.reveal && next !== null) tracker.push(['Next', `${letters ? `${next} (${r.next})` : show(next)}: ${RULE_TEXT[r.rule]}`]);
    return { letters, nums, terms: letters ? v.letters : nums, upto, gaps, gaps2: diffs(gaps), show: show2, ask: !!v.ask, reveal: !!v.reveal, next, values, tracker, trap: v.trap || null };
  },
  check(v) {
    const out = [];
    const list = Array.isArray(v.letters) ? v.letters : v.terms;
    if (!Array.isArray(list) || list.length < 3 || list.length > 10) out.push('needs 3 to 10 terms (or letters)');
    if (Array.isArray(v.letters) && v.letters.some((c) => !/^[A-Za-z]$/.test(c))) out.push('letters are single letters A to Z');
    if (Array.isArray(v.terms) && v.terms.some((x) => typeof x !== 'number')) out.push('terms are numbers');
    if (!['gaps', 'gaps2', 'ratio', 'none', undefined].includes(v.show)) out.push('show is gaps, gaps2, ratio or none');
    if (list && list.length >= 3 && seriesRule(Array.isArray(v.letters) ? v.letters.map(placeOf) : v.terms).rule === null) out.push('the terms follow none of the known rules');
    return out;
  },
};

/* ---------- code: a word and its code ---------- */
const RULES = ['shift', 'reverse', 'opposite', 'number'];

/** One word in a code: { letters: [{ from, place, to, toPlace }], code }. by: the shift (shift rule only). */
export function encode(word, rule, by = 0) {
  const w = String(word).toUpperCase();
  if (rule === 'reverse') {
    const to = w.split('').reverse();
    return { letters: w.split('').map((c, k) => ({ from: c, place: placeOf(c), to: to[k], toPlace: placeOf(to[k]) })), code: to.join('') };
  }
  const letters = w.split('').map((c) => {
    const p = placeOf(c);
    if (rule === 'number') return { from: c, place: p, to: String(p), toPlace: p };
    const q = rule === 'opposite' ? 27 - p : ((((p + by - 1) % 26) + 26) % 26) + 1;
    return { from: c, place: p, to: letterAt(q), toPlace: q };
  });
  return { letters, code: rule === 'number' ? letters.map((l) => l.to).join('-') : letters.map((l) => l.to).join('') };
}

const RULE_SAY = (rule, by) => (rule === 'shift' ? `each letter ${by >= 0 ? '+' : '-'}${Math.abs(by)} in the alphabet` : rule === 'reverse' ? 'the word back to front' : rule === 'opposite' ? 'each letter to its opposite (A and Z, B and Y)' : 'each letter to its place (A = 1)');

const code = {
  compute(v) {
    const e = encode(v.word, v.rule, v.by || 0);
    const n = e.letters.length;
    const upto = v.upto === undefined ? n : v.upto;
    const sofar = e.letters.slice(0, upto).map((l) => l.to);
    const values = { code: e.code, sum: e.letters.reduce((s, l) => s + l.place, 0), length: n };
    const tracker = [['Rule', RULE_SAY(v.rule, v.by || 0)], ['Letters done', `${upto} of ${n}`]];
    if (upto > 0 && v.rule !== 'reverse') tracker.push(['Last letter', `${e.letters[upto - 1].from} (${e.letters[upto - 1].place}) to ${e.letters[upto - 1].to}`]);
    tracker.push(['Written as', upto ? `${sofar.join(v.rule === 'number' ? '-' : '')}${upto < n ? '...' : ''}` : 'not yet']);
    return { word: String(v.word).toUpperCase(), rule: v.rule, letters: e.letters, upto, code: e.code, values, tracker };
  },
  check(v) {
    const out = [];
    if (!/^[A-Za-z]{2,10}$/.test(v.word || '')) out.push('word is 2 to 10 letters');
    if (!RULES.includes(v.rule)) out.push(`rule is ${RULES.join(', ')}`);
    if (v.rule === 'shift' && !(Number.isInteger(v.by) && v.by !== 0 && Math.abs(v.by) < 26)) out.push('a shift needs by: a whole number 1 to 25 (or -1 to -25)');
    return out;
  },
};

export const SCENES = { series, code };
