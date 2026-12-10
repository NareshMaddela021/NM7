// nm7 Courses I2, AI basics for everyone: chapters 5 to 8 (all 34 lessons live), the 8 chapter quizzes (questions only:
// the answers are on the server, backend tests/test_ai_course_i2.py checks the key), the certificate, the Prompt
// practice tasks (60, no answers in the browser) and the connections: AI literacy questions and Prompt practice link
// lessons, the resume and interview prep pages suggest a chapter 5 lesson, Home's Start and Continue card, Learning
// paths' course tasks and Admin's Try it preview know the AI course. The glossary-order test in aiLessons.test.js covers
// the new lessons and the quizzes. No model is called by any of it.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import COURSE from '../../../content/courses/ai/course.json';
import LINKS from '../../../content/courses/ai/links.json';
import BANK from '../../../content/aptitude/questions/ai-literacy.json';
import PROMPTS from '../../../content/prompts/tasks.json';
import { hasQuiz, loadQuiz, quizProgress } from '../quiz';
import { continueCourse, courseTasks, isAiStep, liveLessons, startCourse } from '../links';
import { placeLesson, promptLessons, questionLessons } from './links';
import { aiTryAnswer, tryItText } from './admin';
import { KIND_IDS, TASKS, TOTAL, nextTask, taskById } from '../../prompts';

const FILES = import.meta.glob('../../../content/courses/ai/lessons/*.json', { eager: true, import: 'default' });
const QUIZ_FILES = import.meta.glob('../../../content/courses/ai/quizzes/*.json', { eager: true, import: 'default' });
const ORDER = COURSE.chapters.flatMap((ch) => ch.lessons.map((l) => l.id));
const lessonOf = (id) => FILES[`../../../content/courses/ai/lessons/${id}.json`];
const I2 = COURSE.chapters.slice(4).flatMap((ch) => ch.lessons.map((l) => l.id));

describe('AI basics, chapters 5 to 8', () => {
  it('has all 34 lessons, 16 of them in chapters 5 to 8 (the plan\'s Chapter 4 to 7)', () => {
    expect(I2).toHaveLength(16);
    for (const id of ORDER) expect(lessonOf(id), id).toBeTruthy();
    expect(Object.keys(FILES)).toHaveLength(34);
    expect(COURSE.chapters.slice(4).map((ch) => ch.title)).toEqual(['AI at work', 'Safety and ethics', 'Beyond chat', 'Interview questions on AI']);
  });

  it('uses the card sort for the privacy lesson, with made-up details only, and a fitting Try it everywhere', () => {
    const privacy = lessonOf('ai-6-1');
    expect(privacy.tryIt.type).toBe('sort');
    expect(privacy.tryIt.bins).toEqual(['Safe to paste', 'Not safe to paste']);
    expect(privacy.tryIt.task).toMatch(/made up/i);
    expect(JSON.stringify(privacy)).not.toMatch(/@/); // no email addresses, not even fake ones
    const types = new Set(I2.map((id) => lessonOf(id).tryIt.type));
    expect([...types].sort()).toEqual(['findFact', 'nextWord', 'sort', 'workbench']);
  });

  it('names no AI product (neutral words only)', () => {
    const raw = I2.map((id) => JSON.stringify(lessonOf(id))).join(' ') + JSON.stringify(PROMPTS) + JSON.stringify(QUIZ_FILES);
    expect(raw).not.toMatch(/chatgpt|openai|gemini|copilot|claude|anthropic|midjourney|llama|perplexity|linkedin/i);
  });
});

