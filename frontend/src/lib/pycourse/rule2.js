// Python course (PLAN PY), rule 2: nothing before the lesson that teaches it. TEACHES lists each idea a student could
// meet in code with the lesson that teaches it. A finished lesson's code (solutions, starters, cheat sheet code, the
// step-through programs) and the code in its words (text in `backticks`) may use only ideas taught in that lesson or
// earlier. Plain words are always allowed ("you will meet lists in chapter 6"). Some ideas cannot be seen in code by
// a pattern (a condition inside a condition, a loop inside a loop): writers keep to them by hand (WRITING.md).
import { codeOnly, codeSpans } from '../dsacourse/rule2';
import { lessonName, positionOf } from './order';

const STR_METHODS = 'upper|lower|strip|lstrip|rstrip|title|capitalize|swapcase|replace|count|find|rfind|index|startswith|endswith|split|join|isdigit|isalpha|isalnum|isupper|islower|isspace|center|ljust|rjust|zfill';

/** { id, lesson, what, re }: re matches the idea in Python code with strings and comments blanked. */
export const TEACHES = [
  { id: 'print', lesson: 'py-1-1', what: 'print', re: /\bprint\s*\(/ },
  { id: 'variable', lesson: 'py-2-1', what: 'variables', re: /^[ \t]*[A-Za-z_]\w*(\s*,\s*[A-Za-z_]\w*)*\s*=(?!=)/m },
  { id: 'maths', lesson: 'py-2-2', what: 'maths operators (+ - * / // % **)', re: /[-+*/%]/ },
  { id: 'mathfns', lesson: 'py-2-2', what: 'round() and abs()', re: /\b(round|abs)\s*\(/ },
  { id: 'len', lesson: 'py-2-3', what: 'len()', re: /\blen\s*\(/ },
  { id: 'input', lesson: 'py-2-4', what: 'input()', re: /\binput\s*\(/ },
  { id: 'types', lesson: 'py-2-5', what: 'int(), float(), str() and type()', re: /\b(int|float|str|type)\s*\(/ },
  { id: 'compare', lesson: 'py-3-1', what: 'True, False and comparisons', re: /\b(True|False)\b|==|!=|<=|>=|<|>|\bbool\s*\(/ },
  { id: 'if', lesson: 'py-3-2', what: 'if and else', re: /\b(if|else)\b/ },
  { id: 'elif', lesson: 'py-3-3', what: 'elif', re: /\belif\b/ },
  { id: 'logic', lesson: 'py-3-4', what: 'and, or, not', re: /\b(and|or|not)\b/ },
  { id: 'while', lesson: 'py-4-1', what: 'while', re: /\bwhile\b/ },
  { id: 'for', lesson: 'py-4-2', what: 'for and range', re: /\bfor\b|\brange\s*\(/ },
  { id: 'break', lesson: 'py-4-3', what: 'break and continue', re: /\b(break|continue)\b/ },
  { id: 'index', lesson: 'py-5-1', what: 'index and slicing', re: /[\w)\]"]\s*\[/ },
  { id: 'strmethods', lesson: 'py-5-2', what: 'string methods', re: new RegExp(`\\.(${STR_METHODS})\\s*\\(`) },
  { id: 'in', lesson: 'py-5-3', what: 'in (inside a text or list)', re: /\bin\b/, strip: /\bfor\b[^\n]*?\bin\b/g },
  { id: 'fstring', lesson: 'py-5-4', what: 'f-strings and format', re: /\b[fF]""|\.format\s*\(/ },
  { id: 'ord', lesson: 'py-5-5', what: 'ord() and chr()', re: /\b(ord|chr)\s*\(/ },
  { id: 'list', lesson: 'py-6-1', what: 'lists', re: /(^|[=(,:]|\breturn|\bin)\s*\[|\blist\s*\(/m },
  { id: 'listmethods', lesson: 'py-6-3', what: 'append, insert, remove, pop', re: /\.(append|insert|remove|pop|extend|clear)\s*\(/ },
  { id: 'listfns', lesson: 'py-6-4', what: 'sum(), max() and min()', re: /\b(sum|max|min)\s*\(/ },
  { id: 'sort', lesson: 'py-6-5', what: 'sorting', re: /\bsorted\s*\(|\.(sort|reverse)\s*\(|\breversed\s*\(/ },
  { id: 'tuple', lesson: 'py-7-1', what: 'tuples', re: /\btuple\s*\(/ },
  { id: 'set', lesson: 'py-7-2', what: 'sets', re: /\bset\s*\(|\.(add|discard|union|intersection|difference)\s*\(/ },
  { id: 'dict', lesson: 'py-7-3', what: 'dictionaries', re: /\bdict\s*\(|\{\s*\}|\{[^{}\n]*:[^{}\n]*\}|\.(get|update|setdefault)\s*\(/ },
  { id: 'dictloop', lesson: 'py-7-4', what: 'items(), keys() and values()', re: /\.(items|keys|values)\s*\(/ },
  { id: 'def', lesson: 'py-8-1', what: 'functions (def)', re: /\bdef\b/ },
  { id: 'return', lesson: 'py-8-2', what: 'return', re: /\breturn\b/ },
  { id: 'global', lesson: 'py-8-4', what: 'global', re: /\b(global|nonlocal)\b/ },
  { id: 'recursion', lesson: 'py-8-6', what: 'recursion (a function that calls itself)' },
  { id: 'try', lesson: 'py-9-2', what: 'try and except', re: /\b(try|except|finally)\b/ },
  { id: 'raise', lesson: 'py-9-3', what: 'raise', re: /\braise\b/ },
  { id: 'open', lesson: 'py-10-1', what: 'files (open)', re: /\bopen\s*\(/ },
  { id: 'with', lesson: 'py-10-3', what: 'with', re: /\bwith\b/ },
  { id: 'csv', lesson: 'py-10-4', what: 'csv', re: /\bcsv\b/ },
  { id: 'import', lesson: 'py-11-1', what: 'import', re: /\bimport\b/ },
  { id: 'datetime', lesson: 'py-11-3', what: 'datetime', re: /\bdatetime\b/ },
  { id: 'class', lesson: 'py-12-2', what: 'classes', re: /\bclass\b|\bself\b|__init__/ },
  { id: 'inherit', lesson: 'py-12-4', what: 'inheritance', re: /\bclass\s+\w+\s*\(\s*\w|\bsuper\s*\(/ },
  { id: 'special', lesson: 'py-12-5', what: 'special methods like __str__', re: /__(str|repr|len|eq|lt|add)__/ },
  { id: 'listcomp', lesson: 'py-13-1', what: 'list comprehensions', re: /\[[^\]\n]*\bfor\b[^\]\n]*\]/ },
  { id: 'dictcomp', lesson: 'py-13-2', what: 'dictionary comprehensions', re: /\{[^}\n]*\bfor\b[^}\n]*\}/ },
  { id: 'lambda', lesson: 'py-13-3', what: 'lambda', re: /\blambda\b/ },
  { id: 'mapfilter', lesson: 'py-13-4', what: 'map, filter and key=', re: /\b(map|filter)\s*\(|\bkey\s*=/ },
  { id: 'zip', lesson: 'py-13-5', what: 'zip and enumerate', re: /\b(zip|enumerate)\s*\(/ },
];

/** Does the code have a comment (a # outside text)? Comments are taught in 1.3. */
const hasComment = (code) => /#/.test(String(code || '').replace(/"""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'/g, '""'));

/** Does a function call itself (from inside its own body)? */
function recursive(code) {
  // a function calls itself when its own name( appears in the indented lines of its body (not its def line, not a call
  // from outside)
  const lines = codeOnly(code, 'python').split('\n');
  return lines.some((line, k) => {
    const m = line.match(/^(\s*)def\s+([A-Za-z_]\w*)/);
    if (!m) return false;
    const call = new RegExp(`\\b${m[2]}\\s*\\(`);
    for (let j = k + 1; j < lines.length; j += 1) {
      const l = lines[j];
      if (!l.trim()) continue;
      if (l.match(/^\s*/)[0].length <= m[1].length) break;
      if (call.test(l)) return true;
    }
    return false;
  });
}

/** The ideas a piece of Python code uses: [teach ids]. */
export function ideasIn(code) {
  const c = codeOnly(code, 'python');
  const out = TEACHES.filter((t) => t.re?.test(t.strip ? c.replace(t.strip, ' ') : c)).map((t) => t.id);
  if (recursive(code)) out.push('recursion');
  if (hasComment(code)) out.push('comment');
  return out;
}

const COMMENT = { id: 'comment', lesson: 'py-1-3', what: 'comments (#)' };
const ALL = [...TEACHES, COMMENT];

/** The ideas taught after this lesson. */
export const notYet = (lessonId) => { const at = positionOf(lessonId); return ALL.filter((t) => positionOf(t.lesson) > at); };

/** The problems of one piece: [`<where>: uses <what> before <lesson>`]. allow: ids this piece may use anyway (0.7's
 *  typing tasks copy a print line before 1.1). */
export function rule2Problems(lessonId, where, { code = null, text = null, allow = [] } = {}) {
  const later = new Map(notYet(lessonId).filter((t) => !allow.includes(t.id)).map((t) => [t.id, t]));
  if (!later.size) return [];
  const found = new Set();
  if (code != null) ideasIn(code).forEach((x) => found.add(x));
  for (const span of codeSpans(text)) ideasIn(span).filter((x) => x !== 'variable' || /=/.test(span)).forEach((x) => found.add(x));
  return [...found].filter((x) => later.has(x)).map((x) => `${where}: uses ${later.get(x).what} before ${lessonName(later.get(x).lesson)}`);
}
