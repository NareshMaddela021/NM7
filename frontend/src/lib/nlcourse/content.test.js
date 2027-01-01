// NLP course: every piece of written course content keeps the format of content/courses/nl/WRITING.md (the rules are
// lib/gecourse/check.js's, run against this course's order by ./check.js, plus this course's own rules: plain Python
// practice (numpy or scikit-learn only where needed) with each test's own data, a course dataset per CSV, a tolerance
// for decimals, spaCy and Hugging Face only as comments in the step-through; this runs them on every finished lesson:
// its course file with "finished": true, its step-through and its extras). A lesson not finished yet is a slot: its
// title and video come from order.json and nothing else is checked. scripts/nl-steps.mjs --check keeps the frames.
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/nl/course.json';
import ORDER from '../../content/nlcourse/order.json';
import DATASETS from '../../content/nlcourse/datasets.json';
import { DATASET_COLUMNS, NO_LINKS, courseFileProblems, extrasProblems, nlProblems, stepCodeProblems, stepsProblems, wordsProblems } from './check';
import { fillSteps } from '../../../scripts/nl-steps.mjs';
import { CHAPTERS, courseTotals, lessonEntry, lessonName, lessonsInOrder } from './order';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const byName = (glob) => Object.fromEntries(Object.entries(glob).map(([p, x]) => [name(p), x]));
const COURSE_FILES = byName(import.meta.glob('../../content/nlcourse/lessons/*.json', { eager: true, import: 'default' }));
const STEPS = byName(import.meta.glob('../../content/courses/nl/lessons/*.json', { eager: true, import: 'default' }));
const EXTRAS = byName(import.meta.glob('../../content/courses/nl/extras/*.json', { eager: true, import: 'default' }));
const START = byName(import.meta.glob('../../content/nlcourse/start/*.json', { eager: true, import: 'default' }));
const FINISHED = Object.entries(COURSE_FILES).filter(([, f]) => f.finished === true).map(([id]) => id);
// the 30 video files' names, "<number> <title>" (the file is "<number> <title>.mp4")
const VIDEOS = readFileSync(new URL('../../content/nlcourse/videos.txt', import.meta.url), 'utf8').trim().split('\n');
const WRITING = readFileSync(new URL('../../content/courses/nl/WRITING.md', import.meta.url), 'utf8');

// the chapter and lesson titles exactly as the syllabus and the video files name them
const TITLES = [
  ['Cleaning text', ['Finding patterns with regular expressions', 'Splitting into words and sentences', 'Stop words, stemming and lemmatisation', 'Cleaning Telugu and Tenglish']],
  ['Text to numbers', ['Bag of words', 'TF-IDF', 'N-grams', 'Text similarity']],
  ['Sorting text', ['News topic classifier', 'Reading the mistakes']],
  ['Understanding sentences', ['Parts of speech', 'Finding names, places and dates', 'Pulling details from a bill']],
  ['Finding topics', ['Topic modelling', 'Grouping similar messages']],
  ['Search', ['Keyword search', 'Search by meaning', 'Measuring search quality']],
  ['Ready-made language models', ['Summarising', 'Translation', 'Models for Telugu and Hindi']],
  ['Speech', ['Speech to text', 'Text to speech']],
  ['Projects and interviews', ['Project - complaint sorter', 'Project - resume and job matcher', 'Project - voice note helper', 'NLP interview questions']],
];
const START_TITLES = [['nl-start-what', '0.1', 'What is NLP'], ['nl-start-india', '0.2', 'NLP around you in India'], ['nl-start-tools', '0.3', 'Your tools']];

