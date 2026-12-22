// Python course (PLAN PY): the step-through shows what Python really does. Every lesson file's frames are what
// running its example programs line by line gives today (scripts/py-steps.mjs writes them; run it after changing a
// program or a step's trace range). The recorder itself is checked on small programs.
import { spawnSync } from 'node:child_process';
import { describe, expect, it } from 'vitest';
import { TRACER, bugOf, fillPyLesson, pyLessonText } from './trace';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const RAW = Object.entries(import.meta.glob('../../content/courses/py/lessons/*.json', { eager: true, query: '?raw', import: 'default' })).map(([p, x]) => [name(p), x]);
const python = spawnSync('python3', ['--version']).status === 0;
const run = (code, input = '', files = null) => {
  const r = spawnSync('python3', ['-I', '-c', TRACER], { input: JSON.stringify({ code, input, files }), encoding: 'utf8', timeout: 60000 });
  if (r.status !== 0) throw new Error(r.stderr);
  return JSON.parse(r.stdout);
};

describe.skipIf(!python)('the recorder', () => {
  it('records each line with the names and the screen', () => {
    const { frames } = run('name = input("Name: ")\nx = 2\nx = x + 3\nprint(name, x)\n', 'Asha\n');
    expect(frames.map((f) => f.line)).toEqual(['L1', 'L2', 'L3', 'L4']);
    expect(frames[2].vars).toEqual([['name', 'Asha'], ['x', 5]]);
    expect(frames[3].views[0].lines).toEqual(['Name: Asha', 'Asha 5']);
  });
  it('stops on an error with the line and the message', () => {
    const { frames } = run('print("a")\nprnt("b")\n');
    expect(frames.at(-1).views[0].error).toBe("Line 2: NameError: name 'prnt' is not defined");
  });
  it('finds the one wrong line of a trap program', () => {
    expect(bugOf('a = 1\nprint(a)', 'a = 1\nprint("a")')).toEqual({ key: 'L2', text: { python: 'print("a")' } });
    expect(() => bugOf('a = 1', 'a = 2\nb = 3')).toThrow();
  });
});

describe.skipIf(!python || !RAW.length).each(RAW)('lesson %s', (_, raw) => {
  it('its frames are what its programs give (run node scripts/py-steps.mjs)', () => {
    expect(raw).toBe(pyLessonText(fillPyLesson(JSON.parse(raw), run)));
  });
});
