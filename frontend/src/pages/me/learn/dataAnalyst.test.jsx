// Learning path batch 1: the Data Analyst roadmap and quiz, the project card without resume lines, and the rule that
// learning paths never send people to outside practice or interview-prep sites (all practice happens inside Nm7).
import { describe, expect, it } from 'vitest';
import { readdirSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { renderToStaticMarkup } from 'react-dom/server';
import { ROADMAPS, isReady, roadState, roleById } from '../../../lib/learnPaths';
import { QUIZZES, quizFor } from '../../../lib/stepQuiz';
import { Project } from './Roadmap';

const road = ROADMAPS['data-analyst'];
const topics = road.steps.flatMap((s) => s.groups.flatMap((g) => g.topics)).map((t) => t.id);

describe('Data Analyst roadmap', () => {
  it('loads with 10 steps and 95 unique topics, and is ready', () => {
    expect(road.title).toBe('Data Analyst');
    expect(road.steps).toHaveLength(10);
    expect(topics).toHaveLength(95);
    expect(new Set(topics).size).toBe(95);
    expect(roadState(road, { done: [] })).toMatchObject({ total: 95, done: 0 });
    const role = roleById('data-analyst');
    expect(role.meta).toEqual({ steps: 10, topics: 95, time: '2-8 months' });
    expect(isReady(role)).toBe(true);
  });

  it('has 10 questions in steps 1-8, 5 in step 9, none in step 10, and 2 tasks in steps 1-8', () => {
    let n = 0;
    for (const s of road.steps) {
      const q = quizFor('data-analyst', s.id);
      if (s.id === 's10') { expect(q).toBe(null); continue; }
      expect(q.questions.length, s.id).toBe(s.id === 's9' ? 5 : 10);
      expect(q.tasks || [], s.id).toHaveLength(s.id === 's9' ? 0 : 2);
      n += q.questions.length;
    }
    expect(n).toBe(85);
  });

  it('every quiz answer points at one of its options', () => {
    for (const [slug, quiz] of Object.entries(QUIZZES)) {
      for (const [id, step] of Object.entries(quiz.steps)) {
        for (const q of step.questions) {
          expect(Number.isInteger(q.answer), `${slug} ${id} ${q.id}`).toBe(true);
          expect(q.answer, `${slug} ${id} ${q.id}`).toBeGreaterThanOrEqual(0);
          expect(q.answer, `${slug} ${id} ${q.id}`).toBeLessThan(q.options.length);
        }
      }
    }
  });
});

describe('project card', () => {
  const draw = (p, demoLabel) => renderToStaticMarkup(<Project p={p} links={{}} onSave={() => {}} demoLabel={demoLabel} />);

  it('hides the resume lines when a project has none', () => {
    const html = draw(road.steps[8].projects[0], road.steps[8].demoLabel);
    expect(html).not.toContain('resume line');
    expect(html).not.toContain('lp-lines');
    expect(html).toContain('Dashboard or report link');
    expect(html).not.toContain('Live demo link');
  });

  it('keeps the resume lines and the default label when they are there', () => {
    const html = draw({ id: 'x', title: 'X', brief: 'b', weak: 'Made a bot', strong: 'Built a bot used by 40 people' });
    expect(html).toContain('Weak resume line:');
    expect(html).toContain('Strong resume line:');
    expect(html).toContain('Live demo link');
  });
});

// Naresh's rule: practice and interview preparation happen inside Nm7, never on outside platforms.
const BANNED = ['leetcode.com', 'hackerrank.com', 'stratascratch.com', 'sqlbolt.com', 'geeksforgeeks.org', 'interviewbit.com',
  'codechef.com', 'codeforces.com', 'hackerearth.com', 'codesignal.com', 'pramp.com', 'interviewing.io', 'datalemur.com', 'neetcode.io'];

describe('no outside practice or interview-prep sites in learning paths', () => {
  const dir = fileURLToPath(new URL('../../../content/roadmaps/', import.meta.url));
  const files = readdirSync(dir).filter((f) => f.endsWith('.json'));

  it('checks every roadmap file', () => {
    expect(files).toEqual(expect.arrayContaining(['ai-engineer.json', 'data-analyst.json']));
  });

  for (const f of files) {
    it(f, () => {
      const text = readFileSync(dir + f, 'utf8').toLowerCase();
      expect(BANNED.filter((d) => text.includes(d))).toEqual([]);
    });
  }
});
