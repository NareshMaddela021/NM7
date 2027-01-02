// Role programs: the path rules (the same as backend app/roleprograms/rules.py), the pill words, the preview's view
// from this browser's lessons, "Try lesson 1 free", and the backend copy of the programs file.
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import FILE from '../content/programs/programs.json';
import { courseById } from './lessons';
import { PROGRAMS, builtCourses, firstLessonPath, localView, pathOf, programById, statusText } from './rolePrograms';

const fin = { done: 10, total: 10, finished: true };
const part = (done, total) => ({ done, total, finished: done === total });
const st = (path) => path.steps.map((s) => [s.id, s.status]);

describe('the path', () => {
  it('in order: Completed, Continue, Opens after, Locked; Coming soon never blocks', () => {
    const p = programById('data-scientist');
    const path = pathOf(p, { py: fin, sql: fin, st: part(10, 23), da: part(0, 21), ml: part(0, 92), dl: part(0, 67), git: part(3, 32) });
    expect(st(path)).toEqual([['py', 'done'], ['sql', 'done'], ['st', 'now'], ['da', 'next'], ['ml', 'locked'], ['dl', 'locked'], ['git', 'locked'], ['capstone', 'soon']]);
    expect(path.steps.map(statusText)).toEqual(['Completed', 'Completed', 'Continue · 10 of 23', 'Opens after Statistics', 'Locked', 'Locked', 'Locked', 'Coming soon']);
    expect(path.steps[6].done).toBe(3); // a later course already started keeps its own bar
    expect(path.steps[7].title).toBe('Final project: Data Scientist capstone');
    expect([path.finished, path.courses, path.lessonsDone, path.lessonsTotal, path.percent]).toEqual([2, 8, 33, 255, 13]);
    const later = pathOf(p, { py: fin, sql: fin, st: fin, da: fin, ml: part(0, 92), dl: part(0, 67), git: part(0, 32) });
    expect(st(later).slice(4)).toEqual([['ml', 'now'], ['dl', 'next'], ['git', 'locked'], ['capstone', 'soon']]);
    const dl = pathOf(p, { py: fin, sql: fin, st: fin, da: fin, ml: fin, dl: part(0, 67), git: part(0, 32) });
    expect(st(dl).slice(4)).toEqual([['ml', 'done'], ['dl', 'now'], ['git', 'next'], ['capstone', 'soon']]);
    const last = pathOf(p, { py: fin, sql: fin, st: fin, da: fin, ml: fin, dl: fin, git: part(0, 32) });
    expect(st(last).slice(4)).toEqual([['ml', 'done'], ['dl', 'done'], ['git', 'now'], ['capstone', 'soon']]);
  });

  it('MLOps is complete, so the programs that list it open it (never Coming soon); Coming soon still never blocks', () => {
    expect(FILE.placeholders).not.toContain('mlops');
    expect(builtCourses().has('mlops')).toBe(true);
    const p = programById('data-engineer');
    const path = pathOf(p, { py: fin, sql: fin, dsa: fin, da: fin, mlops: part(0, 37), git: part(0, 32) });
    expect(st(path).slice(4)).toEqual([['de', 'soon'], ['cloud', 'soon'], ['mlops', 'now'], ['git', 'next'], ['capstone', 'soon']]);
    const ops = pathOf(programById('mlops-engineer'), {});
    expect(ops.steps.find((x) => x.id === 'mlops').status).toBe('locked');
  });

  it('a course finished anywhere (or with its certificate) counts in every program', () => {
    for (const id of ['data-analyst', 'ml-engineer', 'prompt-engineer']) expect(st(pathOf(programById(id), { py: fin }))[0]).toEqual(['py', 'done']);
    const bi = pathOf(programById('bi-developer'), { excel: part(49, 71) }, { excel: { earned: true } });
    expect(st(bi).slice(0, 3)).toEqual([['excel', 'done'], ['sql', 'now'], ['pb', 'next']]);
  });

  it('the optional course never blocks and is left out of the overall bar', () => {
    const p = programById('agentic-ai-engineer');
    expect(st(pathOf(p, { py: fin, pe: part(3, 39) }))).toEqual([['py', 'done'], ['pe', 'now'], ['ge', 'next'], ['ag', 'locked'], ['js', 'locked'], ['git', 'locked'], ['capstone', 'soon']]);
    const path = pathOf(p, { py: fin, pe: fin, ge: fin, ag: fin, js: part(0, 75), git: part(0, 32) });
    expect(st(path).slice(4)).toEqual([['js', 'now'], ['git', 'now'], ['capstone', 'soon']]);
    expect(path.steps[4].optional).toBe(true);
    expect([path.lessonsTotal, path.lessons]).toEqual([72, 147]);
  });
});

describe('the data', () => {
  it('12 programs, every course built or a placeholder, each ending with its capstone; the backend copy is the same', () => {
    expect(PROGRAMS.map((p) => p.id)).toEqual(['data-analyst', 'bi-developer', 'data-scientist', 'ml-engineer', 'data-engineer', 'mlops-engineer', 'ai-engineer', 'genai-engineer', 'agentic-ai-engineer', 'forward-deployed-engineer', 'ai-product-manager', 'prompt-engineer']);
    const built = builtCourses();
    for (const p of PROGRAMS) {
      expect(p.courses.at(-1).id).toBe('capstone');
      for (const s of p.courses) expect(s.id === 'capstone' || built.has(s.id) || FILE.placeholders.includes(s.id)).toBe(true);
    }
    for (const id of FILE.placeholders) expect(built.has(id)).toBe(false); // a course still being written (listed, in parts) stays Coming soon
    const backend = JSON.parse(readFileSync(new URL('../../../backend/app/roleprograms/programs.json', import.meta.url), 'utf8'));
    expect(backend).toEqual(FILE);
  });

  it('the preview view: from this browser’s lessons, no price, nothing owned', () => {
    const py = courseById('py');
    const done = Object.fromEntries(py.lessons.map((l) => [l.id, 1]));
    const v = localView(done);
    expect(v.paymentsOn).toBe(false);
    const da = v.programs.find((p) => p.id === 'data-analyst');
    expect(da.steps[0]).toMatchObject({ id: 'py', status: 'done', done: py.total, total: py.total });
    expect(da.steps[1].status).toBe('now');
    expect([da.price, da.buyable, da.owned, da.finished, da.courses, da.firstCourse]).toEqual([null, false, false, 1, 8, 'py']);
    expect(da.certificate.coursesNeeded).toBe(7);
  });

  it('Try lesson 1 free opens the first live lesson of the first built course', () => {
    const path = firstLessonPath('excel');
    expect(path).toMatch(/^\/me\/courses\/excel\//);
    expect(firstLessonPath(null)).toBeNull();
  });
});
