// Deep learning course: every piece of written course content keeps the format of content/courses/dl/WRITING.md
// (the rules are lib/gecourse/check.js's, run against this course's order by ./check.js, plus this course's own rules:
// numpy practice with each test's own data, a course dataset per CSV, a tolerance for decimals, PyTorch only as
// comments in the step-through; this runs them on every finished lesson: its course file with "finished": true, its
// step-through and its extras). A lesson not finished yet is a slot: its title and video come from order.json and
// nothing else is checked. scripts/dl-steps.mjs --check keeps the frames.
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import COURSE from '../../content/courses/dl/course.json';
import ORDER from '../../content/dlcourse/order.json';
import DATASETS from '../../content/dlcourse/datasets.json';
import { DATASET_COLUMNS, courseFileProblems, dlProblems, extrasProblems, stepCodeProblems, stepsProblems, wordsProblems } from './check';
import { fillSteps } from '../../../scripts/dl-steps.mjs';
import { CHAPTERS, courseTotals, lessonEntry, lessonName, lessonsInOrder } from './order';

const name = (p) => p.split('/').pop().replace(/\.json$/, '');
const byName = (glob) => Object.fromEntries(Object.entries(glob).map(([p, x]) => [name(p), x]));
const COURSE_FILES = byName(import.meta.glob('../../content/dlcourse/lessons/*.json', { eager: true, import: 'default' }));
const STEPS = byName(import.meta.glob('../../content/courses/dl/lessons/*.json', { eager: true, import: 'default' }));
const EXTRAS = byName(import.meta.glob('../../content/courses/dl/extras/*.json', { eager: true, import: 'default' }));
const START = byName(import.meta.glob('../../content/dlcourse/start/*.json', { eager: true, import: 'default' }));
const FINISHED = Object.entries(COURSE_FILES).filter(([, f]) => f.finished === true).map(([id]) => id);
// the 71 video files' names, "<number> <title>" (the file is "<number> <title>.mp4")
const VIDEOS = readFileSync(new URL('../../content/dlcourse/videos.txt', import.meta.url), 'utf8').trim().split('\n');

// the chapter and lesson titles exactly as the syllabus and the video files name them
const TITLES = [
  ['Maths you need', ['Vectors and matrices', 'Dot product', 'Derivatives as slope', 'The chain rule']],
  ['The neuron', ['One neuron', 'Weights and bias', 'Activation functions', 'Perceptron and its limit']],
  ['Neural networks', ['Layers', 'Forward pass', 'Loss functions', 'Why depth helps']],
  ['How networks learn', ['Gradient descent recap', 'Backpropagation', 'Backprop by hand', 'Vanishing and exploding gradients']],
  ['PyTorch basics', ['Tensors', 'Autograd', 'Building a model with nn.Module', 'The training loop', 'Datasets and DataLoaders']],
  ['Your first real network', ['Digits with a neural network', 'Flat prices with a neural network', 'Saving and loading a model']],
  ['Training well', ['Optimisers - SGD, momentum, Adam', 'Learning rate and schedules', 'Batch size and epochs', 'Weight initialisation', 'Batch normalisation']],
  ['Fighting overfitting', ['Spotting overfitting in curves', 'Dropout', 'Weight decay', 'Early stopping', 'Data augmentation']],
  ['Convolutional networks', ['Why images need CNNs', 'Convolution and filters', 'Pooling', 'Building a CNN', 'Crop disease classifier']],
  ['Famous CNNs and transfer learning', ['LeNet to ResNet', 'Transfer learning', 'Fine-tuning a pretrained model']],
  ['Sequences and RNNs', ['Why order matters', 'Recurrent networks', 'LSTM and GRU', 'Electricity demand forecast']],
  ['Text for deep learning', ['Tokens', 'Word embeddings', 'Review sentiment with an LSTM']],
  ['Attention and transformers', ['Attention idea', 'Self-attention step by step', 'Multi-head attention', 'The transformer block', 'Positional encoding']],
  ['Pretrained language models', ['BERT and GPT families', 'Hugging Face pipelines', 'Fine-tuning for Telugu reviews']],
  ['Generative models', ['Autoencoders', 'GANs idea', 'Diffusion models idea']],
  ['Deploying a model', ['Inference vs training', 'A prediction API', 'Making models smaller']],
  ['Projects and interviews', ['Project - crop disease app', 'Project - review sentiment', 'Project - demand forecast', 'Deep learning interview questions']],
];
const START_TITLES = [['dl-start-what', '0.1', 'What is deep learning'], ['dl-start-vsml', '0.2', 'Deep learning vs machine learning'], ['dl-start-india', '0.3', 'Deep learning around you in India'], ['dl-start-tools', '0.4', 'Your tools - Colab and PyTorch']];

