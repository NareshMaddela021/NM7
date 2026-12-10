// nm7 Courses, AI basics for everyone: every AI lesson file, and the course glossary in order from zero.
// For each lesson:
//   - its place in course.json (id, chapter, number, title), 4 to 8 steps with labels, a Guess step, a Common mistake step (key mistake) and one
//     "Where it's used" box; every step's scene builds (lib/lessons/ai/play.js) and a Guess's right option is what its
//     scene adds (predict scenes);
//   - next-word chances: every bar set (scenes and Try it rounds) sums to 100, highest first, and a Try it round's
//     options are exactly its bar words;
//   - Try it: one of the 4 types, well formed (2 of 3 to pass for Think like an LLM, exactly one made-up sentence,
//     a good change per workbench step, at least one card per group);
//   - New words: exactly the glossary terms the glossary gives this lesson;
//   - Practise: 3 different existing AI literacy questions (Placement aptitude); key points 2 to 4; no links out.
// The glossary-order test: no lesson (steps, scenes, key points, recap, Try it, New words meanings) and no chapter quiz
// uses a glossary term (or one of its forms; whole words, any case) before the lesson that introduces it. ALLOW lists the
// few deliberate exceptions, each with its reason. Also checked: no model or AI service is ever called (no fetch, no
// API key, no model name) by the AI course code.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import COURSE from '../../../content/courses/ai/course.json';
import GLOSSARY from '../../../content/courses/ai/glossary.json';
import BANK from '../../../content/aptitude/questions/ai-literacy.json';
import { LABELS } from '../engine';
import { SCENE_TYPES, TRY_TYPES, compile, topWord } from './play';
import { lessonStrings, newWordsOf, termRegex } from './glossary';

const FILES = import.meta.glob('../../../content/courses/ai/lessons/*.json', { eager: true, import: 'default' });
const QUIZZES = import.meta.glob('../../../content/courses/ai/quizzes/*.json', { eager: true, import: 'default' });
const LESSONS = Object.entries(FILES).map(([path, lesson]) => ({ file: path.split('/').pop().replace(/\.json$/, ''), lesson }));
const ORDER = COURSE.chapters.flatMap((ch) => ch.lessons.map((l) => l.id));
const at = (id) => ORDER.indexOf(id);
const BANK_IDS = new Set(BANK.map((q) => q.id));

/** Deliberate exceptions to the glossary order: { lesson, term, why }. Keep this short. */
export const ALLOW = [];
const allowed = (lesson, term) => ALLOW.some((a) => a.lesson === lesson && a.term === term);

/** Every bar set in a lesson: [{ where, bars }]. */
function barSets(lesson) {
  const out = [];
  lesson.steps.forEach((st, k) => (st.scene?.rounds || []).forEach((r, j) => out.push({ where: `steps.${k}.rounds.${j}`, bars: r.bars })));
  if (lesson.tryIt?.type === 'nextWord') lesson.tryIt.rounds.forEach((r, j) => out.push({ where: `tryIt.rounds.${j}`, bars: r.bars }));
  return out;
}

/** The glossary terms a text uses that are introduced after lesson index `idx`: [term]. */
const early = (text, idx) => GLOSSARY.terms.filter((t) => at(t.lesson) > idx && termRegex(t).test(text)).map((t) => t.term);

