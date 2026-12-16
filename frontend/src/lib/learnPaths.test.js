import { describe, expect, it } from 'vitest';
import { DEGREES, INDUSTRIES, ROADMAPS, ROLES, TRENDING_NOW, continueLearning, degreeFrom, jobsFor, recommend, roadState, searchRoles, stepState } from './learnPaths';

const ids = (q, o) => searchRoles(q, o).map((r) => r.id);
const road = ROADMAPS['ai-engineer'];
const allTopics = road.steps.flatMap((s) => (s.clouds ? s.clouds.aws.topics : s.groups.flatMap((g) => g.topics))).map((t) => t.id);

describe('learning paths search', () => {
  it('matches names, keywords and industries, word starts and one typo', () => {
    expect(ids('mechnical')).toContain('mechanical-design-engineer');
    expect(ids('tally').slice(0, 2).sort()).toEqual(['accountant', 'gst-tax-assistant']);
    expect(ids('b.com')[0]).toBe('accountant');
    expect(ids('Accountant')[0]).toBe('accountant');
    expect(ids('pyth')).toContain('ai-engineer');
    expect(ids('data an')[0]).toBe('data-analyst');
    expect(ids('zzzz')).toEqual([]);
  });
  it('filters by level and industry', () => {
    expect(ids('', { industry: 'design' })).toEqual(['ui-ux-designer', 'graphic-designer', 'video-editor-motion-designer', 'product-designer', '3d-artist-animator']);
    expect(ids('', { level: 'fresher' })).not.toContain('data-scientist');
  });
  it('has every listed role, ready exactly when its roadmap exists', () => {
    expect(ROLES).toHaveLength(101);
    expect(new Set(ROLES.map((r) => r.id)).size).toBe(101);
    expect(INDUSTRIES).toHaveLength(15);
    ROLES.forEach((r) => { expect(INDUSTRIES.some((i) => i.id === r.industry)).toBe(true); expect(r.line).toBeTruthy(); expect(r.keywords.length).toBeGreaterThan(0); });
    // a role is ready exactly when its roadmap is in the app (each wave of paths adds more)
    expect(ROLES.filter((r) => r.ready).map((r) => r.id).sort()).toEqual(Object.keys(ROADMAPS).sort());
  });
});

describe('degree map', () => {
  it('reads a Job Profile degree and branch', () => {
    expect(degreeFrom('B.Tech', 'Electronics and Communication Engineering')).toEqual({ degree: 'btech', branch: 'ece' });
    expect(degreeFrom('B.Com', 'Accounting & Finance')).toEqual({ degree: 'bcom', branch: 'af' });
    expect(degreeFrom('BCA', '')).toEqual({ degree: 'bca', branch: 'general' });
  });
  it('gives core jobs and roles to switch to', () => {
    const ece = jobsFor('btech', 'ece');
    expect(ece.core.map((r) => r.id)).toEqual(['embedded-engineer', 'vlsi-engineer', 'telecom-engineer', 'iot-engineer', 'network-engineer']);
    expect(ece.tech).toBe(true);
    expect(jobsFor('bba', 'hr').tech).toBe(false);
    DEGREES.forEach((d) => d.branches.forEach((b) => expect(jobsFor(d.id, b.id).core.length).toBe(b.core.length)));
  });
  it('recommends 3 roles from the degree when no role is wanted', () => {
    const r = recommend({ edu: [{ degree: 'B.Tech', field: 'ECE' }] });
    expect(r.roles.map((x) => x.id)).toEqual(['embedded-engineer', 'vlsi-engineer', 'telecom-engineer']);
    expect(r.degreeLabel).toBe('B.Tech ECE');
    expect(r.roleLabel).toBe('');
    expect(recommend(null).roles).toEqual([]);
  });
  it('PR D1: suggestions match the role the person wants, not other roles of the degree', () => {
    const r = recommend({ edu: [{ degree: 'B.Tech', field: 'ECE' }] }, 'AI Engineer');
    expect(r.roles[0].id).toBe('ai-engineer');
    expect(r.roles.map((x) => x.id)).not.toContain('embedded-engineer');
    expect(r.roles.map((x) => x.id)).not.toContain('vlsi-engineer');
    r.roles.forEach((x) => expect(searchRoles('AI Engineer')).toContain(x));
    expect(r.roleLabel).toBe('AI Engineer');
    // no target role set: the Job Profile headline's role counts
    const h = recommend({ edu: [{ degree: 'B.Com', field: '' }], personal: { headline: 'Data Analyst · SQL, Excel' } });
    expect(h.roles[0].id).toBe('data-analyst');
    expect(h.roleLabel).toBe('Data Analyst');
    // a role that matches nothing here: the degree's roles
    expect(recommend({ edu: [{ degree: 'B.Tech', field: 'ECE' }] }, 'Zzzq Wxyv').roles[0].id).toBe('embedded-engineer');
  });
});