describe('the course shape', () => {
  it('Start here 0.1 to 0.4 (Chapter 0 of the syllabus), Chapters 1 to 17, 67 lessons: 71 video slots', () => {
    expect(ORDER.startHere.map((x) => [x.id, x.display, x.title])).toEqual(START_TITLES);
    expect(ORDER.startHere.every((x) => x.kind === 'video')).toBe(true);
    expect(CHAPTERS.map((c) => c.n)).toEqual(Array.from({ length: 17 }, (_, k) => k + 1));
    expect(lessonsInOrder()).toHaveLength(67);
    expect(ORDER.startHere.length + lessonsInOrder().length).toBe(71);
    for (const c of CHAPTERS) c.lessons.forEach((l, k) => { expect(l.display).toBe(`${c.n}.${k + 1}`); expect(l.id).toBe(`dl-${c.n}-${k + 1}`); });
    expect(CHAPTERS.every((c) => c.lang === 'python' && c.id === `dl-ch${c.n}`)).toBe(true);
    expect(ORDER.exam).toEqual({ passPercent: 85, tries: 3, waitHours: 24 });
    expect(lessonName('dl-13-2')).toBe('13.2 Self-attention step by step');
    expect(courseTotals()).toMatchObject({ lessons: 67, chapters: 17 });
  });

  it('chapter and lesson titles are exactly the syllabus\'s', () => {
    expect(CHAPTERS.map((c) => [c.title, c.lessons.map((l) => l.title)])).toEqual(TITLES);
  });

  it('every video file name is "<number> <title>" of its slot, in course order (Upload many matches them)', () => {
    const slots = [...ORDER.startHere, ...lessonsInOrder()].map((x) => `${x.display} ${x.title}`);
    expect(VIDEOS).toHaveLength(71);
    expect(slots).toEqual(VIDEOS);
    expect(VIDEOS).toContain('13.2 Self-attention step by step');
    expect(VIDEOS).toContain('0.4 Your tools - Colab and PyTorch');
    expect(VIDEOS).toContain('7.1 Optimisers - SGD, momentum, Adam');
  });

  it('course.json lists the same chapters and lessons as order.json, and the certificate needs the exam', () => {
    expect(COURSE.chapters.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])])).toEqual(CHAPTERS.map((c) => [c.id, c.title, c.lessons.map((l) => [l.id, l.title])]));
    expect(COURSE.certificate).toEqual({ title: 'Deep learning, step by step', needs: 'the course exam' });
  });

  it('every file belongs to a lesson in order.json; Chapters 1 to 12 and 13.2 (the sample) are finished', () => {
    for (const id of [...Object.keys(COURSE_FILES), ...Object.keys(STEPS), ...Object.keys(EXTRAS)]) expect(lessonEntry(id), id).not.toBeNull();
    const done = [...CHAPTERS.filter((c) => c.n <= 12).flatMap((c) => c.lessons.map((l) => l.id)), 'dl-13-2'];
    expect([...FINISHED].sort()).toEqual([...done].sort()); // file order puts dl-13-2 before dl-2-1
  });

  it('a chapter lists its quiz only once its file is written (Chapters 1 to 12)', () => {
    expect(COURSE.chapters.filter((c) => c.quiz).map((c) => [c.id, c.quiz])).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12].map((n) => [`dl-ch${n}`, `dl-q${n}`]));
  });

  it('Start here has its four pages, with the same titles as order.json', () => {
    expect(Object.keys(START).sort()).toEqual(['dl-start-india', 'dl-start-tools', 'dl-start-vsml', 'dl-start-what']);
    for (const s of ORDER.startHere) expect([START[s.id].id, START[s.id].title, START[s.id].kind]).toEqual([s.id, s.title, s.kind]);
    expect(JSON.stringify(START)).not.toMatch(/\p{Extended_Pictographic}|->/u);
  });
});

describe('the five course datasets', () => {
  it('handwritten digits, crop leaves, flat prices, product reviews and hourly electricity demand, each a CSV with its columns', () => {
    expect(DATASETS.datasets.map((d) => [d.id, d.file])).toEqual([['digits', 'digits.csv'], ['leaves', 'leaves.csv'], ['flats', 'flats.csv'], ['reviews', 'reviews.csv'], ['power', 'power.csv']]);
    expect(DATASET_COLUMNS['digits.csv']).toEqual([...Array.from({ length: 64 }, (_, k) => `p${k}`), 'digit']);
    expect(DATASET_COLUMNS['flats.csv']).toEqual(['area_sqft', 'bedrooms', 'age_years', 'locality', 'price_lakh']);
    expect(DATASET_COLUMNS['reviews.csv']).toEqual(['review_id', 'lang', 'text', 'label']);
    expect(DATASET_COLUMNS['power.csv']).toEqual(['time', 'demand_mw', 'temp_c', 'holiday']);
    for (const d of DATASETS.datasets) {
      expect(d.sample.split('\n')[0], d.id).toBe(d.columns.map((c) => c.name).join(','));
      expect(d.sample.trim().split('\n').length, d.id).toBeGreaterThanOrEqual(21);
      expect(d.sample.length, d.id).toBeLessThan(8000); // small enough to show and to run in the browser
      if (d.target) expect(d.columns.map((c) => c.name), d.id).toContain(d.target);
    }
    // the reviews are half Telugu, half English
    const langs = DATASETS.datasets.find((d) => d.id === 'reviews').sample.trim().split('\n').slice(1).map((r) => r.split(',')[1]);
    expect(langs.filter((l) => l === 'te').length).toBe(langs.filter((l) => l === 'en').length);
    // crop leaves: for learning only; no treatment is ever named
    const leaves = JSON.stringify(DATASETS.datasets.find((d) => d.id === 'leaves'));
    expect(leaves).toContain('local agriculture office');
    expect(leaves).not.toMatch(/spray|dose|pesticide|fungicide|insecticide|\bml per\b/i);
    expect(JSON.stringify(DATASETS)).not.toMatch(/https?:|www\.|\.com\b/i);
  });
});