describe('the course shape', () => {
  it('Start here 0.1 to 0.3 (Chapter 0 of the syllabus), Chapters 1 to 9, 27 lessons: 30 video slots', () => {
    expect(ORDER.startHere.map((x) => [x.id, x.display, x.title])).toEqual(START_TITLES);
    expect(ORDER.startHere.every((x) => x.kind === 'video')).toBe(true);
    expect(CHAPTERS.map((c) => c.n)).toEqual(Array.from({ length: 9 }, (_, k) => k + 1));
    expect(lessonsInOrder()).toHaveLength(27);
    expect(ORDER.startHere.length + lessonsInOrder().length).toBe(30);
    for (const c of CHAPTERS) c.lessons.forEach((l, k) => { expect(l.display).toBe(`${c.n}.${k + 1}`); expect(l.id).toBe(`nl-${c.n}-${k + 1}`); });
    expect(CHAPTERS.every((c) => c.lang === 'python' && c.id === `nl-ch${c.n}`)).toBe(true);
    expect(ORDER.exam).toEqual({ passPercent: 85, tries: 3, waitHours: 24 });
    expect(lessonName('nl-2-2')).toBe('2.2 TF-IDF');
    expect(courseTotals()).toMatchObject({ lessons: 27, chapters: 9 });
  });

  it('chapter and lesson titles are exactly the syllabus\'s', () => {
    expect(CHAPTERS.map((c) => [c.title, c.lessons.map((l) => l.title)])).toEqual(TITLES);
  });

  it('every video file name is "<number> <title>" of its slot, in course order (Upload many matches them)', () => {
    const slots = [...ORDER.startHere, ...lessonsInOrder()].map((x) => `${x.display} ${x.title}`);
    expect(VIDEOS).toHaveLength(30);
    expect(slots).toEqual(VIDEOS);
    expect(VIDEOS).toContain('2.2 TF-IDF');
    expect(VIDEOS).toContain('0.3 Your tools');
    expect(VIDEOS).toContain('1.3 Stop words, stemming and lemmatisation');
    expect(VIDEOS).toContain('9.2 Project - resume and job matcher');
  });

  it('course.json lists the same chapters and lessons as order.json, and the certificate needs the exam', () => {
    expect(COURSE.chapters.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])])).toEqual(CHAPTERS.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])]));
    expect(COURSE.certificate).toEqual({ title: 'NLP, step by step', needs: 'the course exam' });
    expect(COURSE.title).toBe('NLP, step by step');
  });

  it('every file belongs to a lesson in order.json, and all 27 lessons are finished, each with its three files', () => {
    for (const id of [...Object.keys(COURSE_FILES), ...Object.keys(STEPS), ...Object.keys(EXTRAS)]) expect(lessonEntry(id), id).not.toBeNull();
    const all = CHAPTERS.flatMap((c) => c.lessons.map((l) => l.id));
    expect(all.length).toBe(27);
    expect([...FINISHED].sort()).toEqual([...all].sort());
    for (const id of all) expect([!!STEPS[id], !!EXTRAS[id]], id).toEqual([true, true]);
  });

  it('every chapter has its quiz', () => {
    expect(COURSE.chapters.map((c) => c.quiz)).toEqual(CHAPTERS.map((c, k) => `nl-q${k + 1}`));
  });

  it('Start here has its three pages, with the same titles as order.json', () => {
    expect(Object.keys(START).sort()).toEqual(['nl-start-india', 'nl-start-tools', 'nl-start-what']);
    for (const s of ORDER.startHere) expect([START[s.id].id, START[s.id].title, START[s.id].kind]).toEqual([s.id, s.title, s.kind]);
    expect(JSON.stringify(START)).not.toMatch(/\p{Extended_Pictographic}|->|=>|\u2192/u);
    expect(JSON.stringify(START)).not.toMatch(/https?:|www\.|\.com\b/i);
    // the video's first program: Python keeps Telugu, len counts letters and signs
    expect(JSON.stringify(START['nl-start-tools'])).toContain('ఫోన్ బాగుంది');
  });
});

