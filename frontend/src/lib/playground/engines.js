// The worker engines and their limits. Each run starts a fresh worker (run.js) and throws it away afterwards.
// Python, SQLite and PostgreSQL first load their runtime (loadTimeoutMs; cached by the browser after the first time),
// then the visitor's code gets timeoutMs. Every engine file is served from nm7.si (vercel.json gives /assets/engine-*
// and /engines/* their own headers).
import { version as PYODIDE_VERSION } from 'pyodide/package.json';

export const PYODIDE_BASE = `/engines/pyodide/${PYODIDE_VERSION}/`;
const js = () => new Worker(new URL('./engine-js.js', import.meta.url), { type: 'module' });

export const ENGINES = {
  javascript: { make: js, file: 'main.js', name: 'JavaScript', timeoutMs: 10_000, stdin: true },
  typescript: { make: js, file: 'main.ts', name: 'TypeScript', timeoutMs: 10_000, stdin: true, ts: true },
  python: { make: () => new Worker(new URL('./engine-py.js', import.meta.url), { type: 'module' }), file: 'main.py', name: 'Python', timeoutMs: 30_000, loadTimeoutMs: 180_000, stdin: true },
  sqlite: { make: () => new Worker(new URL('./engine-sql.js', import.meta.url), { type: 'module' }), file: 'query.sql', name: 'SQLite', timeoutMs: 10_000, loadTimeoutMs: 60_000 },
  postgres: { make: () => new Worker(new URL('./engine-pg.js', import.meta.url), { type: 'module' }), file: 'query.sql', name: 'PostgreSQL', timeoutMs: 10_000, loadTimeoutMs: 90_000 },
};
