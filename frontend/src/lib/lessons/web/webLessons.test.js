// How the web works and APIs: every web lesson, the course glossary ("from zero"), the API practice bank and the judge.
// The sandbox itself, every Try it's right and wrong request and every practice task are run against the real practice
// API in backend/tests/test_practice_api.py.
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import COURSE from '../../../content/courses/web/course.json';
import EASY from '../../../content/courses/web/practice/easy.json';
import CASES from '../../../content/courses/web/judge-cases.json';
import MCQS from '../../../content/aptitude/questions/networking-security.json';
import { courseById } from '../index';
import { labelOf } from '../labels';
import { MSG_KINDS, NODE_KINDS, PAGE_KINDS, REQUEST_LINE, STATUS_LINE, TIMING_PARTS, apply, firstView, timingParts, webStates, wireLines } from './play';
import { ALLOWED, TERMS, plainText, termPattern, termsIn, termsOf } from './glossary';
import { hintFor, judge } from './judge';
import { METHODS, PRACTICE_HOST } from './tester';

const DIR = join(__dirname, '../../../content/courses/web');
const read = (p) => JSON.parse(readFileSync(join(DIR, p), 'utf8'));
const PLANNED = COURSE.chapters.flatMap((c) => c.lessons.map((l) => l.id));
const FILES = readdirSync(join(DIR, 'lessons')).filter((f) => f.endsWith('.json')).map((f) => read(`lessons/${f}`));
const LESSONS = PLANNED.map((id) => FILES.find((l) => l.id === id)).filter(Boolean); // live lessons in course order
const BANK = new Map([EASY, ...['medium', 'hard'].filter((lv) => existsSync(join(DIR, `practice/${lv}.json`))).map((lv) => read(`practice/${lv}.json`))]
  .flatMap((f) => f.tasks.map((t) => [t.id, { ...t, level: f.level }])));
const MCQ_IDS = new Set(MCQS.map((q) => q.id));
const LABELS = ['concept', 'result', 'guess', 'mistake'];

/** Every piece of words a student reads in a lesson, with where it is (for the from-zero rule). */
function texts(l) {
  const out = [['goal', l.goal]];
  l.steps.forEach((s, k) => {
    out.push([`steps.${k}.title`, s.title], [`steps.${k}.text`, s.text]);
    if (s.guess) {
      out.push([`steps.${k}.guess.question`, s.guess.question], [`steps.${k}.guess.right`, s.guess.right], [`steps.${k}.guess.wrong`, s.guess.wrong]);
      s.guess.options.forEach((o, j) => out.push([`steps.${k}.guess.options.${j}`, o]));
    }
  });
  (l.recap || []).forEach((r, k) => out.push([`recap.${k}`, r]));
  (l.keyPoints || []).forEach((r, k) => out.push([`keyPoints.${k}`, r]));
  out.push(['tryIt.task', l.tryIt.task], ['tryIt.hint', l.tryIt.hint]);
  (l.tryIt.hints || []).forEach((h, k) => out.push([`tryIt.hints.${k}.text`, h.text]));
  return out;
}

describe('the web course plan', () => {
  it('has 10 chapters numbered from 0 and every lesson id matches its place', () => {
    expect(COURSE.chapterBase).toBe(0);
    expect(COURSE.chapters).toHaveLength(10);
    COURSE.chapters.forEach((ch, ci) => {
      expect(ch.id).toBe(`web-ch${ci}`);
      ch.lessons.forEach((l, li) => expect(l.id).toBe(`web-${ci}-${li + 1}`));
    });
    const c = courseById('web');
    expect(c.chapters[0].n).toBe(0);
    expect(c.lessons.find((l) => l.id === 'web-3-1')).toMatchObject({ chapter: 3, n: 1 });
  });
  it('has chapters 0 to 3 live (W1)', () => {
    const live = LESSONS.map((l) => l.id);
    for (const id of PLANNED.filter((x) => /^web-[0-3]-/.test(x))) expect(live).toContain(id);
  });
});

