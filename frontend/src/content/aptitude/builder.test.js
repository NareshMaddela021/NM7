// The aptitude topic builder (scripts/aptitude/build_topic.py) passes its own self-test: option parsing (numbers,
// fractions, ratios, percentages, rupees, durations), checks and solve(), structure, answer spread, near-duplicates and
// the README examples. Skipped where python3 is not installed.
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';

const script = fileURLToPath(new URL('../../../../scripts/aptitude/build_topic.py', import.meta.url));
const python = spawnSync('python3', ['--version']).status === 0;

describe.skipIf(!python)('aptitude builder', () => {
  it('passes its self-test', () => {
    const r = spawnSync('python3', [script, '--self-test'], { encoding: 'utf8', timeout: 60000, env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' } });
    expect(r.stderr).toBe('');
    expect(r.stdout).toMatch(/self-test OK/);
    expect(r.status).toBe(0);
  });
});