describe('the 8 chapter quizzes and the certificate', () => {
  it('every chapter has its quiz of 5 questions with 2 to 4 options, and no answers in the browser', async () => {
    expect(Object.keys(QUIZ_FILES)).toHaveLength(8);
    for (const [c, ch] of COURSE.chapters.entries()) {
      expect(ch.quiz).toBe(`ai-q${c + 1}`);
      expect(hasQuiz('ai', ch.quiz), ch.id).toBe(true);
      const q = await loadQuiz('ai', ch.quiz);
      expect(q).toMatchObject({ id: ch.quiz, course: 'ai', chapter: c + 1, title: `Chapter ${c + 1} quiz: ${ch.title}` });
      expect(q.questions).toHaveLength(5);
      for (const item of q.questions) {
        expect(item.q.length).toBeGreaterThan(10);
        expect(item.options.length).toBeGreaterThanOrEqual(2);
        expect(item.options.length).toBeLessThanOrEqual(4);
        expect(new Set(item.options).size).toBe(item.options.length);
      }
      expect(JSON.stringify(q)).not.toMatch(/"(answer|why|key)"/);
    }
    expect(quizProgress(COURSE, { 'ai-q1': { passed: true }, 'ai-q8': { passed: true }, 'ai-q2': { passed: false } })).toEqual({ done: 2, total: 8 });
  });

  it('has a certificate earned with every lesson and every chapter quiz', () => {
    expect(COURSE.certificate).toEqual({ title: 'AI basics for everyone', needs: 'every lesson and every chapter quiz' });
  });
});

describe('Prompt practice tasks', () => {
  it('has 60 pre-written tasks, 20 of each kind, with no answers in the browser', () => {
    expect(TOTAL).toBe(60);
    expect(KIND_IDS).toEqual(['better', 'missing', 'fix']);
    const ids = new Set();
    for (const t of TASKS) {
      expect(t.id).toMatch(/^prompt-(better|missing|fix)-([1-9]|1\d|20)$/);
      expect(t.id.split('-')[1]).toBe(t.kind);
      expect(ids.has(t.id)).toBe(false);
      ids.add(t.id);
      expect(['easy', 'medium', 'hard']).toContain(t.level);
      expect(t.situation.length).toBeGreaterThan(10);
      expect(!!t.prompt).toBe(t.kind !== 'better'); // missing and fix show the prompt to work on
      expect(t.options.length).toBeGreaterThanOrEqual(2);
      expect(t.options.length).toBeLessThanOrEqual(4);
      expect(new Set(t.options).size).toBe(t.options.length);
      expect(Object.keys(t).sort()).toEqual(['id', 'kind', 'level', 'options', 'situation', ...(t.prompt ? ['prompt'] : [])].sort());
    }
    for (const k of KIND_IDS) expect(TASKS.filter((t) => t.kind === k)).toHaveLength(20);
    expect(JSON.stringify(PROMPTS)).not.toMatch(/https?:|www\.|\.com\b|"(answer|why|hint)"/i);
  });

  it('finds a task and the next one in order', () => {
    expect(taskById('prompt-fix-20').kind).toBe('fix');
    expect(taskById('prompt-fix-21')).toBeNull();
    expect(nextTask('prompt-better-20').id).toBe('prompt-missing-1');
    expect(nextTask('prompt-fix-20')).toBeNull();
  });
});

