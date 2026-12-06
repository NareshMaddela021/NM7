// A JavaScript syntax error with the line in the person's code. The browser's SyntaxError from new Function() has no
// line, so the code is parsed again with acorn (loaded only when there is a syntax error) to find it.
import { parse } from 'acorn';

/** "Line 3: SyntaxError: Unexpected identifier 'y'" (the browser's message, acorn's line), or the message alone. */
export function syntaxWhere(code, e) {
  const text = `${e?.name || 'SyntaxError'}: ${e?.message ?? String(e)}`;
  try {
    parse(code, { ecmaVersion: 'latest', sourceType: 'script', allowReturnOutsideFunction: true, allowHashBang: true });
  } catch (err) {
    if (err?.loc?.line) return `Line ${err.loc.line}: ${text}`;
  }
  return text;
}
