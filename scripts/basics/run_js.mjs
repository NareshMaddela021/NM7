// CI side of the browser's JavaScript harness for Programming basics: reads {code, cases} as JSON on stdin and prints
// what frontend/src/lib/coding/harnessStdioJs.js gives back (the same file the problem page runs). Used by langrun.py.
import { readFileSync } from 'node:fs';
import { runJsStdio } from '../../frontend/src/lib/coding/harnessStdioJs.js';

const job = JSON.parse(readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(runJsStdio(job.code, job.cases)));
