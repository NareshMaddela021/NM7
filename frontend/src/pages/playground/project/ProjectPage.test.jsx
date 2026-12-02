import { readFileSync, readdirSync, statSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import PGL from '../../../i18n/playground-learn.json';

vi.mock('../CodeEditor', () => ({ default: () => <div data-testid="pg-editor" /> })); // Monaco loads in the browser only
const { default: ProjectPage } = await import('./ProjectPage');

const html = (path = '/playground/project') => renderToStaticMarkup(
  <MemoryRouter initialEntries={[path]}><Routes><Route path="/playground/*" element={<ProjectPage />} /></Routes></MemoryRouter>,
);

describe('/playground/project', () => {
  it('shows the file tree with folders, the editor, tests, ZIP buttons and the modes', () => {
    const out = html();
    expect(out).toContain('data-testid="pgl-tree"');
    expect(out).toContain('lib/');
    expect(out).toContain('main.py');
    expect(out).toContain('data-testid="pg-editor"');
    expect(out).toContain('data-testid="pgl-tests"');
    expect(out).toContain('Says hello');
    expect(out).toContain('data-testid="pgl-download"');
    expect(out).toContain('data-testid="pgl-upload"');
    expect(out).toContain('href="/playground/project"');
    expect(out).toContain('href="/privacy#playground"');
  });
  it('is its own lazy chunk; fflate and Sucrase load only when used; the Easy dashboard does not import it', () => {
    const app = readFileSync(new URL('../../../App.jsx', import.meta.url), 'utf8');
    expect(app).toContain('<Route path="/playground/*" element={<Playground />} />');
    expect(app).not.toMatch(/playground\/project|Modes/); // one route for every mode: the main bundle doesn't grow
    const pg = readFileSync(new URL('../Playground.jsx', import.meta.url), 'utf8');
    expect(pg).toMatch(/lazy\(\(\) => import\('\.\/Modes'\)\)/);
    const modes = readFileSync(new URL('../Modes.jsx', import.meta.url), 'utf8');
    expect(modes).toMatch(/lazy\(\(\) => import\('\.\/project\/ProjectPage'\)\)/);
    const page = readFileSync(new URL('./ProjectPage.jsx', import.meta.url), 'utf8');
    expect(page).toMatch(/import\('\.\.\/\.\.\/\.\.\/lib\/playground\/project\/zip'\)/);
    expect(page).toMatch(/import\('sucrase'\)/);
    expect(page).not.toMatch(/from 'fflate'|from 'sucrase'/);
    const share = readFileSync(new URL('../../me/MeShare.jsx', import.meta.url), 'utf8');
    expect(share).toMatch(/lazy\(\(\) => import\('\.\.\/playground\/project\/ProfileProjects'\)\)/);
  });
  it('hidden tests are only ever checked on the server, never sent to the browser', () => {
    const page = readFileSync(new URL('./ProjectPage.jsx', import.meta.url), 'utf8');
    expect(page).toMatch(/api\.checkHidden\(\{ project: source/);
  });
});

describe('strings (src/i18n/playground-learn.json)', () => {
  it('Telugu and Hindi have every English string, with the same {values}', () => {
    const vars = (s) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();
    for (const l of ['te', 'hi']) {
      expect(Object.keys(PGL[l]).sort()).toEqual(Object.keys(PGL.en).sort());
      for (const k of Object.keys(PGL.en)) expect(vars(PGL[l][k]), `${l} ${k}`).toEqual(vars(PGL.en[k]));
    }
  });
  it('every pgl key used in the playground pages is there', () => {
    const root = new URL('..', import.meta.url).pathname;
    const walk = (d) => readdirSync(d).flatMap((f) => (statSync(`${d}/${f}`).isDirectory() ? walk(`${d}/${f}`) : f.endsWith('.jsx') ? [`${d}/${f}`] : []));
    const used = new Set();
    for (const f of walk(root)) for (const m of readFileSync(f, 'utf8').matchAll(/'(pgl\.[A-Za-z0-9.]+)'/g)) used.add(m[1]);
    for (const k of used) expect(PGL.en, k).toHaveProperty([k]);
  });
});
