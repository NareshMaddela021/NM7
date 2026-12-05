// Values between the JavaScript coding engine and the page (engine-coding-js.js): big whole numbers as BigInt going in,
// answers as JSON text coming out (BigInt as digits), and the line number of an error in the person's code.

const SAFE = BigInt(Number.MAX_SAFE_INTEGER);

/** rawjson node -> JavaScript value (whole numbers past 2^53 as BigInt). */
export function toValue(n) {
  if (n.t === 'num') {
    if (!/[.eE]/.test(n.v)) { const b = BigInt(n.v); return b > SAFE || b < -SAFE ? b : Number(n.v); }
    return Number(n.v);
  }
  if (n.t === 'arr') return n.v.map(toValue);
  if (n.t === 'obj') return Object.fromEntries(n.v.map(([k, x]) => [k, toValue(x)]));
  return n.v;
}

/** A JavaScript answer -> JSON text, BigInt as digits, undefined as null. */
export function toJson(x) {
  if (typeof x === 'bigint') return x.toString();
  if (typeof x === 'number') return Number.isFinite(x) ? JSON.stringify(x) : 'null';
  if (x === undefined || x === null) return 'null';
  if (Array.isArray(x)) return `[${x.map(toJson).join(',')}]`;
  if (typeof x === 'object') return `{${Object.entries(x).map(([k, v]) => `${JSON.stringify(k)}:${toJson(v)}`).join(',')}}`;
  return JSON.stringify(x);
}

/** "Line 3: TypeError: ..." from an error thrown in the person's code (new Function adds 2 lines at the top). */
export function where(e) {
  const m = /solution\.js:(\d+):(\d+)/.exec(String(e?.stack || ''));
  const text = `${e?.name || 'Error'}: ${e?.message ?? String(e)}`;
  return m ? `Line ${Math.max(1, Number(m[1]) - 2)}: ${text}` : text;
}
