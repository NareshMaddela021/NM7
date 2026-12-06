// Learning path batch 16: the Forward Deployed Engineer (FDE) roadmap and quiz. The outside-site check and the answer-index check in
// dataAnalyst.test.jsx run over every roadmap and quiz, so they cover this one too.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { ROADMAPS, isReady, roadState, roleById } from '../../../lib/learnPaths';
import { QUIZZES, quizFor } from '../../../lib/stepQuiz';
import { Project } from './Roadmap';

const road = ROADMAPS['forward-deployed-engineer'];
const topics = road.steps.flatMap((s) => s.groups.flatMap((g) => g.topics)).map((t) => t.id);

describe('Forward Deployed Engineer (FDE) roadmap', () => {
  it('loads with 10 steps and 108 unique topics, and is ready', () => {
    expect(road.title).toBe('Forward Deployed Engineer (FDE)');
    expect(road.steps).toHaveLength(10);
    expect(topics).toHaveLength(108);
    expect(new Set(topics).size).toBe(108);
    expect(roadState(road, { done: [] })).toMatchObject({ total: 108, done: 0 });
    const role = roleById('forward-deployed-engineer');
    expect(role.meta).toEqual({ steps: 10, topics: 108, time: '8-10 months' });
    expect(isReady(role)).toBe(true);
  });

  it('has 10 questions in steps 1-8, 5 in step 9, none in step 10, and 2 tasks in steps 1-8', () => {
    let n = 0;
    for (const s of road.steps) {
      const q = quizFor('forward-deployed-engineer', s.id);
      if (s.id === 's10') { expect(q).toBe(null); continue; }
      expect(q.questions.length, s.id).toBe(s.id === 's9' ? 5 : 10);
      expect(q.tasks || [], s.id).toHaveLength(s.id === 's9' ? 0 : 2);
      n += q.questions.length;
    }
    expect(n).toBe(85);
  });

  it('every answer index is valid', () => {
    for (const [id, step] of Object.entries(QUIZZES['forward-deployed-engineer'].steps)) {
      for (const q of step.questions) {
        expect(Number.isInteger(q.answer), `${id} ${q.id}`).toBe(true);
        expect(q.answer, `${id} ${q.id}`).toBeGreaterThanOrEqual(0);
        expect(q.answer, `${id} ${q.id}`).toBeLessThan(q.options.length);
      }
    }
  });

  it('project cards show the step link label and no resume lines', () => {
    const step = road.steps.find((s) => s.projects);
    expect(step.demoLabel).toBe('Live demo or demo video link');
    for (const p of step.projects) {
      const html = renderToStaticMarkup(<Project p={p} links={{}} onSave={() => {}} demoLabel={step.demoLabel} />);
      expect(html).toContain('Live demo or demo video link');
      expect(html).not.toContain('resume line');
    }
  });
});
