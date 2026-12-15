// @vitest-environment happy-dom
// The home page's "Ready resumes for freshers" (PR RR): right after the hero and before the live jobs, its words and
// badges, a course search and the course chips, 6 cards that open each ready resume's steps, "See all <n>" with the
// real count, a picture for every ready resume (loaded lazily), the hero's jump button and the For students card line.
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';
import { existsSync, readFileSync } from 'node:fs';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const calls = [];
vi.mock('../../services/http', async (real) => ({ ...(await real()), http: vi.fn(async (url) => { calls.push(url); return {}; }) }));

const { ReadyResumes, jumpToReady } = await import('./NewHome');
const { default: ReadyCards, HOME_CARDS } = await import('./ReadyCards');
const { READY_HOME, SECTIONS } = await import('./content');
const { SAMPLES, FILTERS } = await import('../../lib/readySearch');

let box; let root;
async function mount(el) {
  box = document.createElement('div');
  document.body.appendChild(box);
  root = createRoot(box);
  await act(async () => { root.render(<MemoryRouter>{el}</MemoryRouter>); });
  for (let i = 0; i < 20 && !box.querySelector('[data-testid="nh-ready-body"]'); i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 10)); });
}
afterEach(() => { act(() => root?.unmount()); box?.remove(); root = null; });
const $ = (id) => box.querySelector(`[data-testid="${id}"]`);
const cards = () => [...box.querySelectorAll('[data-testid="nh-ready-cards"] > li > a')];
const type = (v) => act(() => { const el = $('nh-ready-search'); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(el, v); el.dispatchEvent(new Event('input', { bubbles: true })); });
const chip = (label) => act(() => { [...box.querySelectorAll('.nh-rr-chips button')].find((b) => b.textContent === label).click(); });

describe('Ready resumes for freshers on the home page', () => {
  it('renders the kicker, line, badges and 6 cards that each open a ready resume', async () => {
    await mount(<ReadyResumes />);
    const sec = $('nh-ready');
    expect(sec.id).toBe('ready-resumes');
    expect(sec.querySelector('.nh-kicker').textContent).toBe('For freshers');
    expect(sec.querySelector('h2').textContent).toBe('Ready resumes for freshers');
    expect(sec.textContent).toContain('Pick your course, add your name and college, download. Done in about 3 minutes.');
    expect([...sec.querySelectorAll('.nh-rr-badges li')].map((li) => li.textContent)).toEqual(['Free', 'No login needed', 'PDF and Word', 'ATS-friendly']);
    expect(HOME_CARDS).toBe(6);
    expect(cards()).toHaveLength(6);
    cards().forEach((a, i) => {
      const s = SAMPLES[i];
      expect(a.getAttribute('href')).toBe(`/ready-resumes/${s.id}`);
      expect(a.textContent).toContain(`${s.course} · ${s.spec}, Fresher`);
      expect(a.textContent).toContain(s.headline);
      expect(a.textContent).toContain('Free · no login');
      expect(a.textContent).toContain('Use this resume');
      const img = a.querySelector('img');
      expect(img.getAttribute('loading')).toBe('lazy');
      expect(img.getAttribute('src')).toBe(`/home/ready/${s.id}.webp`);
    });
    const all = $('nh-ready-all');
    expect(all.getAttribute('href')).toBe('/ready-resumes');
    expect(all.textContent).toBe(`See all ${SAMPLES.length} ready resumes`);
    expect(SAMPLES.length).toBe(43);
  });

  it('the search matches course, branch, headline and id; the chips are the ready resume groups', async () => {
    await mount(<ReadyCards />);
    expect([...box.querySelectorAll('.nh-rr-chips button')].map((b) => b.textContent)).toEqual(FILTERS.map(([, l]) => l));
    type('ECE');
    expect(cards()[0].getAttribute('href')).toBe('/ready-resumes/btech-ece');
    type('Tally');
    expect(cards()[0].getAttribute('href')).toBe('/ready-resumes/bcom-accounting-finance');
    type('Graphic Design'); // a headline
    expect(cards()[0].getAttribute('href')).toBe('/ready-resumes/bdes');
    type('bsc-maths');
    expect(cards().map((a) => a.getAttribute('href'))).toContain('/ready-resumes/bsc-maths-stats');
    type('');
    chip('Diploma / ITI');
    expect(cards().map((a) => a.getAttribute('href'))).toEqual(['diploma-mech', 'diploma-electrical', 'diploma-civil', 'diploma-computer'].map((id) => `/ready-resumes/${id}`));
    expect(box.querySelector('.nh-rr-chips [aria-pressed="true"]').textContent).toBe('Diploma / ITI');
    type('zzzz');
    expect(cards()).toHaveLength(0);
    expect($('nh-ready-none').textContent).toContain('No ready resume for this course yet');
    expect(calls).toEqual([]); // searching here sends nothing
  });

  it('every ready resume has its picture', () => {
    for (const s of SAMPLES) expect(existsSync(`public/home/ready/${s.id}.webp`), s.id).toBe(true);
  });

  it('sits right after the hero, before the live jobs; the hero button jumps to it', () => {
    const src = readFileSync('src/pages/newhome/NewHome.jsx', 'utf8');
    const parts = src.slice(src.indexOf('const parts = ['));
    expect(parts.indexOf('<ReadyResumes')).toBeGreaterThan(0);
    expect(parts.indexOf('<ReadyResumes')).toBeLessThan(parts.indexOf('...SECTIONS'));
    expect(parts.indexOf('<ReadyResumes')).toBeLessThan(parts.indexOf('<LiveJobs'));
    expect(src).toMatch(/<a href=\{`#\$\{READY_HOME\.id\}`\}[^>]*onClick=\{jumpToReady\}[^>]*>\{READY_HOME\.heroButton\}<\/a>/);
    expect(READY_HOME.heroButton).toBe('Get a ready resume, no login');
  });

  it('the hero button scrolls to the section and puts focus on its heading', async () => {
    await mount(<ReadyResumes />);
    const sec = $('nh-ready');
    sec.scrollIntoView = vi.fn();
    const e = { preventDefault: vi.fn() };
    jumpToReady(e);
    expect(e.preventDefault).toHaveBeenCalled();
    expect(sec.scrollIntoView).toHaveBeenCalled();
    expect(document.activeElement).toBe(sec.querySelector('h2'));
  });

  it('the For students "Free resume builder" card offers a ready resume', () => {
    const card = SECTIONS.find((s) => s.key === 'student').cards.find((c) => c.title === 'Free resume builder');
    expect(card.more).toEqual({ text: 'or start from a ready resume for your course', to: '/ready-resumes' });
  });
});
