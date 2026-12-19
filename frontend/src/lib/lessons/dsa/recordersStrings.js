// nm7 Courses, DSA course (PLAN DSA-BEGINNER): the recorders of the new lessons in chapters 4 and 5 (Strings, and the
// first two Hashing lessons). Like every recorder (recorders.js), each one RUNS the idea on the lesson's input and
// records a snapshot at every step that matters, so what a lesson shows is what really happens. The helpers are a small
// copy of recorders.js's (this file is imported by it, so it cannot import from it).
//
// The views are the usual array view (letters or words in boxes, with pointers and marks). A dictionary is drawn as two
// rows of boxes, "keys" and "values", where the box under a key holds its value.

const LIMIT = 400;
const clean = (o) => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== undefined));
const copy = (x) => JSON.parse(JSON.stringify(x));
const need = (cond, msg) => { if (!cond) throw new Error(`dsa recorder: ${msg}`); };

function recorder() {
  const trace = [];
  const rec = {
    trace, checks: 0,
    snap(line, vars, ...views) {
      if (trace.length >= LIMIT) throw new Error('dsa recorder: too many steps');
      trace.push({ line, vars: copy(vars), checks: rec.checks, views });
    },
  };
  return rec;
}

const arrayView = (items, o = {}) => clean({ kind: 'array', name: o.name, items: copy(items), ptrs: o.ptrs, found: o.found ?? undefined,
  scan: o.scan ?? undefined, win: o.win, marks: o.marks && Object.keys(o.marks).length ? { ...o.marks } : undefined });
const text = (s) => need(typeof s === 'string' && s.length >= 1 && s.length <= 14, 'needs a word of 1 to 14 letters');

/** 4.1 Characters and index: walk the letters of s by index, from 0, looking for the letter `find`. Stops at the first
 *  match ("found"), else "notfound" after the last index (length - 1). checks = letters looked at.
 *  "pastEnd": the walk goes on to index length, one past the last letter, where there is no box ("error"). */
function charWalk({ s, find }, variant) {
  text(s);
  const ch = [...s];
  const r = recorder();
  r.snap('start', [['length', ch.length], ['last index', ch.length - 1]], arrayView(ch, { name: 's' }));
  for (let i = 0; i < ch.length + (variant === 'pastEnd' ? 1 : 0); i += 1) {
    if (i === ch.length) {
      r.snap('error', [['i', i], ['s[i]', 'error: no box here']], arrayView(ch, { name: 's' }));
      return { trace: r.trace, other: ch.length };
    }
    r.checks += 1;
    r.snap('look', [['i', i], ['s[i]', ch[i]]], arrayView(ch, { name: 's', ptrs: { i }, scan: i }));
    if (ch[i] === find) {
      r.snap('found', [['i', i], ['s[i]', ch[i]], ['answer', i]], arrayView(ch, { name: 's', ptrs: { i }, found: i }));
      return { trace: r.trace, other: ch.length };
    }
  }
  r.snap('notfound', [['answer', -1]], arrayView(ch, { name: 's' }));
  return { trace: r.trace, other: ch.length };
}

/** 4.2 Reverse: build a new word by reading s from its last index down to index 0, adding each letter at the end.
 *  "stopAtOne": the walk stops before index 0, so the first letter is never added. checks = letters added. */
function reverseString({ s }, variant) {
  text(s);
  const ch = [...s];
  const out = [];
  const r = recorder();
  const stop = variant === 'stopAtOne' ? 1 : 0;
  r.snap('start', [['i', ch.length - 1], ['new word', '']], arrayView(ch, { name: 's' }), arrayView(out, { name: 'new word' }));
  for (let i = ch.length - 1; i >= stop; i -= 1) {
    out.push(ch[i]);
    r.checks += 1;
    r.snap('take', [['i', i], ['s[i]', ch[i]], ['new word', out.join('')]], arrayView(ch, { name: 's', ptrs: { i }, scan: i }), arrayView(out, { name: 'new word', found: out.length - 1 }));
  }
  r.snap('done', [['new word', out.join('')], ['same as s', out.join('') === s]], arrayView(ch, { name: 's' }), arrayView(out, { name: 'new word' }));
  return { trace: r.trace, other: ch.length };
}

