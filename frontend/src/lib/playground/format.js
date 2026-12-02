// How the playground shows a value that the visitor's code prints (console.log in the JS / TS worker): strings as
// they are, everything else in a short readable form. Output is capped so an endless print loop can't flood the page.

export const MAX_LINES = 2000;
export const MAX_CHARS = 200_000;

export function show(v, depth = 0, seen = new Set()) {
  if (typeof v === 'string') return depth ? JSON.stringify(v) : v;
  if (v === null || v === undefined || typeof v === 'number' || typeof v === 'boolean') return String(v);
  if (typeof v === 'bigint') return `${v}n`;
  if (typeof v === 'symbol') return v.toString();
  if (typeof v === 'function') return `[Function ${v.name || '(anonymous)'}]`;
  if (v instanceof Error) return v.stack && !depth ? String(v.stack) : `${v.name}: ${v.message}`;
  if (seen.has(v)) return '[Circular]';
  if (depth > 3) return Array.isArray(v) ? '[Array]' : '[Object]';
  seen.add(v);
  try {
    if (Array.isArray(v)) return `[ ${v.slice(0, 100).map((x) => show(x, depth + 1, seen)).join(', ')}${v.length > 100 ? `, ... ${v.length - 100} more` : ''} ]`;
    if (v instanceof Map) return `Map(${v.size}) { ${[...v].slice(0, 50).map(([k, x]) => `${show(k, depth + 1, seen)} => ${show(x, depth + 1, seen)}`).join(', ')} }`;
    if (v instanceof Set) return `Set(${v.size}) { ${[...v].slice(0, 50).map((x) => show(x, depth + 1, seen)).join(', ')} }`;
    if (v instanceof Date) return v.toISOString();
    const keys = Object.keys(v);
    const name = v.constructor && v.constructor !== Object ? `${v.constructor.name} ` : '';
    return `${name}{ ${keys.slice(0, 50).map((k) => `${/^[A-Za-z_$][\w$]*$/.test(k) ? k : JSON.stringify(k)}: ${show(v[k], depth + 1, seen)}`).join(', ')}${keys.length > 50 ? ', ...' : ''} }`;
  } catch {
    return String(v);
  } finally {
    seen.delete(v);
  }
}

/** A sink that keeps at most MAX_LINES lines / MAX_CHARS characters, then says once that the rest was cut. */
export function capped(send) {
  let lines = 0;
  let chars = 0;
  let cut = false;
  return (stream, text) => {
    if (cut) return;
    lines += 1;
    chars += text.length;
    if (lines > MAX_LINES || chars > MAX_CHARS) { cut = true; send('stderr', '[output cut: too much was printed]'); return; }
    send(stream, text);
  };
}
