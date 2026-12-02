import { readFileSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes } from 'react-router-dom';

vi.mock('../CodeEditor', () => ({ default: () => <div data-testid="pg-editor" /> }));
const { default: NotebookPage } = await import('./NotebookPage');
const { default: SqlLabPage } = await import('../sqllab/SqlLabPage');
const { PAGES } = await import('../Modes');

const html = (el, path) => renderToStaticMarkup(<MemoryRouter initialEntries={[path]}><Routes><Route path="/playground/*" element={el} /></Routes></MemoryRouter>);

describe('/playground/notebook', () => {
  it('shows the starter cells, Run all, Restart, the datasets and .ipynb', () => {
    const out = html(<NotebookPage />, '/playground/notebook');
    expect(out.match(/data-testid="pgl-cell"/g)).toHaveLength(4);
    expect(out).toContain('pd.read_csv(&quot;students.csv&quot;)');
    expect(out).toContain('data-testid="pgl-run-all"');
    expect(out).toContain('data-testid="pgl-restart"');
    expect(out).toContain('students.csv, sales.csv, weather.csv');
    expect(out).toContain('data-testid="pgl-ipynb"');
    expect(out).toContain('href="/playground/notebook"');
  });
  it('the sample datasets are served from nm7.si', () => {
    for (const f of ['students.csv', 'sales.csv', 'weather.csv']) {
      const text = readFileSync(new URL(`../../../../public/engines/datasets/${f}`, import.meta.url), 'utf8');
      expect(text.split('\n').length, f).toBeGreaterThan(100);
    }
  });
});

describe('/playground/sql', () => {
  it('shows the database picker, Explain, the schema explorer and examples', () => {
    const out = html(<SqlLabPage />, '/playground/sql');
    expect(out).toContain('data-testid="pgl-sql-engine"');
    expect(out).toContain('data-testid="pgl-explain"');
    expect(out).toContain('data-testid="pgl-load-schema"');
    expect(out).toContain('ANALYZE');
    expect(out).toContain('data-testid="pg-editor"');
  });
});

describe('the modes', () => {
  it('each mode is its own lazy page', () => {
    expect(Object.keys(PAGES)).toEqual(expect.arrayContaining(['project', 'p', 'notebook', 'sql']));
    const modes = readFileSync(new URL('../Modes.jsx', import.meta.url), 'utf8');
    expect(modes).toMatch(/lazy\(\(\) => import\('\.\/notebook\/NotebookPage'\)\)/);
    expect(modes).toMatch(/lazy\(\(\) => import\('\.\/sqllab\/SqlLabPage'\)\)/);
  });
});