describe('the nine course datasets', () => {
  const sample = (id) => DATASETS.datasets.find((d) => d.id === id).sample;
  it('messages, reviews, headlines, bills, notices, queries, jobs, resumes and voice notes, each a CSV with its columns', () => {
    expect(DATASETS.datasets.map((d) => [d.id, d.file])).toEqual([['messages', 'messages.csv'], ['reviews', 'reviews.csv'], ['headlines', 'headlines.csv'], ['bills', 'bills.csv'], ['notices', 'notices.csv'], ['queries', 'queries.csv'], ['jobs', 'jobs.csv'], ['resumes', 'resumes.csv'], ['voice_notes', 'voice_notes.csv']]);
    expect(DATASET_COLUMNS['messages.csv']).toEqual(['msg_id', 'lang', 'text', 'team', 'split']);
    expect(DATASET_COLUMNS['headlines.csv']).toEqual(['headline_id', 'text', 'topic', 'split']);
    expect(DATASET_COLUMNS['resumes.csv']).toEqual(['resume_id', 'name', 'age', 'gender', 'text']);
    for (const d of DATASETS.datasets) {
      expect(d.sample.split('\n')[0], d.id).toBe(d.columns.map((c) => c.name).join(','));
      expect(d.sample.length, d.id).toBeLessThan(8000); // small enough to show and to run in the browser
      if (d.target) expect(d.columns.map((c) => c.name), d.id).toContain(d.target);
    }
    expect(JSON.stringify(DATASETS)).not.toMatch(NO_LINKS); // B.Com (a degree, in the 9.2 resumes) is not a link
    expect(JSON.stringify(DATASETS)).not.toMatch(/\p{Extended_Pictographic}/u);
  });
  it('the 9.1 messages: 30 train (10 per team) and 12 test (4 per team), Telugu, English and Tenglish', () => {
    const rows = sample('messages').trim().split('\n').slice(1).map((r) => r.split(','));
    const count = (split, team) => rows.filter((r) => r[4] === split && r[3] === team).length;
    for (const team of ['delivery', 'refund', 'quality']) { expect(count('train', team)).toBe(10); expect(count('test', team)).toBe(4); }
    expect(new Set(rows.map((r) => r[1]))).toEqual(new Set(['te', 'en', 'tenglish']));
    expect(sample('messages')).toContain('taste asalu baledu,quality,test');
  });
  it('the 4.3 bill and the 3.1 fresh headlines are the video\'s', () => {
    expect(sample('bills')).toContain('Invoice No: SB-1042');
    expect(sample('bills')).toContain('Total Rs. 3,422.00');
    expect(sample('headlines')).toContain('wicket keeper retires from test cricket,cricket,fresh');
    expect(sample('headlines').trim().split('\n').filter((r) => r.endsWith(',fresh'))).toHaveLength(12);
  });
  it('resumes carry no religion or caste, and the rule says name, age and gender are dropped before scoring', () => {
    expect(JSON.stringify(DATASETS.datasets.find((d) => d.id === 'resumes').columns)).not.toMatch(/religion|caste/i);
    expect(JSON.stringify(DATASETS.datasets.find((d) => d.id === 'resumes'))).toContain('removed before scoring');
    // the 9.2 video's four resumes, exactly the texts that gave its TF-IDF scores 0.27, 0.06, 0.00 and 0.69
    expect(sample('resumes')).toContain('1,Asha,22,female,B.Com graduate. Built sales dashboards in Power BI and Excel. Knows SQL queries.');
    expect(sample('resumes')).toContain('4,Kiran,22,male,Python Python SQL SQL Excel Excel Power BI data analyst data analyst');
    expect(sample('jobs')).toContain('1,Data analyst fresher,"Data analyst fresher. Skills: Python, SQL, Excel, Power BI. Clean data and build dashboards."');
    expect(WRITING).toContain('The tool only sorts the pile');
  });
});

describe('the checker runs against this course\'s order and its own rules', () => {
  it('a lesson id of another course is refused', () => {
    expect(courseFileProblems({ lesson: 'dl-13-2' }, 'dl-13-2')).toEqual(['dl-13-2: not in order.json']);
    expect(stepsProblems({ id: 'nl-2-2', course: 'dl' }, 'nl-2-2').join('\n')).toContain('course: nl');
  });
  it('refuses pandas, a test with no data of its own, a file that is not a course dataset, decimals without a tolerance, unseeded random numbers, spaCy in a solution', () => {
    const t = (out, data = '3\n') => ({ in: data, out });
    const good = { id: 'q', tolerance: 0.01, tests: [t('1.50'), t('2.25', '4\n')], solution: { python: 'import math\nprint(math.log(2))\n' } };
    expect(nlProblems(good)).toEqual([]);
    expect(nlProblems({ ...good, packages: ['pandas'] }).join()).toContain('packages');
    expect(nlProblems({ ...good, packages: ['numpy'] }).join()).toContain('never imports it');
    expect(nlProblems({ ...good, tests: [t('1.50'), { in: '', out: '2' }] }).join()).toContain('its own data');
    const csv = { in: '', out: '2', files: { 'marks.csv': 'a\n1\n' } };
    expect(nlProblems({ ...good, tests: [t('1.50'), csv] }).join()).toContain('not a course dataset');
    const msg = { in: '', out: '2', files: { 'messages.csv': 'text,mood\nok,happy\n' } };
    expect(nlProblems({ ...good, tests: [t('1.50'), msg] }).join()).toContain('columns');
    expect(nlProblems({ ...good, tolerance: undefined }).join()).toContain('tolerance');
    expect(nlProblems({ ...good, solution: { python: 'import random\nx = random.random()\n' } }).join()).toContain('seed');
    expect(nlProblems({ ...good, solution: { python: 'import spacy\nnlp = spacy.load("en_core_web_sm")\n' } }).join()).toContain('by hand');
    expect(nlProblems({ ...good, tests: [t('1.50'), t('np.float64(0.5)', '5\n')] }).join()).toContain('numpy repr');
  });
  it('a step-through may show spaCy and Hugging Face only as comments, with the Google Colab note', () => {
    const step = (prompt, text = 'x') => ({ steps: [{ prompt, text }] });
    expect(stepCodeProblems(step(['import re', '# spaCy, to read (try it in Google Colab):', '# import spacy']))).toEqual([]);
    expect(stepCodeProblems(step(['import spacy'])).join()).toContain('imports spacy');
    expect(stepCodeProblems(step(['from transformers import pipeline'])).join()).toContain('imports transformers');
    expect(stepCodeProblems(step(['import re', '# from sentence_transformers import SentenceTransformer'])).join()).toContain('Google Colab');
  });
});