describe('the AI course plan and glossary', () => {
  it('plans 34 lessons in 8 chapters (the plan\'s Chapter 0 to 7), quizzes and certificate left for I2', () => {
    expect(COURSE.id).toBe('ai');
    expect(COURSE.chapters).toHaveLength(8);
    expect(ORDER).toHaveLength(34);
    expect(new Set(ORDER).size).toBe(34);
    COURSE.chapters.forEach((ch, c) => {
      expect(ch.id).toBe(`ai-ch${c + 1}`);
      ch.lessons.forEach((l, n) => expect(l.id).toBe(`ai-${c + 1}-${n + 1}`));
    });
    expect(COURSE.chapters[1].lessons[0].title).toBe('Predicting the next word');
  });

  it('has all of chapters 1 to 4, the plan\'s Chapter 0 to 3 (18 lessons)', () => {
    const want = COURSE.chapters.slice(0, 4).flatMap((ch) => ch.lessons.map((l) => l.id));
    expect(want).toHaveLength(18);
    const have = new Set(LESSONS.map((x) => x.file));
    for (const id of want) expect(have.has(id), id).toBe(true);
  });

  it('every glossary term belongs to a planned lesson, in course order, with no duplicates', () => {
    const terms = GLOSSARY.terms.map((t) => t.term.toLowerCase());
    expect(new Set(terms).size).toBe(terms.length);
    let last = -1;
    for (const t of GLOSSARY.terms) {
      expect(at(t.lesson), t.term).toBeGreaterThanOrEqual(0);
      expect(at(t.lesson), `${t.term} is out of course order`).toBeGreaterThanOrEqual(last);
      last = at(t.lesson);
      expect(t.means.length, t.term).toBeGreaterThan(15);
    }
  });

  it('a glossary meaning uses only terms introduced in its lesson or before', () => {
    for (const t of GLOSSARY.terms) expect(early(t.means, at(t.lesson)), t.term).toEqual([]);
  });

  it('the matcher finds whole words in any case, with forms, and nothing inside other words', () => {
    const term = (x) => GLOSSARY.terms.find((t) => t.term === x);
    expect(termRegex(term('AI')).test('an ai tool')).toBe(true);
    expect(termRegex(term('AI')).test('AI-written')).toBe(true);
    expect(termRegex(term('AI')).test('said')).toBe(false);
    expect(termRegex(term('token')).test('Tokens are small')).toBe(true);
    expect(termRegex(term('cut-off date')).test('its cut off date')).toBe(true);
    expect(termRegex(term('role')).test('a controller')).toBe(false);
  });

  it('catches a term used too early (fake text)', () => {
    expect(early('Write a clear prompt and check for hallucinations.', at('ai-2-1'))).toEqual(['prompt', 'hallucination']);
    expect(early('An LLM predicts the next word.', at('ai-2-1'))).toEqual([]);
  });

  it('the allowlist is small, every entry says why and is still needed', () => {
    expect(ALLOW.length).toBeLessThanOrEqual(5);
    for (const a of ALLOW) {
      expect(at(a.lesson)).toBeGreaterThanOrEqual(0);
      expect(GLOSSARY.terms.some((t) => t.term === a.term)).toBe(true);
      expect(a.why.length).toBeGreaterThan(20);
      const l = LESSONS.find((x) => x.file === a.lesson)?.lesson;
      if (l) expect(lessonStrings(l).some(({ text }) => early(text, at(a.lesson)).includes(a.term)), `${a.lesson} ${a.term} is no longer needed`).toBe(true);
    }
  });

  it('chapter quizzes (I2) use only terms of their chapter or before', () => {
    for (const [path, quiz] of Object.entries(QUIZZES)) {
      const ch = COURSE.chapters[quiz.chapter - 1];
      const idx = at(ch.lessons[ch.lessons.length - 1].id);
      for (const { text } of lessonStrings(quiz)) expect(early(text, idx), `${path}: ${text}`).toEqual([]);
    }
  });
});

