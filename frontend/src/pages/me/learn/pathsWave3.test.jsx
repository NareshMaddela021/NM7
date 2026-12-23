// Learning paths wave 3: 48 roadmaps and quizzes, checked together. The outside-site check and the answer-index check
// in dataAnalyst.test.jsx run over every roadmap and quiz, so they cover these too.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { ROADMAPS, isReady, roadState, roleById } from '../../../lib/learnPaths';
import { QUIZZES, quizFor } from '../../../lib/stepQuiz';
import { Project } from './Roadmap';

const WAVE = [
  '3d-artist-animator', 'academic-counsellor', 'audit-associate', 'banking-associate', 'business-analyst',
  'clinical-research-associate', 'company-secretary-assistant', 'content-creator-youtuber', 'content-writer', 'copywriter',
  'credit-analyst', 'financial-analyst', 'graphic-designer', 'gst-tax-assistant', 'hotel-front-office-executive',
  'hr-executive', 'import-export-executive', 'inside-sales-executive', 'instructional-designer', 'insurance-advisor-underwriter',
  'investment-banking-analyst', 'journalist-reporter', 'legal-associate', 'logistics-executive', 'management-trainee',
  'online-tutor', 'operations-executive', 'payroll-executive', 'performance-marketing', 'pharma-qa-associate',
  'procurement-executive', 'product-designer', 'product-manager', 'project-coordinator', 'retail-store-manager',
  'sales-executive', 'school-teacher', 'seo-specialist', 'social-media-manager', 'supply-chain-analyst',
  'talent-acquisition', 'technical-support-executive', 'technical-writer', 'translator', 'travel-consultant',
  'ui-ux-designer', 'video-editor-motion-designer', 'warehouse-supervisor',
].filter((id) => ROADMAPS[id]);
const RESUME = /\bresume\b|\bcv\b|curriculum vitae/i;

describe.each(WAVE.map((id) => [id]))('%s learning path', (id) => {
  const road = ROADMAPS[id];
  const topics = road.steps.flatMap((s) => s.groups.flatMap((g) => g.topics)).map((t) => t.id);

  it('loads with 10 steps and unique topics, matches its meta and is ready', () => {
    const role = roleById(id);
    expect(road.title).toBe(role.name);
    expect(road.steps).toHaveLength(10);
    expect(new Set(topics).size).toBe(topics.length);
    expect(role.meta).toEqual({ steps: 10, topics: topics.length, time: road.levels.find((l) => l.id === 'fresher').time });
    expect(roadState(road, { done: [] })).toMatchObject({ total: topics.length, done: 0 });
    expect(isReady(role)).toBe(true);
  });

  it('has 10 questions and 2 tasks in steps 1-8, 5 questions in step 9 and none in step 10', () => {
    let n = 0;
    for (const s of road.steps) {
      const q = quizFor(id, s.id);
      if (s.id === 's10') { expect(q).toBe(null); continue; }
      expect(q.questions.length, s.id).toBe(s.id === 's9' ? 5 : 10);
      expect(q.tasks || [], s.id).toHaveLength(s.id === 's9' ? 0 : 2);
      for (const x of q.questions) {
        expect(new Set(x.options).size, `${s.id} ${x.id}`).toBe(4);
        expect(x.answer, `${s.id} ${x.id}`).toBeGreaterThanOrEqual(0);
        expect(x.answer, `${s.id} ${x.id}`).toBeLessThan(4);
        expect(x.why, `${s.id} ${x.id}`).toBeTruthy();
      }
      n += q.questions.length;
    }
    expect(n).toBe(85);
  });

  it('links interview preparation only to Nm7 and has no resume lines', () => {
    const last = road.steps[9];
    expect(last.resources.map((r) => r.url).sort()).toEqual(['/me/interviews', '/me/practice']);
    expect(RESUME.test(JSON.stringify(road)), 'roadmap').toBe(false);
    expect(RESUME.test(JSON.stringify(QUIZZES[id])), 'quiz').toBe(false);
  });

  it('shows 4 project cards with the step link label', () => {
    const step = road.steps.find((s) => s.projects);
    expect(step.projects).toHaveLength(4);
    for (const p of step.projects) {
      const html = renderToStaticMarkup(<Project p={p} links={{}} onSave={() => {}} demoLabel={step.demoLabel} />);
      expect(html).toContain(step.demoLabel);
    }
  });
});
