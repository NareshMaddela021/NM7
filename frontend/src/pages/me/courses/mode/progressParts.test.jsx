// @vitest-environment happy-dom
// Plan SQL-COURSE-FIX: A1, a lesson part is Done only from its own real completion (never from the lesson being
// complete; the Video with a video only from the watch step; the course coding questions kept in this browser count
// only in the preview build), the Video's Mark as complete sends the measured play time; E16, the MCQ shows right or
// wrong per question and the answers and explanations only after a pass or 3 attempts, with a lesson key that is not
// in the browser (the live build leaves it out of the SQL extras files). Fake data only.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const env = { live: false };
vi.mock('../../../../services/http', async (real) => ({ ...(await real()), get LIVE() { return env.live; } }));
const lessons = { loading: false, done: {}, steps: {}, quizzes: {}, reload: vi.fn() };
vi.mock('../../../../lib/lessons/store', () => ({ useLessons: () => lessons, finishLesson: vi.fn(), loadOverrides: async () => null }));
const vids = { map: {} };
vi.mock('../../../../lib/lessons/videos', async (real) => ({ ...(await real()), loadVideoMap: vi.fn(async () => vids.map) }));
vi.mock('../../../../lib/lessons/exam', () => ({ loadGrandList: vi.fn(async () => null), loadExams: vi.fn(async () => null) }));

const { useCourseProgress, rememberQuestions, _resetProgress } = await import('./progress');
const { McqPractice, localReveal, REVEAL_AFTER } = await import('./McqScreen');
const { saveSubmit, _resetLocalCourse } = await import('./localStore');
const { withoutQuizKey, SERVER_KEYED_EXTRAS } = await import('../../../../../vite.config.js');

