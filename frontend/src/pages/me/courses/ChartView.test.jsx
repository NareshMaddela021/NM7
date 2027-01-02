// @vitest-environment happy-dom
// A step-through step with code and a graph (lib/gecourse/frames.js step.chart): the frame holds the code, the graph
// and the output; the Stage puts the code on the left and the graph on the right (one .dx-split row, stacked on phones
// by styles/courses.css), the output under them. Bars and lines carry every number, also in words for screen readers.
// A guess step shows the graph only with the reveal. A step without a graph is drawn as before. The checker
// (lib/gecourse/check.js chartProblems) refuses a graph whose numbers do not fit its labels.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { framesOf } from '../../../lib/gecourse/frames';
import { chartProblems } from '../../../lib/gecourse/check';
import { Stage } from './DsaScene';
import { chartLabel } from './ChartView';


globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let host; let root;
const draw = (el) => act(() => { root.render(el); });
beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

const CHART = { kind: 'line', title: 'PSI, month by month', labels: ['Jan', 'Mar', 'Jun', 'Sep'], series: [{ name: 'PSI', values: [0.03, 0.04, 0.56, 1.83] }], line: { name: 'alarm line 0.2', value: 0.2 } };
const STEP = { program: true, prompt: ['psi = [0.03, 0.04, 0.56, 1.83]', 'print(psi)'], newLine: 0, answer: ['[0.03, 0.04, 0.56, 1.83]'], chart: CHART };

describe('code on the left, the graph on the right', () => {
  it('the frame holds the code, the graph and the output, in that order', () => {
    const { frames } = framesOf(STEP);
    expect(frames[0].views.map((v) => v.kind)).toEqual(['console', 'chart', 'console']);
    expect(frames[0].views[1]).toMatchObject({ chart: 'line', name: 'PSI, month by month', labels: ['Jan', 'Mar', 'Jun', 'Sep'] });
  });

  it('the Stage puts the code first and the graph second in one split row, the output below', () => {
    draw(<Stage frame={framesOf(STEP).frames[0]} />);
    const split = host.querySelector('[data-testid="dx-split"]');
    expect(split).not.toBeNull();
    expect([...split.children].map((c) => c.getAttribute('data-testid'))).toEqual(['dx-console', 'dx-chart']);
    expect(split.children[0].textContent).toContain('psi = [0.03, 0.04, 0.56, 1.83]');
    const stage = host.querySelector('[data-testid="dx-stage"]');
    expect(stage.lastElementChild.textContent).toContain('What it prints');
    const svg = split.querySelector('svg');
    expect(svg.querySelectorAll('circle')).toHaveLength(4);
    expect(svg.textContent).toContain('1.83');
    expect(svg.textContent).toContain('alarm line 0.2');
    expect(svg.getAttribute('aria-label')).toBe('PSI, month by month. PSI: Jan 0.03, Mar 0.04, Jun 0.56, Sep 1.83. alarm line 0.2: 0.2');
  });

  it('bars: one bar per label and series, a legend for two series', () => {
    const bars = { kind: 'bars', title: 'Flats in each size box (percent)', labels: ['A', 'B', 'C'], series: [{ name: 'old', values: [20, 30, 50] }, { name: 'new', values: [10, 20, 70] }] };
    draw(<Stage frame={framesOf({ ...STEP, chart: bars }).frames[0]} />);
    expect(host.querySelectorAll('[data-testid="dx-chart"] rect')).toHaveLength(6);
    expect(host.querySelector('.dx-chart-keys').textContent).toBe('oldnew');
    expect(chartLabel({ name: bars.title, ...bars })).toContain('new: A 10, B 20, C 70');
  });

  it('a guess step shows the graph only with the reveal; a step without a graph has no split', () => {
    const g = framesOf({ ...STEP, guess: { question: 'q', options: ['a', 'b'], answer: 0, explain: 'e' } });
    expect(g.frames[0].views.map((v) => v.kind)).toEqual(['console', 'console']);
    expect(g.revealFrames[0].views.map((v) => v.kind)).toEqual(['console', 'chart', 'console']);
    const { chart, ...plain } = STEP; void chart;
    draw(<Stage frame={framesOf(plain).frames[0]} />);
    expect(host.querySelector('[data-testid="dx-split"]')).toBeNull();
    expect(host.querySelectorAll('[data-testid="dx-console"]')).toHaveLength(2);
  });

  it('the CSS: two columns side by side, one column on phones; the course mode gives the split the whole width', () => {
    const css = readFileSync(join(process.cwd(), 'src/styles/courses.css'), 'utf8');
    expect(css).toMatch(/\.dx-split \{ display: grid; grid-template-columns: minmax\(0, 1fr\) minmax\(0, 1fr\);/);
    expect(css).toMatch(/@media \(max-width: 700px\) \{ \.dx-split \{ grid-template-columns: minmax\(0, 1fr\); \} \}/);
    const mode = readFileSync(join(process.cwd(), 'src/pages/me/courses/mode/mode.css'), 'utf8');
    expect(mode).toContain('.dx-through .dx-scene-mode:has(.dx-split):has(> .dx-side:empty) { grid-template-columns: minmax(0, 1fr); }');
  });

  it('the checker: every series has one number per label, a known kind, a short title', () => {
    expect(chartProblems(CHART)).toEqual([]);
    expect(chartProblems({ ...CHART, kind: 'pie' }).join()).toContain('kind');
    expect(chartProblems({ ...CHART, series: [{ name: 'PSI', values: [1, 2] }] }).join()).toContain('one number per label');
    expect(chartProblems({ ...CHART, line: { name: 'x' } }).join()).toContain('line');
    expect(chartProblems({ ...CHART, colour: 'red' }).join()).toContain('unknown key colour');
  });
});
