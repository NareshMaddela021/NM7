// The courses part of the size budget (simple-budget.mjs, run in CI after the build): the lesson page must not carry
// the Excel files, the .xlsx writer or the coding problems; the Excel sheet drawing must not carry the .xlsx writer.
// The budgets themselves are checked on the real build (npm run build && npm run budget).
import { readFileSync, statSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { COURSE_PAGE_BUDGET, EXCEL_BUDGET, LESSON_BUDGET, MARKERS, leaks } from './simple-budget.mjs';

// The source files a file imports statically (import ... from './x'), followed through the src tree; dynamic import()
// and import.meta.glob are what load later, so they are not followed.
const src = resolve(import.meta.dirname, '../src');
const fileOf = (from, spec) => {
  const base = resolve(dirname(from), spec);
  return ['', '.js', '.jsx', '/index.js', '/index.jsx'].map((x) => base + x).find((f) => statSync(f, { throwIfNoEntry: false })?.isFile()) || null;
};
function staticGraph(start) {
  const seen = new Set();
  const todo = [start];
  while (todo.length) {
    const f = todo.pop();
    if (seen.has(f) || !/\.(js|jsx)$/.test(f)) continue;
    seen.add(f);
    const text = readFileSync(f, 'utf8');
    for (const m of text.matchAll(/^\s*(?:import|export)\s[^;]*?from\s*['"](\.[^'"]+)['"]/gm)) { const g = fileOf(f, m[1]); if (g) todo.push(g); }
    for (const m of text.matchAll(/^\s*import\s*['"](\.[^'"]+\.(?:js|jsx))['"]/gm)) { const g = fileOf(f, m[1]); if (g) todo.push(g); }
  }
  return [...seen].map((f) => f.slice(src.length + 1));
}

describe('the lesson page source', () => {
  const graph = staticGraph(resolve(src, 'pages/me/courses/LessonPage.jsx'));
  it('follows its imports (sanity)', () => {
    expect(graph).toContain('lib/excel/play.js'); // the tiny Excel player stays: it only reads the recorded snapshots
    expect(graph).toContain('pages/me/courses/LessonSide.jsx');
  });
  it('loads each course\'s own scene, Try it, Practise and player only for that course (import(), not import)', () => {
    const own = ['pages/me/courses/DsaScene.jsx', 'pages/me/courses/WebScene.jsx', 'pages/me/courses/apt/AptScene.jsx', 'pages/me/courses/AiScene.jsx',
      'pages/me/courses/TryIt.jsx', 'pages/me/courses/CodeTryIt.jsx', 'pages/me/courses/WebTryIt.jsx', 'pages/me/courses/apt/AptTryIt.jsx', 'pages/me/courses/AiTryIt.jsx',
      'pages/me/courses/Practise.jsx', 'lib/lessons/dsa/play.js', 'lib/lessons/web/play.js', 'lib/lessons/apt/index.js', 'lib/lessons/ai/play.js', 'lib/aptitude/index.js',
      'pages/me/courses/git/GitScene.jsx', 'pages/me/courses/git/GitParts.jsx', 'pages/me/courses/git/GitTryIt.jsx', 'pages/me/courses/git/GitTerminal.jsx', 'pages/me/courses/git/HubPanel.jsx',
      'lib/lessons/git/play.js', 'lib/lessons/git/model.js', 'lib/lessons/git/hub.js', 'lib/lessons/git/tasks.js'];
    expect(graph.filter((f) => own.includes(f))).toEqual([]);
  });
  it('loads the Excel sheet, live sheet, engine and .xlsx writer only for Excel lessons (import(), not import)', () => {
    const heavy = ['pages/me/courses/ExcelScene.jsx', 'pages/me/courses/ExcelTryIt.jsx', 'pages/me/courses/LiveSheet.jsx', 'pages/me/courses/ExcelGrid.jsx', 'pages/me/courses/excelViews.js',
      'lib/excel/formula.js', 'lib/excel/functions.js', 'lib/excel/sheet.js', 'lib/excel/recorder.js', 'lib/excel/xlsx.js', 'lib/excel/evaluate.js', 'lib/excel/judge.js'];
    expect(graph.filter((f) => heavy.includes(f))).toEqual([]);
  });
  it('never imports the coding problems (lib/coding.js, several MB)', () => {
    expect(graph).not.toContain('lib/coding.js');
  });
});

// The course pages: a course's page, the Courses list (its cards show each course's progress) and what they share must
// never import the coding problems or the Excel files; the SQL course page once waited about 16 s for them.
describe('the course pages source', () => {
  for (const page of ['pages/me/courses/CoursePage.jsx', 'pages/me/courses/CoursesHome.jsx']) {
    const graph = staticGraph(resolve(src, page));
    it(`${page} follows its imports (sanity)`, () => { expect(graph).toContain('lib/lessons/index.js'); });
    it(`${page} never imports the coding problems or the Excel engine`, () => {
      expect(graph).not.toContain('lib/coding.js');
      expect(graph.filter((f) => /^lib\/excel\/(formula|functions|sheet|xlsx|evaluate)\.js$/.test(f))).toEqual([]);
    });
  }
});

const fake = (files) => [Object.keys(files), (f) => files[f]];

describe('the lesson page leak check', () => {
  it('passes a lesson page without Excel or coding files', () => {
    const [files, read] = fake({ 'LessonPage-AbCd1234.js': 'const a="cx-h1";', 'strings-Zz9_x-12.js': 'VLOOKUP finds a value' });
    expect(leaks(files, read, ['excel', 'coding'])).toEqual([]);
  });

  it('names an Excel or coding file pulled in by name', () => {
    const [files, read] = fake({ 'LiveSheet-CtfmprZT.js': '', 'coding-DOTDtRNu.js': '', 'coding-decoding-BQA9vYSR.js': '' });
    expect(leaks(files, read, ['excel', 'coding'])).toEqual(['LiveSheet-CtfmprZT.js (an Excel file)', 'coding-DOTDtRNu.js (the coding problems)']);
  });

  it('finds the engine, the writer, the drawing or the problems merged into another file', () => {
    const [files, read] = fake({ 'index-N8kjNPET.js': Object.values(MARKERS).join(' ') });
    expect(leaks(files, read, ['excel', 'coding'])).toEqual(Object.keys(MARKERS).map((w) => `index-N8kjNPET.js holds ${w}`));
  });

  it('lets the sheet drawing hold the formula parser (it colours references) but not the .xlsx writer', () => {
    const [files, read] = fake({ 'ExcelScene-CUUaYXWM.js': `${MARKERS['the Excel formula engine']} ${MARKERS['the Excel sheet drawing']}`, 'sheet-CwAQuDOz.js': MARKERS['the .xlsx writer'] });
    expect(leaks(files, read, ['xlsx', 'coding'])).toEqual(['sheet-CwAQuDOz.js holds the .xlsx writer']);
  });

  it('keeps budgets a little above what was measured', () => {
    expect(LESSON_BUDGET).toBe(103 * 1024);
    expect(EXCEL_BUDGET).toBe(23 * 1024);
    expect(COURSE_PAGE_BUDGET).toBe(109 * 1024);
  });
});
