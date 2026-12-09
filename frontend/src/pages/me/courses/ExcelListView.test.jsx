// @vitest-environment happy-dom
// nm7 Courses, Excel for data analysts (E2): the drop-down list view (Data validation) drawn under the sheet from a
// recorded snapshot of lesson 7.4: the allowed items, the one being picked, and the stop message for a value that is
// not in the list. The words come from lib/excel/strings.js.
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import ExcelScene from './ExcelScene';
import { XL_STRINGS } from '../../../lib/excel/strings';
import lesson from '../../../content/courses/excel/lessons/excel-7-4.json';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const t = (k, p = {}) => (XL_STRINGS.en[k] || k).replace(/\{(\w+)\}/g, (_, x) => p[x] ?? '');
let host; let root;
beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });
const show = (frame) => act(() => root.render(<ExcelScene lesson={lesson} frame={frame} t={t} />));
const frames = lesson.steps.flatMap((s) => [...s.frames, ...(s.revealFrames || [])]);

describe('the drop-down list view', () => {
  it('lists the allowed items and marks the one being picked', () => {
    show(frames.find((f) => f.views?.some((v) => v.kind === 'list' && v.at !== undefined)));
    const list = host.querySelector('[data-testid="xl-list"]');
    expect(list.textContent).toContain('Drop-down list in B7');
    expect([...list.querySelectorAll('li')].map((li) => li.textContent)).toEqual(['Travel', 'Food', 'Stay', 'Other']);
    expect(list.querySelector('li[data-on]').textContent).toBe('Food');
  });
  it('shows the stop message for a value that is not in the list', () => {
    show(frames.find((f) => f.views?.some((v) => v.bad)));
    expect(host.querySelector('[role="alert"]').textContent).toContain('"Snacks" is not in the list');
  });
  it('is gone once the value is picked', () => {
    const k = frames.findIndex((f) => f.views?.some((v) => v.at !== undefined));
    show(frames[k + 1]);
    expect(host.querySelector('[data-testid="xl-list"]')).toBeNull();
    expect(frames[k + 1].g[6][1]).toBe('Food');
  });
});
