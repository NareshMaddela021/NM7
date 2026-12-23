// JavaScript course, rule 2: nothing before the lesson that teaches it (the twin of lib/pycourse/rule2.js). TEACHES
// lists each idea a student could meet in code with the lesson that teaches it. A finished lesson's code (solutions,
// starters, cheat sheet code, the step-through programs) and the code in its words (text in `backticks`) may use only
// ideas taught in that lesson or earlier. Plain words are always allowed ("you will meet arrays in chapter 6"). Some
// ideas cannot be seen in code by a pattern (a loop inside a loop, methods that use this, break inside a loop, which
// switch already uses in 3.5): writers keep to them by hand (WRITING.md).
import { codeOnly, codeSpans } from '../dsacourse/rule2';
import { lessonName, positionOf } from './order';

const STR_METHODS = 'toUpperCase|toLowerCase|trim|trimStart|trimEnd|includes|indexOf|lastIndexOf|startsWith|endsWith|split|replace|replaceAll|repeat|padStart|padEnd';
// built-in things made with new before classes: not a class of the student's own
const BUILT_IN = 'Map|Set|Error|TypeError|RangeError|SyntaxError|ReferenceError|Date|Promise|Array|Object';

/** { id, lesson, what, re }: re matches the idea in JavaScript code with strings, template literals and comments
 *  blanked (a template literal's ${...} parts are code and are checked too). */