describe('the checker runs against this course\'s order and its own rules', () => {
  it('a lesson id of another course is refused', () => {
    expect(courseFileProblems({ lesson: 'ml-3-3' }, 'ml-3-3')).toEqual(['ml-3-3: not in order.json']);
    expect(stepsProblems({ id: 'dl-13-2', course: 'ml' }, 'dl-13-2').join('\n')).toContain('course: dl');
  });
  it('refuses a problem without numpy, a test with no data of its own, a file that is not a course dataset, decimals without a tolerance, or unseeded random numbers', () => {
    const t = (out, data = '3 2\n') => ({ in: data, out });
    const good = { id: 'q', packages: ['numpy'], tolerance: 0.01, tests: [t('1.50'), t('2.25', '4 2\n')], solution: { python: 'import numpy as np\nrng = np.random.default_rng(0)\n' } };
    expect(dlProblems(good)).toEqual([]);
    expect(dlProblems({ ...good, packages: ['pandas'] }).join()).toContain('packages');
    expect(dlProblems({ ...good, tests: [t('1.50'), { in: '', out: '2' }] }).join()).toContain('its own data');
    const csv = { in: '', out: '2', files: { 'marks.csv': 'a\n1\n' } };
    expect(dlProblems({ ...good, packages: ['numpy', 'pandas'], tests: [t('1.50'), csv] }).join()).toContain('not a course dataset');
    const rev = { in: '', out: '2', files: { 'reviews.csv': 'text,label\nok,positive\n' } };
    expect(dlProblems({ ...good, tests: [t('1.50'), rev] }).join()).toContain('also loads pandas');
    expect(dlProblems({ ...good, tolerance: undefined }).join()).toContain('tolerance');
    expect(dlProblems({ ...good, solution: { python: 'import numpy as np\nw = np.random.rand(3)\n' } }).join()).toContain('seed');
    expect(dlProblems({ ...good, tests: [t('1.50'), t('tensor([1.])', '5 2\n')] }).join()).toContain('tensor');
  });
  it('a step-through may show PyTorch only as comments, with the Google Colab note', () => {
    const step = (prompt, text = 'x') => ({ steps: [{ prompt, text }] });
    expect(stepCodeProblems(step(['import numpy as np', '# import torch', '# try it in Google Colab']))).toEqual([]);
    expect(stepCodeProblems(step(['import torch'])).join()).toContain('imports torch');
    expect(stepCodeProblems(step(['import numpy as np', '# import torch'])).join()).toContain('Google Colab');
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
    expect(STEPS[id], `${id}: content/courses/dl/lessons/${id}.json`).toBeTruthy();
    expect(stepsProblems(STEPS[id], id)).toEqual([]);
    expect(wordsProblems(STEPS[id].words)).toEqual([]);
  });
  it('its extras: a cheat sheet and 5 MCQs', () => {
    expect(extrasProblems(EXTRAS[id], id)).toEqual([]);
  });
  it('the frames are what scripts/dl-steps.mjs writes', () => {
    expect(STEPS[id]).toEqual(fillSteps(STEPS[id]));
  });
  it('no emojis and no arrows anywhere', () => {
    const all = JSON.stringify([COURSE_FILES[id], STEPS[id], EXTRAS[id]]);
    expect(all).not.toMatch(/\p{Extended_Pictographic}/u);
    expect(all).not.toMatch(/->|=>|\u2192/);
  });
});

describe('the sample lesson 13.2 uses the video\'s numbers', () => {
  it('A [1, 0], B [0, 1], C [1, 1]: weights about 0.40, 0.20, 0.40 and the new A about [0.80, 0.60]', () => {
    const s = STEPS['dl-13-2'];
    const answers = s.steps.map((x) => x.answer.join('\n')).join('\n');
    expect(answers).toContain('weights: 0.4011 0.1978 0.4011');
    expect(answers).toContain('rounded like the video: 0.4 0.2 0.4');
    expect(answers).toContain('A weights 0.40 0.20 0.40 new 0.80 0.60');
    expect(answers).toContain('new A: 0.8022 0.5989');
    expect(COURSE_FILES['dl-13-2'].questions[3].tests[0].out).toBe('0.80 0.60');
  });
});
