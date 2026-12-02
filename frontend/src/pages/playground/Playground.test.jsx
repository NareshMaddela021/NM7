import { readFileSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import PG from '../../i18n/playground.json';
import { LANGUAGES, TEMPLATES, editorLanguage, starter } from '../../lib/playground/templates';
import { Privacy } from '../legal/Legal';

vi.mock('./CodeEditor', () => ({ default: () => <div data-testid="pg-editor" /> })); // Monaco loads in the browser only
const { default: Playground } = await import('./Playground');

const html = (path = '/playground') => renderToStaticMarkup(
  <MemoryRouter initialEntries={[path]}><Routes><Route path="/playground" element={<Playground />} /><Route path="/playground/s/:token" element={<Playground />} /></Routes></MemoryRouter>,
);

describe('/playground', () => {
  it('shows the language picker, Run, the editor and the preview for the web starter', () => {
    const out = html();
    expect(out).toContain('Code playground');
    for (const l of LANGUAGES) expect(out).toContain(`value="${l.id}"`);
    expect(out).toContain('data-testid="pg-run"');
    expect(out).toContain('data-testid="pg-editor"');
    expect(out).toContain('index.html');
    expect(out).toContain('href="/privacy"');
  });
  it('every language has a starter with an editor language, and the files the engines read', () => {
    for (const l of LANGUAGES) expect(TEMPLATES[l.id]?.length, l.id).toBeGreaterThan(0);
    expect(TEMPLATES.web.map((f) => f.name)).toEqual(['index.html', 'style.css', 'script.js']);
    expect(TEMPLATES.react[0].name).toBe('App.jsx');
    expect(editorLanguage('main.ts')).toBe('typescript');
    expect(editorLanguage('App.jsx')).toBe('javascript');
    const a = starter('web');
    a[0].text = 'changed';
    expect(TEMPLATES.web[0].text).not.toBe('changed'); // Reset always gets the original back
  });
  it('the page is its own chunk: App.jsx loads it lazily and nothing in the main code imports it', () => {
    const app = readFileSync(new URL('../../App.jsx', import.meta.url), 'utf8');
    expect(app).toMatch(/lazy\(\(\) => import\('\.\/pages\/playground\/Entry'\)\)/); // Entry.jsx routes /playground/* (STEP D)
    expect(readFileSync(new URL('./Entry.jsx', import.meta.url), 'utf8')).toMatch(/lazy\(\(\) => import\('\.\/Playground'\)\)/);
    const editor = readFileSync(new URL('./CodeEditor.jsx', import.meta.url), 'utf8');
    expect(editor).toMatch(/import\('\.\/monaco'\)/); // Monaco only when the editor mounts
    expect(editor).not.toMatch(/from 'monaco-editor/);
  });
});

describe('strings (src/i18n/playground.json)', () => {
  it('Telugu and Hindi have every English string, with the same {values}', () => {
    const vars = (s) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();
    for (const l of ['te', 'hi']) {
      expect(Object.keys(PG[l]).sort()).toEqual(Object.keys(PG.en).sort());
      for (const k of Object.keys(PG.en)) expect(vars(PG[l][k]), `${l} ${k}`).toEqual(vars(PG.en[k]));
    }
  });
});

describe('privacy policy', () => {
  it('says how playground code is kept and shared', () => {
    const out = renderToStaticMarkup(<MemoryRouter><Privacy /></MemoryRouter>);
    expect(out).toContain('id="playground"');
    expect(out).toContain('Save my code in the playground');
    expect(out).toMatch(/read-only link/);
    expect(out).toContain('Code saved in the playground: 1 year after you last change it');
  });
});