let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const click = async (id) => { await act(async () => { q(id).click(); }); };
beforeEach(() => {
  env.live = false; vids.map = {};
  Object.assign(lessons, { done: {}, steps: {}, quizzes: {} });
  try { localStorage.clear(); } catch { /* none */ }
  _resetLocalCourse(); _resetProgress();
  host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

const L = 'sql-3-2';
const part = (p) => ({ kind: 'lesson', lessonId: L, part: p, key: `${L}:${p}` });
const PARTS = ['watch', 'cheatsheet', 'quiz', 'practise', 'assignment'];
async function doneParts() {
  let out = null;
  function Probe() { const p = useCourseProgress([]); out = p; return null; }
  await act(async () => { root.render(<Probe />); });
  await act(async () => { await new Promise((r) => setTimeout(r, 5)); });
  return PARTS.filter((p) => out.isDone(part(p)));
}

describe('A1: a part is Done only from its own completion', () => {
  it('a lesson complete on the old rule shows none of its parts Done', async () => {
    lessons.done = { [L]: 1 };
    expect(await doneParts()).toEqual([]);
  });
  it('each part from its own step; a Video with a video only from the watch step', async () => {
    lessons.steps = { [L]: ['understand', 'cheatsheet', 'quiz'] };
    expect(await doneParts()).toEqual(['watch', 'cheatsheet', 'quiz']); // no video yet: its stand-in read
    vids.map = { [L]: 'https://pub-fake.r2.dev/v.mp4' };
    _resetProgress();
    expect(await doneParts()).toEqual(['cheatsheet', 'quiz']); // a video: understand is not watching it
    lessons.steps = { [L]: ['watch', 'practise', 'assignment'] };
    expect(await doneParts()).toEqual(['watch', 'practise', 'assignment']);
  });
  it('course questions solved in this browser count only in the preview build', async () => {
    rememberQuestions(L, [{ id: 'f1', kind: 'practice' }, { id: 'f2', kind: 'assignment' }]);
    saveSubmit('f1', { checks: 3, score: 10 }); saveSubmit('f2', { checks: 3, score: 10 });
    expect(await doneParts()).toEqual(['practise', 'assignment']);
    env.live = true; // the live site: only the server's record (the course question submit) counts
    expect(await doneParts()).toEqual([]);
  });
});

const QS = [1, 2, 3].map((n) => ({ q: `Fake question ${n}?`, options: ['Alpha', 'Beta', 'Gamma'] })); // no key: the live build
const KEY = { key: [1, 2, 0], why: ['Because beta.', 'Because gamma.', 'Because alpha.'] };

describe('E16: the MCQ reveals answers only after a pass or 3 attempts', () => {
  it('a wrong submit shows right or wrong per question, no answers, no explanations; no Attempts heading before', async () => {
    const sent = [];
    const onSubmit = vi.fn(async (answers) => { sent.push(answers); return { right: 1, total: 3, results: [true, false, false] }; });
    await act(async () => { root.render(<McqPractice questions={QS} attempts={[]} onSubmit={onSubmit} done={false} />); });
    expect(q('cm-attempts')).toBe(null);
    await click('cm-mcq-start');
    await click('cm-q-1-1'); await click('cm-q-2-0');
    await click('cm-mcq-submit');
    expect(sent).toEqual([[1, 0, -1]]);
    expect([1, 2, 3].map((k) => q(`cm-q-${k}`).getAttribute('data-right'))).toEqual(['true', 'false', 'false']);
    expect(q('cm-q-1-explain').textContent).toBe('Right.');
    expect(q('cm-q-2-explain').textContent).toBe('Not right.');
    expect(q('cm-q-3-explain').textContent).toBe('Not answered.');
    expect(host.querySelector('[data-answer]')).toBe(null);
    expect(host.querySelectorAll('.cm-op-ok')).toHaveLength(1); // only the student's own right pick
    expect(q('cm-mcq-later').textContent).toContain(`${REVEAL_AFTER} attempts`);
  });
  it('with the reveal the answers, explanations and Review mistakes show them', async () => {
    const attempts = [1, 2, 3].map((n) => ({ at: n, right: 1, total: 3, results: [true, false, false] }));
    const onSubmit = vi.fn(async () => ({ right: 1, total: 3, results: [true, false, false] }));
    await act(async () => { root.render(<McqPractice questions={QS} attempts={attempts} onSubmit={onSubmit} done={false} reveal={KEY} />); });
    await click('cm-mcq-start'); await click('cm-q-2-0'); await click('cm-mcq-submit');
    expect(q('cm-q-2-explain').textContent).toBe('Not right. The answer is Gamma. Because gamma.');
    expect(q('cm-q-2').querySelector('[data-answer]').textContent).toBe('Gamma');
    expect(q('cm-mcq-later')).toBe(null);
    await click('cm-att-3-review');
    expect(q('cm-att-3-mistakes').textContent).toContain('Gamma. Because gamma.');
  });
  it('a failed send keeps the answers and says so', async () => {
    await act(async () => { root.render(<McqPractice questions={QS} attempts={[]} onSubmit={async () => null} done={false} />); });
    await click('cm-mcq-start'); await click('cm-mcq-submit');
    expect(q('cm-mcq-failed')).toBeTruthy();
    expect(q('cm-mcq-submit')).toBeTruthy();
  });
  it('marked here (the Quick check, the preview): the same rule', () => {
    const qs = QS.map((it, k) => ({ ...it, answer: KEY.key[k], explain: KEY.why[k] }));
    const wrong = { right: 1, total: 3 };
    expect(localReveal(qs, [wrong, wrong])).toBe(null);
    expect(localReveal(qs, [wrong, wrong, wrong])).toEqual(KEY);
    expect(localReveal(qs, [{ right: 3, total: 3 }])).toEqual(KEY);
  });
  it('the live build leaves the SQL lesson MCQ key and explanations out of the extras files (vite.config.js)', () => {
    const dir = join(process.cwd(), 'src/content/courses/sql/extras');
    const files = readdirSync(dir).filter((f) => f.endsWith('.json'));
    expect(files.length).toBeGreaterThan(50);
    for (const f of files) {
      expect(SERVER_KEYED_EXTRAS.test(`/x/src/content/courses/sql/extras/${f}`)).toBe(true);
      const raw = readFileSync(join(dir, f), 'utf8');
      const out = JSON.parse(withoutQuizKey(raw));
      const was = JSON.parse(raw);
      if (!was.quiz) continue;
      expect(out.quiz.map((it) => [it.q, it.options])).toEqual(was.quiz.map((it) => [it.q, it.options]));
      expect(JSON.stringify(out.quiz)).not.toMatch(/"(answer|explain|solve)"/);
      expect(out.cheatSheet).toEqual(was.cheatSheet);
    }
    // PLAN DSA-BEGINNER: the DSA course's MCQ and its quick check are marked on the server too; other courses are not
    expect(SERVER_KEYED_EXTRAS.test('/x/src/content/courses/dsa/extras/dsa-b1-1.json')).toBe(true);
    expect(SERVER_KEYED_EXTRAS.test('/x/src/content/dsacourse/start/dsa-start-check.json')).toBe(true);
    expect(SERVER_KEYED_EXTRAS.test('/x/src/content/courses/excel/extras/excel-6-4.json')).toBe(true); // PR EXCEL-L: course mode
    expect(SERVER_KEYED_EXTRAS.test('/x/src/content/courses/web/extras/web-1-1.json')).toBe(false);
    // the JavaScript course too (its lessons' MCQ and its quick check)
    expect(SERVER_KEYED_EXTRAS.test('/x/src/content/courses/js/extras/js-1-1.json')).toBe(true);
    expect(SERVER_KEYED_EXTRAS.test('/x/src/content/jscourse/start/js-start-check.json')).toBe(true);
    // and the Prompt engineering course's lesson MCQs (it has no quick check)
    expect(SERVER_KEYED_EXTRAS.test('/x/src/content/courses/pe/extras/pe-2-1.json')).toBe(true);
    // and the GenAI engineering course's (no quick check either)
    expect(SERVER_KEYED_EXTRAS.test('/x/src/content/courses/ge/extras/ge-7-2.json')).toBe(true);
    // and the Agentic AI course's
    expect(SERVER_KEYED_EXTRAS.test('/x/src/content/courses/ag/extras/ag-3-1.json')).toBe(true);
    // and the AI product management course's (no quick check either)
    expect(SERVER_KEYED_EXTRAS.test('/x/src/content/courses/pm/extras/pm-3-2.json')).toBe(true);
    // and the Data analysis course's
    expect(SERVER_KEYED_EXTRAS.test('/x/src/content/courses/da/extras/da-3-1.json')).toBe(true);
    // and the Statistics course's
    expect(SERVER_KEYED_EXTRAS.test('/x/src/content/courses/st/extras/st-1-1.json')).toBe(true);
    expect(SERVER_KEYED_EXTRAS.test('/x/src/content/courses/pb/extras/pb-3-3.json')).toBe(true);
    // and the Machine learning course's
    expect(SERVER_KEYED_EXTRAS.test('/x/src/content/courses/ml/extras/ml-3-3.json')).toBe(true);
    // and the Deep learning course's
    expect(SERVER_KEYED_EXTRAS.test('/x/src/content/courses/dl/extras/dl-13-2.json')).toBe(true);
    // and the NLP course's
    expect(SERVER_KEYED_EXTRAS.test('/x/src/content/courses/nl/extras/nl-2-2.json')).toBe(true);
    // and the MLOps course's
    expect(SERVER_KEYED_EXTRAS.test('/x/src/content/courses/mlops/extras/mlops-7-3.json')).toBe(true);
    const check = JSON.parse(withoutQuizKey(readFileSync(join(dir, '../../../dsacourse/start/dsa-start-check.json'), 'utf8')));
    expect(JSON.stringify(check.quiz)).not.toMatch(/"(answer|explain)"/);
    expect(check.pass).toBe(7);
  });

  it('a build leaves the writers\' notes (_note) out of the content files', async () => {
    const { CONTENT_JSON, withoutNote, contentNotePlugin } = await import('../../../../../vite.config.js');
    expect(contentNotePlugin().apply).toBe('build');
    expect(CONTENT_JSON.test('/x/src/content/courses/dsa/course.json')).toBe(true);
    expect(JSON.parse(withoutNote('{"_note": "for writers", "id": "dsa", "chapters": [{"_note": "kept"}]}'))).toEqual({ id: 'dsa', chapters: [{ _note: 'kept' }] });
    expect(withoutNote('{"id": "dsa"}')).toBe(null);
    expect(withoutNote('[{"_note": 1}]')).toBe(null);
  });
});
