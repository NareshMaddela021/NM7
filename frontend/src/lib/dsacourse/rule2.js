// DSA course (PLAN DSA-BEGINNER), rule 2: no concept before the lesson that teaches it, in course order (like the SQL
// course's lib/sqlcourse/rule2.js). TEACHES lists each idea a student could meet in code (a keyword, a built-in, a
// method, recursion) with the lesson that teaches it. A finished lesson's code (every solution, starter and cheat
// sheet line in Python and JavaScript) and the code in its words (text in `backticks`: prompts, hints, tutorials,
// steps, intro card, cheat sheet, quiz) may use only ideas taught in that lesson or earlier. Plain English is always
// allowed ("you will meet dictionaries in chapter 5", "count the letters"): only code and code-style words count.
// Java and C++ text is shown, not run, and follows the same lessons by hand (WRITING.md).
import { lessonsInOrder, positionOf } from './order';

/** { id, lesson, what, py?, js? }: py / js match the idea in that language's code (strings and comments removed). */
export const TEACHES = [
  { id: 'print', lesson: 'dsa-b1-1', what: 'print', py: /\bprint\s*\(/, js: /\bconsole\.log\s*\(/ },
  { id: 'input', lesson: 'dsa-b1-2', what: 'input()', py: /\binput\s*\(/ },
  { id: 'intdiv', lesson: 'dsa-b1-3', what: '// and %', py: /\/\/|%/, js: /%|Math\.floor\s*\(/ },
  // int() and float() turn typed text into a number: 1.3 needs them to read numbers (input() always gives text)
  { id: 'int', lesson: 'dsa-b1-3', what: 'int() and float()', py: /\b(int|float)\s*\(/ },
  { id: 'text', lesson: 'dsa-b1-4', what: 'text methods and len', py: /\.(upper|lower|strip|replace|split|startswith|endswith|find|count)\s*\(|\blen\s*\(|\bstr\s*\(/, js: /\.(toUpperCase|toLowerCase|trim|replace|split|startsWith|endsWith|indexOf)\s*\(|\.length\b|\bString\s*\(|\bNumber\s*\(|\bparseInt\s*\(/ },
  { id: 'if', lesson: 'dsa-b1-5', what: 'if, elif and else', py: /\b(if|elif|else)\b|\b(and|or|not)\b|==|!=|<=|>=/, js: /\b(if|else)\b|===|!==|&&|\|\||\?/ },
  { id: 'for', lesson: 'dsa-b1-6', what: 'for and range', py: /\bfor\b|\brange\s*\(/, js: /\bfor\b/ },
  { id: 'while', lesson: 'dsa-b1-7', what: 'while', py: /\bwhile\b|\bbreak\b|\bcontinue\b/, js: /\bwhile\b|\bbreak\b|\bcontinue\b/ },
  { id: 'list', lesson: 'dsa-b1-8', what: 'lists', py: /\[|\.append\s*\(|\.pop\s*\(/, js: /\[|\.push\s*\(|\.pop\s*\(/ },
  { id: 'function', lesson: 'dsa-b1-9', what: 'functions (def and return)', py: /\bdef\b|\breturn\b/, js: /\bfunction\b|\breturn\b|=>/ },
  { id: 'sum', lesson: 'dsa-b3-2', what: 'sum()', py: /\bsum\s*\(/, js: /\.reduce\s*\(/ },
  { id: 'maxmin', lesson: 'dsa-2-2', what: 'max() and min()', py: /\b(max|min)\s*\(/, js: /\bMath\.(max|min)\s*\(/ },
  { id: 'slice', lesson: 'dsa-b4-2', what: 'slices and [::-1]', py: /\[[^\]\n]*:[^\]\n]*\]/, js: /\.(slice|reverse)\s*\(/ },
  { id: 'ord', lesson: 'dsa-b4-3', what: 'ord() and chr()', py: /\b(ord|chr)\s*\(/, js: /\.charCodeAt\s*\(|String\.fromCharCode\s*\(/ },
  { id: 'join', lesson: 'dsa-b4-4', what: 'join', py: /\.join\s*\(/, js: /\.join\s*\(/ },
  { id: 'dict', lesson: 'dsa-b5-1', what: 'dictionaries', py: /\bdict\s*\(|\{\s*\}|\{[^{}\n]*:[^{}\n]*\}|\.(get|items|keys|values)\s*\(/, js: /\bnew Map\s*\(|(?:=|return|\(|,)\s*\{\s*\}|\.(get|set)\s*\(|\bObject\.(keys|values|entries)\s*\(/ },
  { id: 'set', lesson: 'dsa-3-4', what: 'sets', py: /\bset\s*\(|\.add\s*\(/, js: /\bnew Set\s*\(|\.add\s*\(/ },
  { id: 'recursion', lesson: 'dsa-10-1', what: 'recursion (a function that calls itself)' },
  { id: 'memo', lesson: 'dsa-10-3', what: 'memoization helpers', py: /\b(lru_cache|cache)\b/ },
  { id: 'sort', lesson: 'dsa-6-6', what: 'built-in sort', py: /\bsorted\s*\(|\.sort\s*\(/, js: /\.sort\s*\(/ },
  { id: 'bisect', lesson: 'dsa-7-5', what: 'bisect', py: /\bbisect\b/ },
  { id: 'deque', lesson: 'dsa-8-5', what: 'deque', py: /\bdeque\b/ },
  { id: 'class', lesson: 'dsa-9-1', what: 'classes (nodes)', py: /\bclass\b/, js: /\bclass\b/ },
  { id: 'heapq', lesson: 'dsa-12-2', what: 'heapq', py: /\bheapq\b|\bheappush\b|\bheappop\b/ },
  { id: 'bits', lesson: 'dsa-16-1', what: 'bit operators', py: /<<|>>|\^|&|\||~/, js: /<<|>>|\^|(?<!&)&(?!&)|(?<!\|)\|(?!\|)|~/ },
];

/** Code with its strings and comments blanked (so "if" inside a printed sentence is not code). */
export function codeOnly(code, lang) {
  const src = String(code || '');
  const re = lang === 'python'
    ? /("""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|#[^\n]*)/g
    : /(`(?:\\.|[^`\\])*`|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|\/\/[^\n]*|\/\*[\s\S]*?\*\/)/g;
  return src.replace(re, (m) => (m.startsWith('#') || m.startsWith('//') || m.startsWith('/*') ? ' ' : '""'));
}

/** Does this code call `fn` from inside its own body (recursion)? Python: def fn ... fn( again; JavaScript likewise. */
export function recursive(code, fn, lang) {
  if (!fn) return false;
  const name = lang === 'python' ? fn : String(fn).replace(/_+([a-z0-9])/gi, (_, c) => c.toUpperCase());
  const calls = (codeOnly(code, lang).match(new RegExp(`\\b${name}\\s*\\(`, 'g')) || []).length;
  return calls > 1; // the definition is one
}

/** The ideas a piece of code uses: [teach ids]. */
export function ideasIn(code, lang, fn = '') {
  const c = codeOnly(code, lang);
  const out = TEACHES.filter((t) => (lang === 'python' ? t.py : t.js)?.test(c)).map((t) => t.id);
  if (recursive(code, fn, lang)) out.push('recursion');
  return out;
}

/** The code-style words of a text (inside `backticks`). */
export const codeSpans = (text) => [...String(text || '').matchAll(/`([^`]+)`/g)].map((m) => m[1]);

/** The ideas a lesson may not use yet, as [{ id, what, lesson }]: those taught after `lessonId`. */
export function notYet(lessonId) {
  const at = positionOf(lessonId);
  return TEACHES.filter((t) => positionOf(t.lesson) > at);
}

/** The problems of one piece: [`<where>: uses <what> before <lesson display>`]. A code span in prose is checked as
 *  Python (chapter 1) or as both languages (after it). */
export function rule2Problems(lessonId, where, { code = null, lang = 'python', fn = '', text = null } = {}) {
  const later = new Map(notYet(lessonId).map((t) => [t.id, t]));
  if (!later.size) return [];
  const found = new Set();
  if (code != null) ideasIn(code, lang, fn).forEach((x) => found.add(x));
  for (const span of codeSpans(text)) {
    ['python', 'javascript'].forEach((l) => ideasIn(span, l).forEach((x) => found.add(x)));
  }
  const name = (id) => { const l = lessonsInOrder().find((x) => x.id === id); return l ? `${l.display} ${l.title}` : id; };
  return [...found].filter((x) => later.has(x)).map((x) => `${where}: uses ${later.get(x).what} before ${name(later.get(x).lesson)}`);
}
