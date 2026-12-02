// TypeScript and JSX turned into plain JavaScript in the browser, with Sucrase (open source, bundled into this lazy
// chunk and served from nm7.si). Type errors are shown by the editor itself (Monaco's TypeScript worker, the real
// TypeScript compiler, loaded with the editor); running only needs the types taken out.
import { transform } from 'sucrase';

/** TypeScript -> JavaScript (types removed; imports are not supported in a single-file run). */
export const fromTypeScript = (code) => transform(code, { transforms: ['typescript'], disableESTransforms: true }).code;

/** A React file (JSX, optionally TypeScript) -> JavaScript for the preview frame: React.createElement calls, and
 * `import ... from 'react'` turned into require(), which the frame answers with its own React. */
export const fromJsx = (code, ts = false) => transform(code, {
  transforms: ts ? ['jsx', 'typescript', 'imports'] : ['jsx', 'imports'],
  production: true,
  disableESTransforms: true,
}).code;

/** "Line 3:5 Unexpected token" from a Sucrase syntax error. */
export const syntaxMessage = (e) => String(e?.message || e);
