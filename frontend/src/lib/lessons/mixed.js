// nm7 Courses: a "put the steps in order" exercise shows its steps mixed up, the same way every time for the same
// exercise and never already in order (the Python and JavaScript courses' Chapter 0, the Excel course's action lessons).
// The steps are stored in the right order; the answer is the order picked, as indexes into them.

/** The steps' indexes mixed up, the same way every time for this id (never 0, 1, 2, ...). */
export function mixed(id, steps) {
  let seed = [...String(id)].reduce((n, c) => (n * 31 + c.charCodeAt(0)) >>> 0, 7);
  const rnd = () => { seed = (seed * 1103515245 + 12345) >>> 0; return seed / 2 ** 32; };
  const idx = steps.map((_, k) => k);
  for (let k = idx.length - 1; k > 0; k -= 1) { const j = Math.floor(rnd() * (k + 1)); [idx[k], idx[j]] = [idx[j], idx[k]]; }
  if (idx.every((x, k) => x === k)) idx.push(idx.shift());
  return idx;
}

/** Is the order picked (indexes into the steps) the right one? */
export const inOrder = (steps, pick) => Array.isArray(pick) && pick.length === steps.length && pick.every((x, k) => x === k);
