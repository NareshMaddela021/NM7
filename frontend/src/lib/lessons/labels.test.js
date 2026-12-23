// nm7 Courses: the step label once called "Trap" is "Common mistake" in every course. Lesson files on the old key
// ("trap", from branches still in flight) load as "mistake". No user-visible "Trap" is left in the course lessons,
// the course words or the step labels (the DSA recordings' internal run name "trap" is not shown to anyone).
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { LABELS, labelOf, withLabels } from './labels';
import { COURSE_STRINGS } from './strings';

const root = fileURLToPath(new URL('../../content/courses/', import.meta.url));
const lessonFiles = readdirSync(root).filter((c) => existsSync(join(root, c, 'lessons'))).flatMap((c) => readdirSync(join(root, c, 'lessons')).map((f) => join(root, c, 'lessons', f)));

/** Every string in a lesson that people read: not object keys, and not the DSA recordings' run names. */
function shown(v, path = [], out = []) {
  if (Array.isArray(v)) v.forEach((x, i) => shown(x, [...path, i], out));
  else if (v && typeof v === 'object') Object.entries(v).forEach(([k, x]) => { if (k !== 'runs') shown(x, [...path, k], out); });
  else if (typeof v === 'string' && path.at(-1) !== 'run') out.push(v);
  return out;
}

describe('Common mistake (was Trap)', () => {
  it('the label reads Common mistake, and the old key loads as the new one', () => {
    expect(LABELS.mistake).toBe('Common mistake');
    expect(Object.values(LABELS)).not.toContain('Trap');
    expect(labelOf('trap')).toBe('mistake');
    const old = { id: 'x', steps: [{ label: 'concept' }, { label: 'trap', title: 't' }] };
    const now = withLabels(old);
    expect(now.steps.map((s) => s.label)).toEqual(['concept', 'mistake']);
    expect(old.steps[1].label).toBe('trap'); // the file's object is not changed
    const fresh = { steps: [{ label: 'mistake' }] };
    expect(withLabels(fresh)).toBe(fresh);
  });

  it('every course lesson file uses the new key and shows no Trap', () => {
    expect(lessonFiles.length).toBeGreaterThan(100);
    for (const f of lessonFiles) {
      const lesson = JSON.parse(readFileSync(f, 'utf8'));
      for (const st of lesson.steps || []) expect(st.label, f).not.toBe('trap');
      for (const s of shown(lesson)) expect(s, f).not.toMatch(/\btraps?\b/i);
    }
    // Reads every course's lesson files; each new course adds hundreds, so the
    // 5 s default is too tight on a busy CI runner.
  }, 30000);

  it('the course words have no Trap in any language', () => {
    for (const lang of Object.keys(COURSE_STRINGS)) {
      for (const [k, s] of Object.entries(COURSE_STRINGS[lang])) expect(`${k}: ${s}`).not.toMatch(/\btraps?\b/i);
    }
  });
});