export const TEACHES = [
  { id: 'log', lesson: 'js-1-1', what: 'console.log', re: /\bconsole\.log\s*\(/ },
  { id: 'variable', lesson: 'js-2-1', what: 'let and const', re: /\b(let|const|var)\b/ },
  { id: 'maths', lesson: 'js-2-2', what: 'maths operators (+ - * / % **)', re: /[-+*/%]/ },
  { id: 'mathfns', lesson: 'js-2-2', what: 'Math.round, Math.floor and the other Math functions', re: /\bMath\.(round|floor|ceil|abs|trunc|pow|sqrt)\s*\(/ },
  { id: 'length', lesson: 'js-2-3', what: '.length', re: /\.length\b/ },
  { id: 'template', lesson: 'js-2-3', what: 'template literals', template: true },
  { id: 'prompt', lesson: 'js-2-4', what: 'prompt()', re: /\bprompt\s*\(/ },
  { id: 'types', lesson: 'js-2-5', what: 'Number(), String(), parseInt() and typeof', re: /\b(Number|String|Boolean|parseInt|parseFloat)\s*\(|\btypeof\b|\.toFixed\s*\(/ },
  { id: 'nothing', lesson: 'js-2-6', what: 'null, undefined and NaN', re: /\b(null|undefined|NaN)\b|\bisNaN\s*\(/ },
  { id: 'compare', lesson: 'js-3-1', what: 'true, false and comparisons', re: /\b(true|false)\b|===|!==|==|!=|<=|>=|<|(?<!=)>/ },
  { id: 'if', lesson: 'js-3-2', what: 'if and else', re: /\b(if|else)\b/ },
  { id: 'elseif', lesson: 'js-3-3', what: 'else if', re: /\belse\s+if\b/ },
  { id: 'logic', lesson: 'js-3-4', what: '&&, || and !', re: /&&|\|\||!(?!=)/ },
  { id: 'switch', lesson: 'js-3-5', what: 'switch (case, default and break)', re: /\b(switch|case|break)\b/ },
  { id: 'ternary', lesson: 'js-3-6', what: 'the ternary operator (? :)', re: /(?<!\?)\?(?![.?])[^\n:?]*:/ },
  { id: 'while', lesson: 'js-4-1', what: 'while', re: /\bwhile\b|\bdo\s*\{/ },
  { id: 'for', lesson: 'js-4-2', what: 'for', re: /\bfor\s*\(/ },
  { id: 'continue', lesson: 'js-4-3', what: 'continue', re: /\bcontinue\b/ },
  { id: 'maxmin', lesson: 'js-4-4', what: 'Math.max and Math.min', re: /\bMath\.(max|min)\s*\(/ },
  { id: 'index', lesson: 'js-5-1', what: 'index and slice', re: /[\w$)\]"]\s*\[|\.(slice|substring|charAt|at)\s*\(/ },
  { id: 'strmethods', lesson: 'js-5-2', what: 'string methods', re: new RegExp(`\\.(${STR_METHODS})\\s*\\(`) },
  { id: 'forof', lesson: 'js-5-3', what: 'for..of', re: /\bfor\s*\([^;)]*\bof\b/ },
  { id: 'charcode', lesson: 'js-5-4', what: 'charCodeAt and String.fromCharCode', re: /\.charCodeAt\s*\(|\bString\.fromCharCode\s*\(/ },
  { id: 'array', lesson: 'js-6-1', what: 'arrays', re: /(^|[=(,:?]|\breturn|\bof)\s*\[|\bnew\s+Array\b|\bArray\.(from|of|isArray)\b|\.join\s*\(/m },
  { id: 'arraymethods', lesson: 'js-6-3', what: 'push, pop, shift, unshift and splice', re: /\.(push|pop|shift|unshift|splice)\s*\(/ },
  { id: 'sort', lesson: 'js-6-5', what: 'sort and reverse', re: /\.(sort|reverse)\s*\(/ },
  { id: 'nested', lesson: 'js-6-6', what: 'arrays inside arrays', re: /\]\s*\[|\[\s*\[/ },
  { id: 'object', lesson: 'js-7-1', what: 'objects', re: /(^|[=(,:?]|\breturn)\s*\{\s*(\}|$)|\{[^{}\n]*\w\s*:[^{}\n]*\}/m },
  { id: 'objloop', lesson: 'js-7-2', what: 'for..in and Object.keys, values and entries', re: /\bfor\s*\([^;)]*\bin\b|\bObject\.(keys|values|entries)\s*\(|\bin\b/ },
  { id: 'mapset', lesson: 'js-7-4', what: 'Map and Set', re: /\bnew\s+(Map|Set)\b|\.(has|add)\s*\(/ },
  { id: 'json', lesson: 'js-7-5', what: 'JSON', re: /\bJSON\.(parse|stringify)\b/ },
  { id: 'function', lesson: 'js-8-1', what: 'functions', re: /\bfunction\b/ },
  { id: 'return', lesson: 'js-8-2', what: 'return', re: /\breturn\b/ },
  { id: 'default', lesson: 'js-8-3', what: 'default parameters', re: /\bfunction\s*[\w$]*\s*\([^)]*[^=!<>]=[^=>]|\(([^()]*[^=!<>])?=[^=>][^()]*\)\s*=>/ },
  { id: 'arrow', lesson: 'js-8-4', what: 'arrow functions', re: /=>/ },
  { id: 'recursion', lesson: 'js-8-6', what: 'recursion (a function that calls itself)' },
  { id: 'try', lesson: 'js-9-2', what: 'try and catch', re: /\b(try|catch|finally)\b/ },
  { id: 'throw', lesson: 'js-9-3', what: 'throw', re: /\bthrow\b|\bnew\s+\w*Error\s*\(/ },
  { id: 'map', lesson: 'js-10-1', what: 'map and forEach', re: /\.(map|forEach)\s*\(/ },
  { id: 'filter', lesson: 'js-10-2', what: 'filter', re: /\.filter\s*\(/ },
  { id: 'reduce', lesson: 'js-10-3', what: 'reduce', re: /\.reduce\s*\(/ },
  { id: 'find', lesson: 'js-10-4', what: 'find, some and every', re: /\.(find|findIndex|some|every)\s*\(/ },
  { id: 'spread', lesson: 'js-10-5', what: 'spread and destructuring', re: /\.\.\.(?=[\w$[{(])|\b(const|let|var)\s*[[{]/ },
  { id: 'class', lesson: 'js-11-1', what: 'classes (class, constructor, this, new)', re: new RegExp(`\\bclass\\b|\\bconstructor\\s*\\(|\\bthis\\b|\\bnew\\s+(?!(${BUILT_IN})\\b)[A-Z]`) },
  { id: 'extends', lesson: 'js-11-3', what: 'extends and super', re: /\b(extends|super)\b/ },
  { id: 'document', lesson: 'js-12-1', what: 'document and the web page', re: /\b(document|window)\b/ },
  { id: 'select', lesson: 'js-12-2', what: 'querySelector and getElementById', re: /\.(querySelector|querySelectorAll|getElementById|getElementsByClassName|getElementsByTagName)\s*\(/ },
  { id: 'change', lesson: 'js-12-3', what: 'textContent, innerHTML and style', re: /\.(textContent|innerText|innerHTML|style|classList)\b/ },
  { id: 'events', lesson: 'js-12-4', what: 'events (addEventListener)', re: /\.addEventListener\s*\(|\.on(click|input|change|submit|keydown)\b/ },
  { id: 'create', lesson: 'js-12-5', what: 'createElement and appendChild', re: /\.(createElement|appendChild|append|prepend|removeChild)\s*\(/ },
  { id: 'timers', lesson: 'js-13-1', what: 'setTimeout and setInterval', re: /\b(setTimeout|setInterval|clearTimeout|clearInterval)\s*\(/ },
  { id: 'promise', lesson: 'js-13-2', what: 'promises (then and catch)', re: /\bPromise\b|\.then\s*\(|\.catch\s*\(/ },
  { id: 'async', lesson: 'js-13-3', what: 'async and await', re: /\b(async|await)\b/ },
  { id: 'fetch', lesson: 'js-13-4', what: 'fetch', re: /\bfetch\s*\(/ },
];

const STRINGS = /"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'/g;
const COMMENTS = /\/\/[^\n]*|\/\*[\s\S]*?\*\//g;
const TEMPLATES = /`(?:\\.|[^`\\])*`/g;

/** The code without its "" and '' strings (blanked), template literals and comments kept. */
const noQuotes = (code) => String(code || '').replace(STRINGS, '""');
/** Does the code have a comment (// or /* outside text)? Comments are taught in 1.3. */
const hasComment = (code) => /\/\/|\/\*/.test(noQuotes(code).replace(TEMPLATES, '""'));
/** The template literals of the code ("" and '' strings and comments left out). */
const templates = (code) => noQuotes(code).replace(COMMENTS, ' ').match(TEMPLATES) || [];
/** The ${...} parts of the code's template literals: code like any other. */
const holes = (code) => templates(code).flatMap((t) => [...t.matchAll(/\$\{([^{}]*)\}/g)].map((m) => m[1]));

/** The body of the block that opens at `open` (the index of a {), by counting braces. */
function blockAt(c, open) {
  let depth = 0;
  for (let k = open; k < c.length; k += 1) {
    if (c[k] === '{') depth += 1;
    else if (c[k] === '}' && --depth === 0) return c.slice(open + 1, k);
  }
  return c.slice(open + 1);
}

/** Does a function call itself from inside its own body? (function name(...) { ... name( ... } or const name = (...) =>
 *  { ... name( ... }) */
function recursive(code) {
  const c = codeOnly(code, 'javascript');
  const heads = [...c.matchAll(/\bfunction\s+([A-Za-z_$][\w$]*)\s*\([^)]*\)\s*\{|\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:function\b[^{]*|\([^)]*\)\s*=>\s*|[A-Za-z_$][\w$]*\s*=>\s*)\{/g)];
  return heads.some((m) => new RegExp(`(^|[^.\\w$])${(m[1] || m[2]).replace(/\$/g, '\\$')}\\s*\\(`).test(blockAt(c, m.index + m[0].length - 1)));
}

/** The ideas a piece of JavaScript code uses: [teach ids]. */
export function ideasIn(code) {
  const c = [codeOnly(code, 'javascript'), ...holes(code)].join('\n');
  const out = TEACHES.filter((t) => t.re?.test(c)).map((t) => t.id);
  if (templates(code).length) out.push('template');
  if (recursive(code)) out.push('recursion');
  if (hasComment(code)) out.push('comment');
  return out;
}

const COMMENT = { id: 'comment', lesson: 'js-1-3', what: 'comments (// and /* */)' };
const ALL = [...TEACHES, COMMENT];

/** The ideas taught after this lesson. */
export const notYet = (lessonId) => { const at = positionOf(lessonId); return ALL.filter((t) => positionOf(t.lesson) > at); };

/** The problems of one piece: [`<where>: uses <what> before <lesson>`]. allow: ids this piece may use anyway (0.7's
 *  typing tasks copy a console.log line before 1.1). */
export function rule2Problems(lessonId, where, { code = null, text = null, allow = [] } = {}) {
  const later = new Map(notYet(lessonId).filter((t) => !allow.includes(t.id)).map((t) => [t.id, t]));
  if (!later.size) return [];
  const found = new Set();
  if (code != null) ideasIn(code).forEach((x) => found.add(x));
  for (const span of codeSpans(text)) ideasIn(span).forEach((x) => found.add(x));
  return [...found].filter((x) => later.has(x)).map((x) => `${where}: uses ${later.get(x).what} before ${lessonName(later.get(x).lesson)}`);
}
