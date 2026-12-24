// Agentic AI course: every piece of written course content keeps the format of content/courses/ag/WRITING.md (the
// rules are lib/gecourse/check.js's, run against this course's order by ./check.js; this runs them on every finished
// lesson: its course file with "finished": true, its step-through and its extras). A lesson not finished yet is a slot:
// its title and video come from order.json and nothing else is checked. scripts/ag-steps.mjs --check keeps the frames.
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/ag/course.json';
import ORDER from '../../content/agcourse/order.json';
import { courseFileProblems, extrasProblems, stepsProblems, wordsProblems } from './check';
import { fillSteps } from '../../../scripts/ag-steps.mjs';
import { CHAPTERS, courseTotals, lessonEntry, lessonName, lessonsInOrder } from './order';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const byName = (glob) => Object.fromEntries(Object.entries(glob).map(([p, x]) => [name(p), x]));
const COURSE_FILES = byName(import.meta.glob('../../content/agcourse/lessons/*.json', { eager: true, import: 'default' }));
const STEPS = byName(import.meta.glob('../../content/courses/ag/lessons/*.json', { eager: true, import: 'default' }));
const EXTRAS = byName(import.meta.glob('../../content/courses/ag/extras/*.json', { eager: true, import: 'default' }));
const FINISHED = Object.entries(COURSE_FILES).filter(([, f]) => f.finished === true).map(([id]) => id);

// the lesson titles exactly as the video files name them
const TITLES = [
  ['Tools', ['Giving an LLM a tool', 'Writing good tool descriptions', 'Tool results and errors']],
  ['Planning', ['ReAct: think, act, observe', 'Breaking a goal into steps', 'Knowing when to stop']],
  ['Building an agent', ['The agent loop', 'A research agent with web search', 'An agent that writes and runs code']],
  ['Memory', ['Short-term memory', 'Long-term memory with a vector store', 'Remembering the user']],
  ['LangGraph', ['Graphs, nodes and edges', 'State and branching', 'Human approval in the loop', 'Retries and checkpoints']],
  ['MCP', ['What MCP is', 'Using an MCP server', 'Building a small MCP server']],
  ['Multi-agent systems', ['A manager and workers', 'Agents that review each other', 'When one agent is enough']],
  ['Safe and reliable agents', ['Guardrails and permissions', 'Testing agents', 'Cost, time and logs']],
  ['Capstone', ['A job-search agent for nm7', 'Agentic AI interview practice']],
];

describe('the course shape', () => {
  it('Start here 0.1 and 0.2, Chapters 1 to 9, 27 lessons: 29 video slots', () => {
    expect(ORDER.startHere.map((x) => [x.id, x.kind, x.display, x.title])).toEqual([['ag-start-what', 'video', '0.1', 'What an AI agent is'], ['ag-start-kinds', 'video', '0.2', 'Chatbot, workflow or agent']]);
    expect(CHAPTERS.map((c) => c.n)).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9]);
    expect(lessonsInOrder()).toHaveLength(27);
    for (const c of CHAPTERS) c.lessons.forEach((l, k) => { expect(l.display).toBe(`${c.n}.${k + 1}`); expect(l.id).toBe(`ag-${c.n}-${k + 1}`); });
    expect(CHAPTERS.every((c) => c.lang === 'python')).toBe(true);
    expect(ORDER.exam).toEqual({ passPercent: 85, tries: 3, waitHours: 24 });
    expect(lessonName('ag-3-1')).toBe('3.1 The agent loop');
    expect(courseTotals()).toMatchObject({ lessons: 27, chapters: 9 });
  });

  it('chapter and lesson titles are exactly the video files\'', () => {
    expect(CHAPTERS.map((c) => [c.title, c.lessons.map((l) => l.title)])).toEqual(TITLES);
  });

  it('course.json lists the same chapters and lessons as order.json', () => {
    expect(COURSE.chapters.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])])).toEqual(CHAPTERS.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])]));
  });

  it('every file belongs to a lesson in order.json, and 3.1 (the sample) is finished', () => {
    for (const id of [...Object.keys(COURSE_FILES), ...Object.keys(STEPS), ...Object.keys(EXTRAS)]) expect(lessonEntry(id), id).not.toBeNull();
    expect(FINISHED).toContain('ag-3-1');
  });
});

describe('the checker runs against this course\'s order', () => {
  it('a lesson id of another course is refused', () => {
    expect(courseFileProblems({ lesson: 'ge-7-2' }, 'ge-7-2')).toEqual(['ge-7-2: not in order.json']);
    expect(stepsProblems({ id: 'ag-3-1', course: 'ge' }, 'ag-3-1').join('\n')).toContain('course: ag');
  });
});

describe.each(FINISHED)('finished lesson %s', (id) => {
  it('its course file: the intro card, 10 Python problems and 1 assignment', () => {
    expect(courseFileProblems(COURSE_FILES[id], id)).toEqual([]);
  });
  it('its step-through: 4 to 7 steps, one guess, one common mistake, the new words', () => {
    expect(STEPS[id], `${id}: content/courses/ag/lessons/${id}.json`).toBeTruthy();
    expect(stepsProblems(STEPS[id], id)).toEqual([]);
    expect(wordsProblems(STEPS[id].words)).toEqual([]);
  });
  it('its extras: a cheat sheet and 5 MCQs', () => {
    expect(extrasProblems(EXTRAS[id], id)).toEqual([]);
  });
  it('the frames are what scripts/ag-steps.mjs writes', () => {
    expect(STEPS[id]).toEqual(fillSteps(STEPS[id]));
  });
});
