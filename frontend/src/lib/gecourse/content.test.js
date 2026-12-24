// GenAI engineering course: every piece of written course content keeps the format of content/courses/ge/WRITING.md
// (the rules are in check.js; this runs them on every finished lesson: its course file with "finished": true, its
// step-through and its extras). A lesson not finished yet is a slot: its title and video come from order.json and
// nothing else is checked. scripts/ge-steps.mjs --check keeps the frames.
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/ge/course.json';
import ORDER from '../../content/gecourse/order.json';
import { courseFileProblems, extrasProblems, importsOf, programProblems, stepsProblems, wordsProblems } from './check';
import { fillSteps } from '../../../scripts/ge-steps.mjs';
import { CHAPTERS, lessonEntry, lessonsInOrder } from './order';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const byName = (glob) => Object.fromEntries(Object.entries(glob).map(([p, x]) => [name(p), x]));
const COURSE_FILES = byName(import.meta.glob('../../content/gecourse/lessons/*.json', { eager: true, import: 'default' }));
const STEPS = byName(import.meta.glob('../../content/courses/ge/lessons/*.json', { eager: true, import: 'default' }));
const EXTRAS = byName(import.meta.glob('../../content/courses/ge/extras/*.json', { eager: true, import: 'default' }));
const FINISHED = Object.entries(COURSE_FILES).filter(([, f]) => f.finished === true).map(([id]) => id);

// the lesson titles exactly as the video files name them
const TITLES = [
  ['LLMs for builders', ['Embeddings in pictures', 'Attention in pictures', 'Transformers in pictures', 'Open and closed models', 'Picking a model: cost, speed, quality']],
  ['Calling LLM APIs', ['Your first API call', 'Messages and roles', 'Streaming answers', 'Errors, limits and retries', 'Local models with Ollama']],
  ['Structured output', ['Pydantic models', 'Validated LLM output', 'Function calling basics']],
  ['LangChain basics', ['What LangChain is', 'Prompt templates', 'Chains with LCEL', 'Output parsers']],
  ['Chatbot with memory', ['Chat history', 'Trimming and summarising history', 'A chat app with Streamlit']],
  ['Embeddings and vector databases', ['Making embeddings', 'Similarity search', 'A vector database', 'Splitting documents into chunks']],
  ['RAG', ['RAG in pictures', 'Chat with a PDF', 'Showing sources', 'Chat with a website']],
  ['Better RAG', ['Hybrid search', 'Re-ranking', 'Checking RAG answers', 'Chat with a SQL database']],
  ['Hugging Face', ['The Hub and models', 'Running open models', 'Fine-tuning: when and how']],
  ['Shipping it', ['A FastAPI endpoint', 'Deploying to Hugging Face Spaces', 'Cost, caching and logs']],
  ['Capstone', ['Capstone: doubt-solver bot']],
];

describe('the course shape', () => {
  it('Start here 0.1 and 0.2, Chapters 1 to 11, 39 lessons: 41 video slots', () => {
    expect(ORDER.startHere.map((x) => [x.id, x.kind, x.display, x.title])).toEqual([['ge-start-what', 'video', '0.1', 'What a GenAI engineer builds'], ['ge-start-how', 'video', '0.2', 'Tools, keys and setup']]);
    expect(CHAPTERS.map((c) => c.n)).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]);
    expect(lessonsInOrder()).toHaveLength(39);
    for (const c of CHAPTERS) c.lessons.forEach((l, k) => { expect(l.display).toBe(`${c.n}.${k + 1}`); expect(l.id).toBe(`ge-${c.n}-${k + 1}`); });
    expect(CHAPTERS.every((c) => c.lang === 'python')).toBe(true);
    expect(ORDER.exam).toEqual({ passPercent: 85, tries: 3, waitHours: 24 });
  });

  it('chapter and lesson titles are exactly the video files\'', () => {
    expect(CHAPTERS.map((c) => [c.title, c.lessons.map((l) => l.title)])).toEqual(TITLES);
  });

  it('course.json lists the same chapters and lessons as order.json', () => {
    expect(COURSE.chapters.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])])).toEqual(CHAPTERS.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])]));
  });

  it('every file belongs to a lesson in order.json', () => {
    for (const id of [...Object.keys(COURSE_FILES), ...Object.keys(STEPS), ...Object.keys(EXTRAS)]) expect(lessonEntry(id), id).not.toBeNull();
  });
});

