// The AI tutor's fallback: when there is no AI answer (the daily limit, no AI, the AI down), the page explains the
// error from its type by rules, in the visitor's language (the keys are in src/i18n/playground-learn.json).
const RULES = [
  [/IndentationError|TabError|unexpected indent|expected an indented block/i, 'indent'],
  [/SyntaxError|Unexpected token|Unexpected end of input|invalid syntax|missing \)/i, 'syntax'],
  [/NameError|ReferenceError|is not defined/i, 'name'],
  [/is not a function|not callable/i, 'call'],
  [/AttributeError|Cannot read propert(y|ies) of (undefined|null)/i, 'attr'],
  [/TypeError/i, 'type'],
  [/IndexError|out of range|RangeError/i, 'index'],
  [/KeyError/i, 'key'],
  [/ZeroDivisionError|division by zero/i, 'zero'],
  [/ValueError|invalid literal/i, 'value'],
  [/RecursionError|Maximum call stack/i, 'recursion'],
  [/ModuleNotFoundError|No module named|Cannot find module/i, 'module'],
  [/EOFError|EOF when reading a line/i, 'eof'],
  [/took too long|timeout|Stopped after/i, 'loop'],
];

/** The rule's key for an error text ('other' when none fits), and the line it names, if any. */
export function explainByRules(error) {
  const text = String(error || '');
  const key = RULES.find(([re]) => re.test(text))?.[1] || 'other';
  const m = text.match(/line (\d+)/i) || text.match(/:(\d+):\d+/);
  return { key, line: m ? Number(m[1]) : null };
}
