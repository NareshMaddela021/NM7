// @vitest-environment happy-dom
// /ready-resumes/:id: the browser title and robots tag are the course's own (not "Page not found"), signed in or not,
// and the address is served by the app (a 200 page), so search engines never see a found page titled "not found".
import { describe, expect, it } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { readFileSync } from 'node:fs';
import { metaFor, usePageMeta } from '../../lib/meta';
import { SAMPLES, sampleById } from '../../lib/readyResumes';
import { readyMeta } from './ReadyResumes';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

function Probe({ s }) {
  usePageMeta(readyMeta(s));
  return null;
}
function show(path, s) {
  window.history.pushState({}, '', path);
  const box = document.createElement('div');
  document.body.appendChild(box);
  const root = createRoot(box);
  act(() => root.render(<Probe s={s} />));
  return () => { act(() => root.unmount()); box.remove(); };
}
const robots = () => document.head.querySelector('meta[name="robots"]')?.getAttribute('content');

describe('ready resume page title', () => {
  it('names the course in the tab title and lets search engines index it', () => {
    const done = show('/ready-resumes/btech-ece', sampleById('btech-ece'));
    expect(document.title).toBe('B.Tech ECE fresher resume · Nm7');
    expect(robots()).toBe('index, follow');
    done();
  });
  it('leaves out General / Any in the name', () => {
    expect(readyMeta(sampleById('bcom-general')).title).toBe('B.Com fresher resume');
    expect(readyMeta(sampleById('any-degree')).title).toBe('Any degree fresher resume');
  });
  it('every ready resume has its own title and description', () => {
    for (const s of SAMPLES) {
      const m = readyMeta(s);
      expect(m.title).toMatch(/fresher resume$/);
      expect(m.noindex).toBeFalsy();
      expect(m.description.length).toBeGreaterThan(40);
    }
  });
  it('the route table no longer calls a ready resume address "Page not found"', () => {
    const m = metaFor('/ready-resumes/btech-ece');
    expect(m.title).not.toBe('Page not found');
    expect(m.noindex).toBe(false);
  });
  it('an unknown ready resume is a real not-found page that is not indexed', () => {
    const done = show('/ready-resumes/no-such-course', sampleById('no-such-course'));
    expect(document.title).toBe('Page not found · Nm7');
    expect(robots()).toBe('noindex, nofollow');
    done();
  });
  it('the address is served by the app on Vercel (status 200, not a missing file)', () => {
    const v = JSON.parse(readFileSync(`${process.cwd()}/vercel.json`, 'utf8'));
    expect(v.rewrites).toContainEqual({ source: '/ready-resumes/:id', destination: '/app-shell.html' });
  });
});