describe('the checker itself (a made-up problem)', () => {
  const good = {
    id: 'ge-7-2-q1', display: '7.2.1', kind: 'practice', level: 'Easy', type: 'program', title: 'Count the pages',
    prompt: 'Load notes.pdf with load_pdf() and print how many pages it has.',
    files: { 'pdf.py': 'def load_pdf(name):\n    return [p for p in open(name.replace(".pdf", ".txt")).read().split("---")]\n', 'notes.txt': 'a---b---c' },
    tests: [{ in: '', out: '3' }, { in: '', out: '1', files: { 'pdf.py': 'def load_pdf(name):\n    return ["x"]\n' } }, { in: 'x', out: '3' }, { in: 'y', out: '3' }, { in: 'z', out: '3' }],
    examples: [{ test: 0, why: 'Three pages.' }, { test: 1, why: 'One page.' }, { test: 2, why: 'Input is not used.' }],
    hints: { idea: 'A list has a length.', approach: 'Call load_pdf, then len.', outline: 'pages = load_pdf(...); print(len(pages))' },
    tutorial: { steps: ['Import load_pdf.', 'Print the length.'], why: 'load_pdf gives one item per page.' },
    solution: { python: 'from pdf import load_pdf\nprint(len(load_pdf("notes.pdf")))\n' }, starter: { python: 'from pdf import load_pdf\n' },
  };
  it('a good problem has no problems', () => {
    expect(programProblems(good, { lessonId: 'ge-7-2', k: 1, kind: 'practice' })).toEqual([]);
  });
  it('a heavy library or a module that is not a stub is refused', () => {
    expect(importsOf('import json, re\nfrom langchain.chains import x\n# import torch\ns = "import fastapi"')).toEqual(['json', 're', 'langchain']);
    const bad = programProblems({ ...good, solution: { python: 'from langchain_community.document_loaders import PyPDFLoader\nimport json\n' } }, { lessonId: 'ge-7-2', k: 1, kind: 'practice' });
    expect(bad.join('\n')).toContain('imports langchain_community');
  });
  it('levels, tests and hints are checked', () => {
    const bad = programProblems({ ...good, level: 'Hard', tests: good.tests.slice(0, 4), hints: ['a'] }, { lessonId: 'ge-7-2', k: 1, kind: 'practice' }).join('\n');
    expect(bad).toContain('level: problem 1 is Easy');
    expect(bad).toContain('tests: at least 5');
    expect(bad).toContain('hints: { idea, approach, outline }');
  });
});

describe.each(FINISHED)('finished lesson %s', (id) => {
  it('its course file: the intro card, 10 Python problems and 1 assignment', () => {
    expect(courseFileProblems(COURSE_FILES[id], id)).toEqual([]);
  });
  it('its step-through: 4 to 7 steps, one guess, one common mistake, the new words', () => {
    expect(STEPS[id], `${id}: content/courses/ge/lessons/${id}.json`).toBeTruthy();
    expect(stepsProblems(STEPS[id], id)).toEqual([]);
    expect(wordsProblems(STEPS[id].words)).toEqual([]);
  });
  it('its extras: a cheat sheet and 5 MCQs', () => {
    expect(extrasProblems(EXTRAS[id], id)).toEqual([]);
  });
  it('the frames are what scripts/ge-steps.mjs writes', () => {
    expect(STEPS[id]).toEqual(fillSteps(STEPS[id]));
  });
});
