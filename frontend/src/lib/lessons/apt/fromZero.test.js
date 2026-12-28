// nm7 Courses, Aptitude visually, from zero: no lesson (or chapter quiz) uses a method or term before the lesson that
// teaches it, and each teaching lesson lists its term in New words. The glossary is content/courses/aptitude/glossary/
// *.json (terms with the lesson that teaches them, and a small documented allow list). The checker is tested too: it
// catches LCM used before HCF and LCM, matches whole words in any case, and honours the allow list.
import { describe, expect, it } from 'vitest';
import { fromZeroProblems, usedWord } from './fromZero';
import COURSE from '../../../content/courses/aptitude/course.json';

const FILES = import.meta.glob('../../../content/courses/aptitude/lessons/*.json', { eager: true, import: 'default' });
const GLOSSARY_FILES = import.meta.glob('../../../content/courses/aptitude/glossary/*.json', { eager: true, import: 'default' });
const QUIZ_FILES = import.meta.glob('../../../content/courses/aptitude/quizzes/*.json', { eager: true, import: 'default' });

const LESSONS = Object.values(FILES);
const GLOSSARY = {
  terms: Object.values(GLOSSARY_FILES).flatMap((g) => g.terms || []),
  allow: Object.values(GLOSSARY_FILES).flatMap((g) => g.allow || []),
};
const IDS = COURSE.chapters.flatMap((ch) => ch.lessons.map((l) => l.id));
const ORDER = Object.fromEntries(IDS.map((id, k) => [id, k]));
// chapter numbers as the quiz files give them (the long-format course has no chapterBase: Chapter 1 is the first)
const CHAPTER_END = Object.fromEntries(COURSE.chapters.map((ch, ci) => [ci + (COURSE.chapterBase ?? 1), ORDER[ch.lessons[ch.lessons.length - 1].id]]));
const QUIZZES = Object.values(QUIZ_FILES);

describe('the glossary', () => {
  it('names each term once, with a planned teaching lesson and a short documented allow list', () => {
    const ids = GLOSSARY.terms.map((t) => t.id);
    expect(new Set(ids).size).toBe(ids.length);
    const words = GLOSSARY.terms.flatMap((t) => t.words.map((w) => w.toLowerCase()));
    expect(new Set(words).size, 'a word belongs to one term').toBe(words.length);
    for (const t of GLOSSARY.terms) expect(IDS, t.id).toContain(t.lesson);
    expect(GLOSSARY.allow.length).toBeLessThanOrEqual(8);
    for (const a of GLOSSARY.allow) expect(a.phrase && a.why, JSON.stringify(a)).toBeTruthy();
  });
});

describe('from zero', () => {
  it('no lesson or quiz uses a term before the lesson that teaches it', () => {
    expect(fromZeroProblems({ order: ORDER, lessons: LESSONS, glossary: GLOSSARY, quizzes: QUIZZES, chapterEnd: CHAPTER_END })).toEqual([]);
  });

  it('the checker catches a term used early, in any case, as a whole word, and keeps allowed phrases', () => {
    const order = { 'aptitude-0-1': 0, 'aptitude-1-2': 6 };
    const glossary = { terms: [{ id: 'hcf-lcm', words: ['LCM'], lesson: 'aptitude-1-2' }, { id: 'divisible', words: ['multiple'], lesson: 'aptitude-1-2' }], allow: [{ phrase: 'multiple choice', why: 'test format' }] };
    const early = { id: 'aptitude-0-1', newWords: [], steps: [{ title: 'Use the lcm', text: 'x' }], recap: [], keyPoints: [], tryIt: {} };
    expect(fromZeroProblems({ order, lessons: [early], glossary }).join()).toMatch(/aptitude-0-1 steps\.0\.title: uses "LCM"/);
    const fine = { ...early, steps: [{ title: 'A multiple choice question', text: 'CLCMX is not the word' }] };
    expect(fromZeroProblems({ order, lessons: [fine], glossary })).toEqual([]);
    expect(usedWord('Take the multiples', ['multiple'], [])).toBeNull();
    const teacher = { id: 'aptitude-1-2', newWords: [{ word: 'Something else', means: 'x' }], steps: [], recap: [], keyPoints: [], tryIt: {} };
    expect(fromZeroProblems({ order, lessons: [teacher], glossary }).join()).toMatch(/New words do not list LCM/);
    const quiz = { id: 'aptitude-q0', chapter: 0, questions: [{ q: 'What is the LCM of 4 and 6?', options: ['12', '24'] }] };
    expect(fromZeroProblems({ order, lessons: [], glossary, quizzes: [quiz], chapterEnd: { 0: 4 } }).join()).toMatch(/aptitude-q0 question 1: uses "LCM"/);
  });
});