describe.each(FINISHED)('finished lesson %s', (id) => {
  it('its course file: the intro card, 10 Python problems and 1 assignment', () => {
    expect(courseFileProblems(COURSE_FILES[id], id)).toEqual([]);
  });
  it('4 Easy, 4 Medium, 2 Hard, then the assignment (Medium or Hard)', () => {
    const qs = COURSE_FILES[id].questions;
    expect(qs.map((q) => q.level)).toEqual(['Easy', 'Easy', 'Easy', 'Easy', 'Medium', 'Medium', 'Medium', 'Medium', 'Hard', 'Hard', qs[10].level]);
    expect(['Medium', 'Hard']).toContain(qs[10].level);
  });
  it('its step-through: 4 to 7 steps, one guess, one common mistake, the new words', () => {
    expect(STEPS[id], `${id}: content/courses/nl/lessons/${id}.json`).toBeTruthy();
    expect(stepsProblems(STEPS[id], id)).toEqual([]);
    expect(wordsProblems(STEPS[id].words)).toEqual([]);
  });
  it('its step text is Telugu-first: every step opens with a Telugu sentence', () => {
    for (const s of STEPS[id].steps) expect(s.text, s.title).toMatch(/^[^A-Za-z]*[\u0C00-\u0C7F]/);
  });
  it('its extras: a cheat sheet and 5 MCQs', () => {
    expect(extrasProblems(EXTRAS[id], id)).toEqual([]);
  });
  it('the frames are what scripts/nl-steps.mjs writes', () => {
    expect(STEPS[id]).toEqual(fillSteps(STEPS[id]));
  });
  it('no emojis and no arrows anywhere', () => {
    const all = JSON.stringify([COURSE_FILES[id], STEPS[id], EXTRAS[id]]);
    expect(all).not.toMatch(/\p{Extended_Pictographic}/u);
    expect(all).not.toMatch(/->|=>|\u2192/);
  });
});

describe('the sample lesson 2.2 uses the video\'s numbers', () => {
  const answers = () => STEPS['nl-2-2'].steps.map((x) => x.answer.join('\n')).join('\n');
  it('by hand: TF of good 0.25; IDF the 0, food 0.41, good 1.10; TF x IDF food 0.10, good 0.27; logs 2.3 and 13.8', () => {
    const a = answers();
    expect(a).toContain('TF of good: 1 / 4 = 0.25');
    expect(a).toContain('the  TF 0.25 IDF 0.00 TF x IDF 0.00');
    expect(a).toContain('food TF 0.25 IDF 0.41 TF x IDF 0.10');
    expect(a).toContain('good TF 0.25 IDF 1.10 TF x IDF 0.27');
    expect(a).toContain('1 of 10: 2.3  1 of 1,000,000: 13.8');
  });
  it('scikit-learn: naa refund raledu scores 0.85 and 0.33; the first review the 0.39, food 0.50, good 0.66; Telugu cut to వర', () => {
    const a = answers();
    expect(a).toContain('5 refund inka raledu 0.85');
    expect(a).toContain('1 order inka raledu 0.33');
    expect(a).toContain('good by hand 0.27  sklearn 0.66');
    expect(a).toContain('food by hand 0.10  sklearn 0.50');
    expect(a).toContain('the  by hand 0.00  sklearn 0.39');
    expect(a).toContain('default: పడ వర');
    expect(a).toContain('token_pattern: పడింది లేదు వర్షం');
    expect(COURSE_FILES['nl-2-2'].questions[7].tests[0].out).toBe('food 0.50\ngood 0.66\nis 0.39\nthe 0.39\nlength 1.00');
  });
});