describe.each(LESSONS.map((l) => [l.id, l]))('web lesson %s', (id, l) => {
  const plan = COURSE.chapters.flatMap((c, ci) => c.lessons.map((x, li) => ({ ...x, chapter: ci, n: li + 1 }))).find((x) => x.id === id);
  it('matches the plan and has the parts of a lesson', () => {
    expect(l).toMatchObject({ course: 'web', chapter: plan.chapter, n: plan.n, title: plan.title, scene: 'web' });
    expect(l.goal.length).toBeGreaterThan(10);
    expect(l.steps.length).toBeGreaterThanOrEqual(5);
    expect(l.steps.length).toBeLessThanOrEqual(8);
    expect(l.steps.every((s) => LABELS.includes(labelOf(s.label)) && s.title && s.text)).toBe(true);
    expect(l.steps.some((s) => s.label === 'guess' && s.guess)).toBe(true);
    expect(l.steps.some((s) => labelOf(s.label) === 'mistake')).toBe(true);
    for (const s of l.steps) {
      if (s.label === 'guess') expect(s.guess).toBeTruthy();
      if (s.guess) {
        expect(s.guess.options.length).toBeGreaterThanOrEqual(2);
        expect(s.guess.options.length).toBeLessThanOrEqual(4);
        expect(new Set(s.guess.options).size).toBe(s.guess.options.length);
        expect(s.guess.options[s.guess.answer]).toBeDefined();
        expect(s.guess.right && s.guess.wrong).toBeTruthy();
        expect(s.guess.right).not.toMatch(/^(right|not quite)/i);
      }
    }
    expect(l.keyPoints.length).toBeGreaterThanOrEqual(2);
    expect(l.keyPoints.length).toBeLessThanOrEqual(4);
    expect(l.recap.length).toBeGreaterThanOrEqual(1);
  });
  it('draws only known boxes, messages, pages and timings, and real HTTP text', () => {
    expect(l.nodes.length).toBeGreaterThanOrEqual(2);
    expect(l.nodes.every((n) => NODE_KINDS.includes(n))).toBe(true);
    Object.keys(l.labels || {}).forEach((k) => expect(l.nodes).toContain(k));
    let view = firstView(l);
    const check = (f) => {
      view = apply(view, f);
      if (f.msg) {
        expect(view.nodes, JSON.stringify(f.msg)).toContain(f.msg.from);
        expect(view.nodes, JSON.stringify(f.msg)).toContain(f.msg.to);
        expect(f.msg.from).not.toBe(f.msg.to);
        expect(MSG_KINDS).toContain(f.msg.kind);
        expect(f.msg.label.length).toBeGreaterThan(0);
      }
      if (f.notes) Object.keys(f.notes).forEach((k) => expect(view.nodes).toContain(k));
      if (f.address) { expect(f.address.text).not.toMatch(/\s|:\/\//); expect(typeof f.address.lock).toBe('boolean'); }
      if (f.page) {
        expect(PAGE_KINDS).toContain(f.page.kind);
        if (f.page.kind === 'cards') expect(f.page.items.length).toBeGreaterThan(0);
        if (['error', 'text'].includes(f.page.kind)) expect(f.page.text).toBeTruthy();
      }
      if (f.timing) {
        Object.keys(f.timing).forEach((k) => expect([...TIMING_PARTS, 'upto']).toContain(k));
        TIMING_PARTS.forEach((k) => expect(f.timing[k]).toBeGreaterThan(0));
        if (f.timing.upto) expect(TIMING_PARTS).toContain(f.timing.upto);
      }
      if (f.wire) {
        if (f.wire.request) expect(f.wire.request.split('\n')[0]).toMatch(REQUEST_LINE);
        if (f.wire.response) expect(f.wire.response.split('\n')[0]).toMatch(STATUS_LINE);
        for (const t of [f.wire.request, f.wire.response].filter(Boolean)) {
          const lines = wireLines(t);
          const head = lines.slice(1, lines.findIndex((x) => x.kind === 'blank') >>> 0);
          expect(head.every((x) => x.kind === 'header'), t).toBe(true);
        }
      }
    };
    for (const s of l.steps) { (s.frames || []).forEach(check); (s.revealFrames || []).forEach(check); }
    const states = webStates(l);
    expect(states).toHaveLength(l.steps.length);
    states.forEach((st) => { expect(st.end.msg).toBeNull(); expect(st.end.typing).toBe(false); });
    expect(l.steps.some((s) => (s.frames || []).some((f) => f.msg))).toBe(true);
  });
  it('has a Try it on the request tester with a hint for the common mistake', () => {
    const t = l.tryIt;
    expect(t.task && t.hint).toBeTruthy();
    expect(METHODS).toContain(t.start.method);
    expect(METHODS).toContain(t.solution.method);
    expect(t.solution.url).toMatch(new RegExp(`^https://${PRACTICE_HOST.replace(/\./g, '\\.')}/api`));
    expect(t.check.method || t.check.path || t.check.pathRe).toBeTruthy();
    expect(t.check.status).toBeGreaterThanOrEqual(200);
    expect(JSON.stringify(t.start)).not.toBe(JSON.stringify(t.solution)); // the starter is not already right
    expect(t.hints.length).toBeGreaterThanOrEqual(1);
    t.hints.forEach((h) => { expect(Object.keys(h.when).length).toBeGreaterThan(0); expect(h.text.length).toBeGreaterThan(10); });
  });
  it('links 3 API practice tasks and only existing Networking and security questions', () => {
    expect(l.practice).toHaveLength(3);
    expect(new Set(l.practice).size).toBe(3);
    l.practice.forEach((p) => expect(BANK.has(p), p).toBe(true));
    (l.mcqs || []).forEach((q) => expect(MCQ_IDS.has(q), q).toBe(true));
  });
  it('stays inside nm7: no outside links', () => {
    for (const [where, text] of texts(l)) {
      expect(text, where).not.toMatch(/www\.|\.com\b/i);
      for (const m of String(text).match(/[a-z]+:\/\/[^\s]+/gi) || []) expect(m, where).toMatch(/^https:\/\/(practice\.)?nm7\.si\//);
    }
  });
});

describe('the glossary and the from-zero rule', () => {
  const index = new Map(PLANNED.map((id, k) => [id, k]));
  it('gives every term one lesson in the plan, once', () => {
    const seen = new Set();
    for (const t of TERMS) {
      expect(index.has(t.lesson), t.term).toBe(true);
      expect(t.meaning.length, t.term).toBeGreaterThan(10);
      expect(seen.has(t.term.toLowerCase()), t.term).toBe(false);
      seen.add(t.term.toLowerCase());
    }
  });
  it("keeps each chapter's terms in its own file (ch<N>.json)", () => {
    for (const f of readdirSync(join(DIR, 'glossary')).filter((x) => /^ch\d+\.json$/.test(x))) {
      const n = f.match(/\d+/)[0];
      read(`glossary/${f}`).terms.forEach((t) => expect(t.lesson.split('-')[1], t.term).toBe(n));
    }
  });
  it('keeps the allow list small and only for terms', () => {
    expect(Object.keys(ALLOWED).length).toBeLessThanOrEqual(8);
    Object.keys(ALLOWED).forEach((w) => expect(TERMS.some((t) => t.term.toLowerCase() === w), w).toBe(true));
  });
  it('matches whole words, plurals and aliases, any case, and leaves addresses out', () => {
    const t = (word) => TERMS.find((x) => x.term === word);
    expect(termPattern(t('server')).test('Two Servers')).toBe(true);
    expect(termPattern(t('server')).test('observer')).toBe(false);
    expect(termPattern(t('IP address')).test('ip addresses')).toBe(true);
    expect(termPattern(t('query')).test('two queries')).toBe(true);
    expect(termPattern(t('front end')).test('a frontend developer')).toBe(true);
    expect(termPattern(t('web')).test('a website')).toBe(false);
    expect(termPattern(t('GET')).test('get the job')).toBe(false); // allow-listed everyday verb: only GET counts
    expect(termPattern(t('GET')).test('send a GET')).toBe(true);
    expect(plainText('open https://practice.nm7.si/api/jobs now')).toBe('open now');
  });
  it.each(LESSONS.map((l) => [l.id, l]))('%s lists exactly its own new words', (id, l) => {
    expect(l.newWords).toEqual(termsOf(id).map((t) => t.term));
    expect(l.newWords.length).toBeGreaterThan(0);
  });
  it.each(LESSONS.map((l) => [l.id, l]))('%s uses no word before the lesson that teaches it', (id, l) => {
    const here = index.get(id);
    const bad = [];
    for (const [where, text] of texts(l)) {
      for (const t of termsIn(text)) if (index.get(t.lesson) > here) bad.push(`${where}: "${t.term}" (taught in ${t.lesson})`);
    }
    for (const t of termsOf(id)) {
      for (const u of termsIn(t.meaning)) if (index.get(u.lesson) > here) bad.push(`new word ${t.term}: "${u.term}" (taught in ${u.lesson})`);
    }
    expect(bad).toEqual([]);
  });
  it('checks the chapter quizzes too, once they exist (W3)', () => {
    for (const ch of COURSE.chapters.filter((c) => c.quiz && existsSync(join(DIR, `quizzes/${c.quiz}.json`)))) {
      const quiz = read(`quizzes/${ch.quiz}.json`);
      const last = Math.max(...ch.lessons.map((x) => index.get(x.id)));
      for (const q of quiz.questions) {
        for (const text of [q.q, ...(q.options || [])]) {
          for (const t of termsIn(text)) expect(index.get(t.lesson), `${ch.quiz}: ${t.term}`).toBeLessThanOrEqual(last);
        }
      }
    }
  });
});

describe('the reference lesson: What happens when you type a URL', () => {
  const l = LESSONS.find((x) => x.id === 'web-3-1');
  const msgs = (s) => [...(s.frames || []), ...(s.revealFrames || [])].filter((f) => f.msg).map((f) => f.msg.label);
  it('has the 8 steps of the plan in order', () => {
    expect(l.steps.map((s) => s.title)).toEqual(['You type nm7.si/jobs', 'DNS finds the address', 'Guess what the browser sends now', 'The request travels',
      'The server gets the data', 'The response comes back', 'Where students slip: 404 vs 500', 'Every app works like this']);
    expect(l.steps[0].frames[0]).toMatchObject({ address: { text: 'nm7.si/jobs', lock: true }, typing: true });
    expect(msgs(l.steps[1])).toEqual(expect.arrayContaining(['nm7.si ?', '76.76.21.21']));
    const g = l.steps[2].guess;
    expect(l.steps[2].label).toBe('guess');
    expect(g.options[g.answer]).toMatch(/HTTP request: GET \/jobs/);
    expect(l.steps[3].frames.find((f) => f.wire).wire.request).toMatch(/^GET \/jobs HTTP\/1\.1\nHost: nm7\.si/);
    expect(msgs(l.steps[4])).toEqual(expect.arrayContaining(['4 rows']));
    expect(msgs(l.steps[4]).some((m) => /^SELECT/.test(m))).toBe(true);
    expect(msgs(l.steps[5])).toContain('200 OK');
    expect(l.steps[5].frames.find((f) => f.page).page.items).toHaveLength(4);
    expect(labelOf(l.steps[6].label)).toBe('mistake');
    expect(msgs(l.steps[6])).toEqual(['GET /jobz', '404 Not Found']);
    expect(l.steps[7].text).toMatch(/180 milliseconds/);
    expect(timingParts(l.steps[7].frames[0].timing).total).toBe(180);
  });
  it('Try it: all jobs nudges, job 9 is a 404 hint, job 2 is right', async () => {
    const t = l.tryIt;
    expect(t.start.url).toBe('https://practice.nm7.si/api/jobs');
    const all = { request: { method: 'GET', path: '/api/jobs', query: {} }, response: { status: 200, json: [{ id: 1 }] } };
    all.verdict = await judge(t.check, all.request, all.response);
    expect(all.verdict).toEqual({ passed: false, failed: 'path' });
    expect(hintFor(t, all)).toMatch(/every job/);
    const nine = { request: { method: 'GET', path: '/api/jobs/9', query: {} }, response: { status: 404, json: { error: 'Job 9 not found.' } } };
    nine.verdict = await judge(t.check, nine.request, nine.response);
    expect(nine.verdict.passed).toBe(false);
    expect(hintFor(t, nine)).toMatch(/^404/);
    expect(await judge(t.check, { method: 'GET', path: '/api/jobs/2', query: {} }, { status: 200, json: { id: 2, title: 'Frontend developer' } })).toEqual({ passed: true, failed: null });
  });
});

describe('the API practice bank', () => {
  it('has about a third of the bank as Easy tasks, each ready on the tester', () => {
    expect(EASY.level).toBe('easy');
    expect(EASY.tasks.length).toBeGreaterThanOrEqual(30);
    EASY.tasks.forEach((t, k) => {
      expect(t.id).toBe(`api-e${k + 1}`);
      expect(t.title && t.task && t.hint).toBeTruthy();
      expect(METHODS).toContain(t.start.method);
      expect(t.start.url.startsWith(`https://${PRACTICE_HOST}/api`)).toBe(true);
      expect(Array.isArray(t.start.headers) && typeof t.start.body === 'string').toBe(true);
      (t.hints || []).forEach((h) => expect(Object.keys(h.when).length).toBeGreaterThan(0));
    });
  });
});

describe('the judge', () => {
  it.each(CASES.cases.map((c) => [c.name, c]))('%s (same answer as the server judge)', async (name, c) => {
    const again = c.again ? async () => c.again : undefined;
    expect(await judge(c.check, c.request, c.response, again)).toEqual(c.expect);
  });
  it('picks the first hint that fits, and the fallback', () => {
    const task = { hint: 'fallback', hints: [{ when: { error: 'unknown_host' }, text: 'name' }, { when: { method: 'GET', status: 200 }, text: 'get' }, { when: { failed: 'body' }, text: 'body' }] };
    expect(hintFor(task, { error: 'unknown_host' })).toBe('name');
    expect(hintFor(task, { request: { method: 'GET' }, response: { status: 200 } })).toBe('get');
    expect(hintFor(task, { request: { method: 'POST' }, response: { status: 201 }, verdict: { failed: 'body' } })).toBe('body');
    expect(hintFor(task, { request: { method: 'POST' }, response: { status: 500 }, verdict: { failed: 'status' } })).toBe('fallback');
  });
});