describe.each(LESSONS.map((x) => [x.file, x]))('%s', (_, { file, lesson }) => {
  const idx = at(lesson.id);

  it('sits where course.json says, with 4 to 8 steps, a Guess, a Common mistake and one Where it\'s used box', () => {
    expect(lesson.id).toBe(file);
    expect(lesson.course).toBe('ai');
    expect(lesson.scene).toBe('ai');
    expect(lesson.topic).toBe('ai-literacy');
    expect(COURSE.chapters[lesson.chapter - 1].lessons[lesson.n - 1]).toEqual({ id: lesson.id, title: lesson.title });
    expect(lesson.steps.length).toBeGreaterThanOrEqual(4);
    expect(lesson.steps.length).toBeLessThanOrEqual(8);
    for (const st of lesson.steps) {
      expect(Object.keys(LABELS)).toContain(st.label);
      expect(st.title.length).toBeGreaterThan(3);
      expect(st.text.length).toBeGreaterThan(20);
      expect(SCENE_TYPES).toContain(st.scene?.type);
      expect(compile(st.scene).frames.length).toBeGreaterThan(0);
      expect(!!st.guess).toBe(st.label === 'guess');
    }
    expect(lesson.steps.filter((s) => s.label === 'mistake').length).toBeGreaterThanOrEqual(1);
    expect(lesson.steps.filter((s) => s.guess).length).toBeGreaterThanOrEqual(1);
    expect(lesson.steps.filter((s) => s.where?.length).length).toBe(1);
    expect(lesson.goal.length).toBeGreaterThan(20);
    expect(lesson.recap.length).toBeGreaterThan(0);
  });

  it('a Guess has 2 to 4 options, a right and a wrong reply, and a predict Guess\'s answer is the word its scene adds', () => {
    for (const st of lesson.steps.filter((s) => s.guess)) {
      const g = st.guess;
      expect(g.options.length).toBeGreaterThanOrEqual(2);
      expect(g.options.length).toBeLessThanOrEqual(4);
      expect(g.answer).toBeGreaterThanOrEqual(0);
      expect(g.answer).toBeLessThan(g.options.length);
      expect(g.right.length).toBeGreaterThan(10);
      expect(g.wrong.length).toBeGreaterThan(10);
      expect(/^(right|not quite)/i.test(g.right) || /^(right|not quite)/i.test(g.wrong)).toBe(false);
      if (st.scene.type === 'predict') {
        const r = st.scene.rounds[0];
        expect(g.options[g.answer]).toBe(r.pick ?? topWord(r.bars));
        const { frames, gate } = compile(st.scene);
        expect(frames[gate].chips.map((c) => c.w)).not.toContain(g.options[g.answer]); // not shown before the answer
      }
    }
  });

  it('every next-word chance set sums to 100, highest first, with no word twice', () => {
    for (const { where, bars } of barSets(lesson)) {
      expect(bars.reduce((n, b) => n + b[1], 0), where).toBe(100);
      const ps = bars.map((b) => b[1]);
      expect(ps, where).toEqual([...ps].sort((a, b) => b - a));
      expect(ps[0], `${where}: one clear top word`).toBeGreaterThan(ps[1]);
      expect(new Set(bars.map((b) => b[0])).size, where).toBe(bars.length);
    }
  });

  it('has a well-formed Try it', () => {
    const tr = lesson.tryIt;
    expect(TRY_TYPES).toContain(tr.type);
    expect(tr.task.length).toBeGreaterThan(20);
    if (tr.type === 'nextWord') {
      expect(tr.rounds.length).toBe(3);
      expect(tr.pass).toBe(2);
      for (const r of tr.rounds) {
        expect([...r.options].sort()).toEqual(r.bars.map((b) => b[0]).sort());
        expect(r.options[0], 'the top word is not always the first option').not.toBe(topWord(r.bars));
        expect(r.why.length).toBeGreaterThan(20);
      }
    }
    if (tr.type === 'findFact') {
      expect(tr.sentences.filter((s) => s.made)).toHaveLength(1);
      expect(tr.sentences.length).toBeGreaterThanOrEqual(3);
      expect(tr.why.length).toBeGreaterThan(20);
    }
    if (tr.type === 'workbench') {
      expect(tr.start.prompt && tr.start.answer).toBeTruthy();
      expect(tr.steps.length).toBeGreaterThanOrEqual(2);
      for (const s of tr.steps) {
        expect(s.options.filter((o) => o.good)).toHaveLength(1);
        expect(s.options.length).toBeGreaterThanOrEqual(2);
        for (const o of s.options) expect(o.why?.length, o.text).toBeGreaterThan(10);
        const good = s.options.find((o) => o.good);
        expect(good.prompt && good.answer).toBeTruthy();
      }
    }
    if (tr.type === 'sort') {
      expect(tr.bins).toHaveLength(2);
      expect(tr.cards.length).toBeGreaterThanOrEqual(4);
      for (const c of tr.cards) { expect([0, 1]).toContain(c.bin); expect(c.why?.length, c.text).toBeGreaterThan(10); }
      expect(new Set(tr.cards.map((c) => c.bin)).size).toBe(2);
    }
  });

  it('lists exactly its glossary terms as New words', () => {
    const mine = GLOSSARY.terms.filter((t) => t.lesson === lesson.id).map((t) => t.term);
    expect(lesson.newWords).toEqual(mine);
    expect(newWordsOf(lesson).map((w) => w.term)).toEqual(mine);
  });

  it('uses no glossary term before the lesson that introduces it', () => {
    const hits = [];
    for (const { path, text } of lessonStrings(lesson)) {
      for (const term of early(text, idx)) if (!allowed(lesson.id, term)) hits.push(`${path}: "${term}" in "${text}"`);
    }
    expect(hits).toEqual([]);
  });

  it('has 3 different existing AI literacy questions to practise, 2 to 4 key points and no links out', () => {
    expect(lesson.practice).toHaveLength(3);
    expect(new Set(lesson.practice).size).toBe(3);
    for (const id of lesson.practice) expect(BANK_IDS.has(id), id).toBe(true);
    expect(lesson.keyPoints.length).toBeGreaterThanOrEqual(2);
    expect(lesson.keyPoints.length).toBeLessThanOrEqual(4);
    for (const k of lesson.keyPoints) expect(k.length).toBeGreaterThan(15);
    const raw = JSON.stringify(lesson);
    expect(raw).not.toMatch(/https?:|www\.|\.com\b/i);
  });
});

describe('no AI calls per student', () => {
  const src = (p) => readFileSync(fileURLToPath(new URL(p, import.meta.url)), 'utf8');
  it('the AI course code never calls a model or any service', () => {
    for (const p of ['./play.js', './glossary.js', '../../../pages/me/courses/AiScene.jsx', '../../../pages/me/courses/AiTryIt.jsx']) {
      const code = src(p);
      expect(code, p).not.toMatch(/\bfetch\(|XMLHttpRequest|\bhttp\(|api[_-]?key|openai|anthropic|\/v1\//i);
    }
  });
});