describe('AI Engineer roadmap progress', () => {
  it('has 10 steps and 82 topics with unique ids', () => {
    expect(road.steps).toHaveLength(10);
    expect(allTopics).toHaveLength(82);
    expect(new Set(allTopics).size).toBe(82);
  });
  it('counts ticks, known steps, the chosen cloud and projects with both links', () => {
    const p = { level: 'fresher', done: ['s1-oop', 's1-logging'], known: [], unknown: [], cloud: '', projects: {} };
    expect(stepState(road, road.steps[0], p)).toMatchObject({ total: 12, done: 2, pct: 17 });
    expect(roadState(road, p)).toMatchObject({ total: 82, done: 2, pct: 2 });
    expect(stepState(road, road.steps[1], { ...p, known: ['s2'] }).done).toBe(10);
    const azure = { ...p, cloud: 'azure', done: ['s7-aws-s3', 's7-azure-functions'] };
    expect(stepState(road, road.steps[6], azure).done).toBe(1);
    const proj = { ...p, projects: { 's9-rag-app': { github: 'https://github.com/a/b', demo: '' }, 's9-deployed-app': { github: 'https://x.io', demo: 'https://y.io' } } };
    expect(stepState(road, road.steps[8], proj).done).toBe(1);
  });
  it('levels: 3+ years marks steps 1-2 known unless undone; 0-3 shows step 1 as a quick check', () => {
    const senior = { level: 'senior', done: [], known: [], unknown: [], cloud: '', projects: {} };
    expect(roadState(road, senior).done).toBe(22);
    expect(roadState(road, { ...senior, unknown: ['s2'] }).done).toBe(12);
    expect(stepState(road, road.steps[0], { ...senior, level: 'mid' }).quick).toBe(true);
  });
  it('gives badges at 25, 50, 75 and 100%', () => {
    const every = { level: 'fresher', done: allTopics, known: [], unknown: [], cloud: '', projects: Object.fromEntries(road.steps[8].projects.map((x) => [x.id, { github: 'https://g.io', demo: 'https://d.io' }])) };
    expect(roadState(road, every)).toMatchObject({ pct: 100, badge: 'Path complete', next: null });
    expect(roadState(road, { ...every, done: allTopics.slice(0, 42), projects: {} }).badge).toBe('Halfway there');
  });
});

describe('roles 101', () => {
  it('every role is in at least one degree / branch, and every branch names real roles', () => {
    const inMap = new Set(DEGREES.flatMap((d) => d.branches.flatMap((b) => [...b.core, ...b.switch])));
    expect(ROLES.filter((r) => !inMap.has(r.id)).map((r) => r.id)).toEqual([]);
    const ids = new Set(ROLES.map((r) => r.id));
    expect([...inMap].filter((id) => !ids.has(id))).toEqual([]);
  });
  it('the Trending now row and the Trending tags', () => {
    expect(TRENDING_NOW.map((r) => r.id)).toEqual(['forward-deployed-engineer', 'ai-engineer', 'prompt-engineer', 'data-engineer', 'ev-engineer', 'soc-analyst']);
    expect(ROLES.filter((r) => r.trending).map((r) => r.id).sort()).toEqual(['ai-engineer', 'cyber-security-analyst', 'data-engineer', 'ev-engineer', 'forward-deployed-engineer', 'prompt-engineer', 'soc-analyst']);
  });
  it('finds the new roles by their keywords', () => {
    expect(ids('sap fico')[0]).toBe('sap-consultant');
    expect(ids('power bi')[0]).toBe('power-bi-developer');
    expect(ids('flutter')[0]).toBe('flutter-react-native-developer');
    expect(ids('forward deployed solutions engineer')[0]).toBe('forward-deployed-engineer');
    expect(ids('fde')[0]).toBe('forward-deployed-engineer');
  });
  it('reads the new degrees', () => {
    expect(degreeFrom('B.A', 'English')).toEqual({ degree: 'ba', branch: 'english' });
    expect(degreeFrom('LLB', '')).toEqual({ degree: 'llb', branch: 'law' });
    expect(degreeFrom('B.Ed', '')).toEqual({ degree: 'bed', branch: 'education' });
    expect(degreeFrom('Diploma', 'Computer Engineering')).toEqual({ degree: 'diploma', branch: 'computer' });
  });
});

describe('continue learning', () => {
  it('only 2.0 roadmaps with at least one ticked topic; other progress is kept but not shown', () => {
    const first = 's1-oop';
    const progress = [
      { slug: 'ai-engineer', done: [], projects: {} },
      { slug: 'data-analyst', done: ['x'], projects: {} },
    ];
    expect(continueLearning(progress)).toEqual([]);
    expect(continueLearning(undefined)).toEqual([]);
    const one = continueLearning([{ ...progress[0], done: [first] }, progress[1]]);
    expect(one.map((s) => s.key)).toEqual(['ai-engineer']);
    expect(one[0]).toMatchObject({ to: '/me/learn/ai-engineer', done: 1 });
    expect(one[0].pct).toBeGreaterThan(0);
  });
});
