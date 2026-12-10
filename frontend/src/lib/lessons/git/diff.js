// nm7 Courses, Git and GitHub basics: line diffs for the simulated Git (model.js). lineDiff gives the file box and
// git diff their added and removed lines; diff3 is the three-way merge git merge uses, with Git's conflict markers when
// both sides changed the same lines.

const split = (t) => (t === '' ? [] : String(t).split('\n'));

/** Longest common subsequence pairs [[i, j]] between line lists a and b. */
function lcs(a, b) {
  const n = a.length;
  const m = b.length;
  const dp = Array.from({ length: n + 1 }, () => new Array(m + 1).fill(0));
  for (let i = n - 1; i >= 0; i -= 1) for (let j = m - 1; j >= 0; j -= 1) dp[i][j] = a[i] === b[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
  const pairs = [];
  let i = 0;
  let j = 0;
  while (i < n && j < m) {
    if (a[i] === b[j]) { pairs.push([i, j]); i += 1; j += 1; } else if (dp[i + 1][j] >= dp[i][j + 1]) i += 1; else j += 1;
  }
  return pairs;
}

/** The lines of `after` against `before`: [{ t, s: 'same' | 'add' | 'del' }] in reading order (removed before added). */
export function lineDiff(before, after) {
  const a = split(before);
  const b = split(after);
  const out = [];
  let i = 0;
  let j = 0;
  for (const [pi, pj] of [...lcs(a, b), [a.length, b.length]]) {
    while (i < pi) out.push({ t: a[i++], s: 'del' });
    while (j < pj) out.push({ t: b[j++], s: 'add' });
    if (pi < a.length) { out.push({ t: a[pi], s: 'same' }); i = pi + 1; j = pj + 1; }
  }
  return out;
}

/** { added, removed } line counts between two texts. */
export function diffCount(before, after) {
  const d = lineDiff(before ?? '', after ?? '');
  return { added: d.filter((x) => x.s === 'add').length, removed: d.filter((x) => x.s === 'del').length };
}

const same = (x, y) => x.length === y.length && x.every((v, k) => v === y[k]);

/**
 * Three-way merge of texts: base, ours, theirs. Lines both sides kept unchanged anchor the merge; between anchors a
 * side that changed wins, the same change on both sides is taken once, and different changes become a conflict block:
 *   <<<<<<< ours / our lines / ======= / their lines / >>>>>>> theirs
 * Returns { text, conflict }.
 */
export function diff3(base, ours, theirs, oursName = 'HEAD', theirsName = 'theirs') {
  const O = split(base);
  const A = split(ours);
  const B = split(theirs);
  const ma = new Map(lcs(O, A));
  const mb = new Map(lcs(O, B));
  const anchors = [];
  for (let k = 0; k < O.length; k += 1) if (ma.has(k) && mb.has(k)) anchors.push([k, ma.get(k), mb.get(k)]);
  anchors.push([O.length, A.length, B.length]);
  const out = [];
  let conflict = false;
  let o = 0;
  let a = 0;
  let b = 0;
  for (const [ko, ka, kb] of anchors) {
    const co = O.slice(o, ko);
    const ca = A.slice(a, ka);
    const cb = B.slice(b, kb);
    if (same(ca, co)) out.push(...cb);
    else if (same(cb, co)) out.push(...ca);
    else if (same(ca, cb)) out.push(...ca);
    else { conflict = true; out.push(`<<<<<<< ${oursName}`, ...ca, '=======', ...cb, `>>>>>>> ${theirsName}`); }
    if (ko < O.length) out.push(O[ko]);
    o = ko + 1;
    a = ka + 1;
    b = kb + 1;
  }
  return { text: out.join('\n'), conflict };
}