/** 4.3 Count vowels: look at every letter; a vowel (a, e, i, o, u, small or capital) adds 1 to the count.
 *  "smallOnly": only small vowels are counted, so a capital vowel like the A of Asha is missed. checks = letters. */
function countVowels({ s }, variant) {
  text(s);
  const ch = [...s];
  const vowels = variant === 'smallOnly' ? 'aeiou' : 'aeiouAEIOU';
  const marks = {};
  let count = 0;
  const r = recorder();
  r.snap('start', [['vowels', 0]], arrayView(ch, { name: 's' }));
  for (let i = 0; i < ch.length; i += 1) {
    r.checks += 1;
    if (vowels.includes(ch[i])) {
      count += 1;
      marks[i] = 'ok';
      r.snap('vowel', [['i', i], ['s[i]', ch[i]], ['vowels', count]], arrayView(ch, { name: 's', ptrs: { i }, marks }));
    } else {
      marks[i] = 'dim';
      r.snap('skip', [['i', i], ['s[i]', ch[i]], ['vowels', count]], arrayView(ch, { name: 's', ptrs: { i }, marks }));
    }
  }
  r.snap('done', [['answer', count]], arrayView(ch, { name: 's', marks }));
  return { trace: r.trace, other: ch.length };
}

/** 4.4 Join: build one text from a list of words: add each word, then a separator if it is not the last word.
 *  "sepAfterEach": the separator is added after every word, so the text ends with an extra one. checks = pieces. */
function joinWords({ words, sep }, variant) {
  need(Array.isArray(words) && words.length >= 1 && words.length <= 6 && words.every((w) => typeof w === 'string'), 'joinWords needs 1 to 6 words');
  need(typeof sep === 'string' && sep.length === 1, 'joinWords needs a one-letter separator');
  const pieces = [];
  const r = recorder();
  r.snap('start', [['result', '']], arrayView(words, { name: 'words' }), arrayView(pieces, { name: 'pieces' }));
  words.forEach((w, i) => {
    pieces.push(w);
    r.checks += 1;
    r.snap('add', [['i', i], ['words[i]', w], ['result', pieces.join('')]], arrayView(words, { name: 'words', ptrs: { i }, scan: i }), arrayView(pieces, { name: 'pieces', found: pieces.length - 1 }));
    if (i < words.length - 1 || variant === 'sepAfterEach') {
      pieces.push(sep);
      r.checks += 1;
      r.snap('sep', [['i', i], ['result', pieces.join('')]], arrayView(words, { name: 'words', ptrs: { i } }), arrayView(pieces, { name: 'pieces', found: pieces.length - 1 }));
    }
  });
  r.snap('done', [['result', pieces.join('')]], arrayView(words, { name: 'words' }), arrayView(pieces, { name: 'pieces' }));
  return { trace: r.trace, other: words.length };
}

/** 5.1 Dictionary basics: a list of steps on a dictionary, drawn as a keys row and a values row. ops: [["put", key,
 *  value] | ["get", key]]. A put of a new key adds a pair at the end; a put of a key already there replaces its value
 *  (keys never repeat). A get of a key that is there reads its value; of a missing key it says "not found" (the code
 *  checks first). "noCheck": the code reads a missing key without checking, so the program stops with an error.
 *  checks = steps done. */