describe('connections', () => {
  it('links every AI literacy question to lessons that use it, in course order', () => {
    expect(Object.keys(LINKS.questions)).toEqual(BANK.map((q) => q.id));
    for (const [qid, ids] of Object.entries(LINKS.questions)) {
      expect(ids.length, qid).toBeGreaterThan(0);
      for (const id of ids) expect(ORDER, `${qid} ${id}`).toContain(id);
      expect([...ids].sort((a, b) => ORDER.indexOf(a) - ORDER.indexOf(b))).toEqual(ids);
    }
    for (const id of ORDER) for (const qid of lessonOf(id).practice) expect(LINKS.questions[qid], `${id} ${qid}`).toContain(id);
    expect(questionLessons('apt-ai-literacy-e8').map((l) => l.id)).toEqual(['ai-6-1', 'ai-6-4']);
    expect(questionLessons('apt-ai-literacy-h2')[0]).toMatchObject({ id: 'ai-7-3', course: 'ai', to: '/me/courses/ai/ai-7-3' });
    expect(questionLessons('apt-percentages-e1')).toEqual([]);
  });

  it('links Prompt practice kinds to the prompting lessons and the resume and interview pages to chapter 5', () => {
    for (const k of KIND_IDS) {
      expect(LINKS.prompts[k].length).toBeGreaterThan(0);
      expect(promptLessons(k).map((l) => l.id)).toEqual(LINKS.prompts[k]);
      for (const id of LINKS.prompts[k]) expect(lessonOf(id).chapter).toBe(3);
    }
    expect(placeLesson('resumes')).toMatchObject({ id: 'ai-5-4', title: 'Resumes and job applications' });
    expect(placeLesson('interview')).toMatchObject({ id: 'ai-5-5', title: 'Interview practice' });
    expect(placeLesson('nowhere')).toBeNull();
  });

  it('Home: Continue the AI course after an AI lesson, Start the SQL course before any, with AI offered too', () => {
    const s = startCourse({});
    expect(s.course.id).toBe('sql');
    expect(s.ai).toMatchObject({ id: 'ai-1-1', to: '/me/courses/ai/ai-1-1' });
    expect(startCourse({ 'ai-1-1': 1 })).toBeNull();
    const c = continueCourse({ 'ai-1-1': 5, 'sql-1-1': 2 });
    expect(c.course.id).toBe('ai');
    expect(c.lesson.id).toBe('ai-1-2');
    expect(c.total).toBe(34);
    expect(continueCourse({ 'ai-1-1': 1, 'sql-1-1': 9 }).course.id).toBe('sql'); // the latest lesson's course
    expect(continueCourse(Object.fromEntries(ORDER.map((id) => [id, 1])))).toBeNull(); // every AI lesson done
  });

  it('Daily practice and other lists find AI lessons by id', () => {
    expect(liveLessons(['ai-8-3', 'sql-1-1', 'ai-9-9']).map((l) => l.id)).toEqual(['ai-8-3', 'sql-1-1']);
  });

  it('Learning paths: AI steps get the AI basics course task for their chapters', () => {
    expect(isAiStep({ title: 'LLMs, prompt & context engineering' })).toBe(true);
    expect(isAiStep({ title: 'Python for production' })).toBe(false);
    const first = courseTasks({ id: 's3', title: 'LLMs, prompt & context engineering' }, { 'ai-1-1': 1 });
    expect(first).toEqual([{ id: 'ai-ch1-4', text: 'Finish AI basics course chapters 1 to 4', done: 1, total: 18, finished: false, to: '/me/courses/ai/ai-1-2' }]);
    const later = courseTasks({ id: 's4', title: 'RAG (retrieval-augmented generation)' }, {});
    expect(later[0]).toMatchObject({ id: 'ai-ch5-8', done: 0, total: 16, to: '/me/courses/ai/ai-5-1' });
    expect(courseTasks({ id: 's8', title: 'LLMOps: evaluation, monitoring & safety' }, {})[0].id).toBe('ai-ch5-8');
    expect(courseTasks({ id: 's1', title: 'Python for production' }, {})).toEqual([]);
  });

  it('Admin previews each Try it\'s right answers', () => {
    expect(aiTryAnswer(lessonOf('ai-8-1').tryIt)).toBe('Thank you very much\nThe meeting starts at 10 am\nHappy birthday to you');
    expect(aiTryAnswer(lessonOf('ai-5-2').tryIt)).toBe('Made up: Total sales for the three months were 13,000 rupees.');
    expect(aiTryAnswer(lessonOf('ai-6-1').tryIt).split('\n')[1]).toMatch(/^Not safe to paste: /);
    expect(aiTryAnswer(lessonOf('ai-5-1').tryIt).split('\n')).toHaveLength(3);
    expect(tryItText({ scene: 'sql', tryIt: { solution: 'SELECT 1' } })).toBe('SELECT 1');
    expect(tryItText({ scene: 'dsa', tryIt: { solution: { python: 'def f(): pass' } } })).toBe('def f(): pass');
  });
});

describe('no AI calls per student', () => {
  const src = (p) => readFileSync(fileURLToPath(new URL(p, import.meta.url)), 'utf8');
  it('the I2 code never calls a model or an outside service (only nm7\'s own server marks Prompt practice)', () => {
    for (const p of ['./links.js', './admin.js', '../../prompts.js', '../../../pages/me/practice/PromptPractice.jsx', '../../../pages/me/courses/AiLinks.jsx']) {
      const code = src(p);
      expect(code, p).not.toMatch(/\bfetch\(|XMLHttpRequest|api[_-]?key|openai|anthropic|\/v1\//i);
    }
    expect(src('../../prompts.js')).toMatch(/\/api\/me\/prompts/);
  });
});
