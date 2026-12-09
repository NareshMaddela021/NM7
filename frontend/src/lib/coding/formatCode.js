// The practice page's Format button, for every practice language (C as C++), without loading a formatter.
// JavaScript, Java, C++: a new line after "{", ";" and before "}", indented by how deep the braces are (strings,
// comments and C++ #include lines are left as they are). Python: tabs to spaces, indentation in steps of 4, no spaces at
// the ends of lines, at most two blank lines in a row. Both keep the person's own line breaks.

const UNIT = { javascript: 2, java: 4, cpp: 4, c: 4, python: 4 };

/** Formatted code, or the same text when there is nothing to change. */
export function formatCode(lang, text) {
  const src = String(text ?? '').replace(/\r\n?/g, '\n');
  if (lang === 'python') return formatPython(src);
  return formatBraces(src, UNIT[lang] || 2);
}

function finish(lines) {
  const out = [];
  for (const l of lines) {
    if (!l.trim() && (!out.length || !out[out.length - 1].trim())) continue; // no leading or doubled blank lines
    out.push(l.replace(/[ \t]+$/, ''));
  }
  while (out.length && !out[out.length - 1].trim()) out.pop();
  return out.length ? `${out.join('\n')}\n` : '';
}

function formatBraces(src, unit) {
  const lines = [];
  let cur = '';
  let depth = 0;
  let paren = 0;
  let lineDepth = 0;
  const flush = () => {
    const t = cur.trim();
    lines.push(t ? ' '.repeat(Math.max(0, lineDepth + (paren > 0 ? 1 : 0)) * unit) + t : '');
    cur = '';
    lineDepth = depth;
  };
  const nextSolid = (from) => { let j = from; while (j < src.length && (src[j] === ' ' || src[j] === '\t')) j += 1; return j; };
  let i = 0;
  while (i < src.length) {
    const c = src[i];
    const two = src.slice(i, i + 2);
    if (!cur.trim() && c === '#') { // C++ preprocessor line: as it is
      const end = src.indexOf('\n', i);
      cur += src.slice(i, end < 0 ? src.length : end);
      i = end < 0 ? src.length : end;
      continue;
    }
    if (two === '//') {
      const end = src.indexOf('\n', i);
      cur += src.slice(i, end < 0 ? src.length : end);
      i = end < 0 ? src.length : end;
      continue;
    }
    if (two === '/*') {
      const end = src.indexOf('*/', i + 2);
      const stop = end < 0 ? src.length : end + 2;
      cur += src.slice(i, stop);
      i = stop;
      continue;
    }
    if (c === '"' || c === "'" || c === '`') {
      let j = i + 1;
      while (j < src.length && src[j] !== c) { if (src[j] === '\\') j += 1; else if (src[j] === '\n' && c !== '`') break; j += 1; }
      cur += src.slice(i, j + 1);
      i = j + 1;
      continue;
    }
    if (c === '\n') { flush(); i += 1; continue; }
    if (c === '(' || c === '[') paren += 1;
    if ((c === ')' || c === ']') && paren > 0) paren -= 1;
    if (c === '{') {
      const j = nextSolid(i + 1);
      const gap = /[)\w]$/.test(cur) ? ' ' : '';
      if (src[j] === '}') { cur += `${gap}{}`; i = j + 1; continue; }
      cur += `${gap}{`;
      flush();
      depth += 1;
      lineDepth = depth;
      i += 1;
      continue;
    }
    if (c === '}') {
      if (cur.trim()) flush();
      depth = Math.max(0, depth - 1);
      lineDepth = depth;
      cur = '}';
      i += 1;
      const j = nextSolid(i);
      const rest = src.slice(j, j + 8);
      if (/^(;|,|\)|else\b|catch\b|finally\b)/.test(rest)) { cur = /^[;,)]/.test(rest) ? '}' : '} '; i = j; continue; }
      flush();
      if (src[j] === '\n') i = j + 1;
      continue;
    }
    if (c === ';' && paren === 0) {
      cur += ';';
      const j = nextSolid(i + 1);
      i += 1;
      if (src.slice(j, j + 2) === '//') { cur += ' '; i = j; continue; } // keep a comment after ; on its line
      flush();
      if (src[j] === '\n') i = j + 1;
      continue;
    }
    cur += c;
    i += 1;
  }
  if (cur.trim()) flush();
  return finish(lines);
}

function formatPython(src) {
  const raw = src.split('\n').map((l) => l.replace(/^[ \t]+/, (s) => s.replace(/\t/g, '    ')));
  // which lines can be re-indented: not inside a triple-quoted string or open brackets
  const free = [];
  let tri = '';
  let open = 0;
  for (const l of raw) {
    free.push(!tri && open === 0);
    for (let i = 0; i < l.length; i += 1) {
      const t3 = l.slice(i, i + 3);
      if (tri) { if (t3 === tri) { tri = ''; i += 2; } continue; }
      if (t3 === '"""' || t3 === "'''") { tri = t3; i += 2; continue; }
      const c = l[i];
      if (c === '#') break;
      if (c === '"' || c === "'") { let j = i + 1; while (j < l.length && l[j] !== c) { if (l[j] === '\\') j += 1; j += 1; } i = j; continue; }
      if ('([{'.includes(c)) open += 1;
      if (')]}'.includes(c) && open > 0) open -= 1;
    }
  }
  const indents = raw.filter((l, k) => free[k] && l.trim()).map((l) => l.length - l.trimStart().length).filter((n) => n > 0);
  const step = indents.length ? Math.min(...indents) : 4;
  const lines = raw.map((l, k) => {
    if (!free[k] || !l.trim()) return l;
    const n = l.length - l.trimStart().length;
    return ' '.repeat(Math.round(n / step) * 4) + l.trimStart();
  });
  return finish(lines);
}