function dictOps({ ops }, variant) {
  need(Array.isArray(ops) && ops.length >= 1 && ops.length <= 8, 'dictOps needs 1 to 8 steps');
  const keys = [];
  const values = [];
  const r = recorder();
  const views = (o = {}) => [arrayView(keys, { name: 'keys', found: o.at }), arrayView(values, { name: 'values', found: o.at })];
  r.snap('start', [['pairs', 0]], ...views());
  for (const op of ops) {
    const [kind, key] = op;
    const at = keys.indexOf(key);
    r.checks += 1;
    if (kind === 'put') {
      if (at < 0) { keys.push(key); values.push(op[2]); } else values[at] = op[2];
      r.snap(at < 0 ? 'put' : 'update', [['key', key], ['value', op[2]], ['pairs', keys.length]], ...views({ at: at < 0 ? keys.length - 1 : at }));
    } else if (at >= 0) {
      r.snap('get', [['key', key], ['value', values[at]]], ...views({ at }));
    } else if (variant === 'noCheck') {
      r.snap('error', [['key', key], ['value', 'error: no such key']], ...views());
      return { trace: r.trace, other: ops.length };
    } else {
      r.snap('missing', [['key', key], ['value', 'not found']], ...views());
    }
  }
  r.snap('done', [['pairs', keys.length]], ...views());
  return { trace: r.trace, other: ops.length };
}

/** 5.2 Counting with a dictionary: for each letter of s, a letter seen before adds 1 to its count; a new letter starts
 *  at count 1. "noStart": the code always adds 1 to the old count, so the first new letter has no count to add to and
 *  the program stops with an error. checks = letters counted. */
function dictCount({ s }, variant) {
  text(s);
  const ch = [...s];
  const keys = [];
  const counts = [];
  const r = recorder();
  const views = (i, at) => [arrayView(ch, { name: 's', ptrs: i === undefined ? undefined : { i }, scan: i }), arrayView(keys, { name: 'keys', found: at }), arrayView(counts, { name: 'counts', found: at })];
  r.snap('start', [['different letters', 0]], ...views());
  for (let i = 0; i < ch.length; i += 1) {
    const c = ch[i];
    const at = keys.indexOf(c);
    r.checks += 1;
    if (at >= 0) {
      counts[at] += 1;
      r.snap('add', [['i', i], ['s[i]', c], [`count of ${c}`, counts[at]]], ...views(i, at));
    } else if (variant === 'noStart') {
      r.snap('error', [['i', i], ['s[i]', c], [`count of ${c}`, 'error: no count yet']], ...views(i));
      return { trace: r.trace, other: ch.length * ch.length };
    } else {
      keys.push(c);
      counts.push(1);
      r.snap('new', [['i', i], ['s[i]', c], [`count of ${c}`, 1]], ...views(i, keys.length - 1));
    }
  }
  r.snap('done', [['different letters', keys.length]], ...views());
  return { trace: r.trace, other: ch.length * ch.length };
}

/** name -> { run, cost, keys, variants } (the same shape as recorders.js RECORDERS). */
export const STRINGS_RECORDERS = {
  charWalk: { run: charWalk, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'look', 'found', 'notfound', 'error'], variants: ['pastEnd'] },
  reverseString: { run: reverseString, cost: ({ n }) => ({ mine: n, other: n }), keys: ['start', 'take', 'done'], variants: ['stopAtOne'] },
  countVowels: { run: countVowels, cost: ({ n }) => ({ mine: n, other: 5 * n }), keys: ['start', 'vowel', 'skip', 'done'], variants: ['smallOnly'] },
  joinWords: { run: joinWords, cost: ({ n }) => ({ mine: n, other: (n * (n + 1)) / 2 }), keys: ['start', 'add', 'sep', 'done'], variants: ['sepAfterEach'] },
  dictOps: { run: dictOps, cost: ({ n }) => ({ mine: 1, other: n }), keys: ['start', 'put', 'update', 'get', 'missing', 'error', 'done'], variants: ['noCheck'] },
  dictCount: { run: dictCount, cost: ({ n }) => ({ mine: n, other: n * n }), keys: ['start', 'new', 'add', 'error', 'done'], variants: ['noStart'] },
};
