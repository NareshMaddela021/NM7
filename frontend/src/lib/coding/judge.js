// Turning engine answers into per-case results: the input as people read it, and the check against the expected value.
import { signature } from './langs';
import { parse, same } from './rawjson';

/** The input of a case as people read it: "n = 7" (one line per parameter). */
export const inputText = (p, args) => signature(p).params.map((x, k) => `${x.name} = ${args[k] ?? ''}`).join('\n');

/** Compares answers that came back as JSON text (JavaScript, Java, C++) with the expected values. */
export function judge(p, cases, rows) {
  const { returns } = signature(p);
  return cases.map((c, k) => {
    const r = rows[k] || { got: null, out: '', error: 'Did not run.' };
    let ok = null;
    if (c.expected != null) {
      if (r.error || r.got == null) ok = false;
      else { try { ok = same(parse(r.got), parse(c.expected), returns); } catch { ok = false; } }
    }
    return { ok, input: inputText(p, c.args), expected: c.expected ?? '', got: r.got ?? '', out: r.out || '', error: r.error || '' };
  });
}
