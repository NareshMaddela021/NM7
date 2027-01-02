// nm7 Courses: no cheat sheet gives away the answer to a coding question (practice or assignment) of its own lesson.
// The rule is in cheatSheetLeak.js. A failure names the course, the lesson and question students see, and the line.
// To fix one, rewrite the cheat sheet example (other names, another list or task that teaches the same idea); never
// change the question.
import { describe, expect, it } from 'vitest';
import { checklistLeaks, codeKey, codeLeaks, equationLeaks, isHeader, sheetLeaks, sqlClauses, sqlLeaks, sqlStatements } from './cheatSheetLeak';
import { submitSheet } from '../excelcourse/judge';
import { equationsIn, normalEquation, questionEquations } from '../aptitudecourse/quad';
import { aptLeaks } from '../aptitudecourse/leak';
import { scorePrompt } from '../promptChallenges/scoring';
import DSA_ORDER from '../../content/dsacourse/order.json';
import SQL_ORDER from '../../content/sqlcourse/order.json';
import PY_ORDER from '../../content/pycourse/order.json';
import JS_ORDER from '../../content/jscourse/order.json';
import DA_ORDER from '../../content/dacourse/order.json';
import PB_ORDER from '../../content/pbcourse/order.json';
import EXCEL_ORDER from '../../content/excelcourse/order.json';
import APT_ORDER from '../../content/aptitudecourse/order.json';
import ML_ORDER from '../../content/mlcourse/order.json';
import DL_ORDER from '../../content/dlcourse/order.json';
import NL_ORDER from '../../content/nlcourse/order.json';
import MLOPS_ORDER from '../../content/mlopscourse/order.json';

const DSA_EXTRAS = import.meta.glob('../../content/courses/dsa/extras/*.json', { eager: true, import: 'default' });
const SQL_EXTRAS = import.meta.glob('../../content/courses/sql/extras/*.json', { eager: true, import: 'default' });
const DSA_LESSONS = import.meta.glob('../../content/dsacourse/lessons/*.json', { eager: true, import: 'default' });
const PY_EXTRAS = import.meta.glob('../../content/courses/py/extras/*.json', { eager: true, import: 'default' });
const PY_LESSONS = import.meta.glob('../../content/pycourse/lessons/*.json', { eager: true, import: 'default' });
const JS_EXTRAS = import.meta.glob('../../content/courses/js/extras/*.json', { eager: true, import: 'default' });
const JS_LESSONS = import.meta.glob('../../content/jscourse/lessons/*.json', { eager: true, import: 'default' });
const DA_EXTRAS = import.meta.glob('../../content/courses/da/extras/*.json', { eager: true, import: 'default' });
const DA_LESSONS = import.meta.glob('../../content/dacourse/lessons/*.json', { eager: true, import: 'default' });
const SQL_LESSONS = import.meta.glob('../../content/sqlcourse/questions/*.json', { eager: true, import: 'default' });
const PB_EXTRAS = import.meta.glob('../../content/courses/pb/extras/*.json', { eager: true, import: 'default' });
const PB_LESSONS = import.meta.glob('../../content/pbcourse/lessons/*.json', { eager: true, import: 'default' });
const EXCEL_EXTRAS = import.meta.glob('../../content/courses/excel/extras/*.json', { eager: true, import: 'default' });
const EXCEL_LESSONS = import.meta.glob('../../content/excelcourse/lessons/*.json', { eager: true, import: 'default' });
const APT_EXTRAS = import.meta.glob('../../content/courses/aptitude/extras/*.json', { eager: true, import: 'default' });
const APT_LESSONS = import.meta.glob('../../content/aptitudecourse/lessons/*.json', { eager: true, import: 'default' });
const ML_EXTRAS = import.meta.glob('../../content/courses/ml/extras/*.json', { eager: true, import: 'default' });
const ML_LESSONS = import.meta.glob('../../content/mlcourse/lessons/*.json', { eager: true, import: 'default' });
const DL_EXTRAS = import.meta.glob('../../content/courses/dl/extras/*.json', { eager: true, import: 'default' });
const DL_LESSONS = import.meta.glob('../../content/dlcourse/lessons/*.json', { eager: true, import: 'default' });
const NL_EXTRAS = import.meta.glob('../../content/courses/nl/extras/*.json', { eager: true, import: 'default' });
const NL_LESSONS = import.meta.glob('../../content/nlcourse/lessons/*.json', { eager: true, import: 'default' });
const MLOPS_EXTRAS = import.meta.glob('../../content/courses/mlops/extras/*.json', { eager: true, import: 'default' });
const MLOPS_LESSONS = import.meta.glob('../../content/mlopscourse/lessons/*.json', { eager: true, import: 'default' });
const APT_RULE = { equationsIn, equationsOf: (q) => questionEquations(q.solve), normal: normalEquation };

const idOf = (path) => path.match(/([^/]+)\.json$/)[1];
const byId = (files) => Object.fromEntries(Object.entries(files).map(([p, x]) => [idOf(p), x]));
const displayOf = (order) => Object.fromEntries(order.chapters.flatMap((c) => c.lessons.map((l) => [l.id, l.display])));

const COURSES = [
  { course: 'dsa', extras: byId(DSA_EXTRAS), lessons: byId(DSA_LESSONS), display: displayOf(DSA_ORDER), engine: 'code' },
  { course: 'py', extras: byId(PY_EXTRAS), lessons: byId(PY_LESSONS), display: displayOf(PY_ORDER), engine: 'code' },
  // the JavaScript course: its cheat sheets' code is JavaScript (no langs), its solutions solution.javascript
  { course: 'js', extras: byId(JS_EXTRAS), lessons: byId(JS_LESSONS), display: displayOf(JS_ORDER), engine: 'code', codeLang: 'javascript', least: 0 },
  // the Data analysis course: Python with pandas (lib/dacourse/solutions.test.js also runs every example against every problem)
  { course: 'da', extras: byId(DA_EXTRAS), lessons: byId(DA_LESSONS), display: displayOf(DA_ORDER), engine: 'code', least: 1 },
  // the Machine learning course: Python with numpy, pandas and scikit-learn (lib/mlcourse/solutions.test.js also runs
  // every example against every problem); the course grows from its sample lesson 3.3
  { course: 'ml', extras: byId(ML_EXTRAS), lessons: byId(ML_LESSONS), display: displayOf(ML_ORDER), engine: 'code', least: 1 },
  // the Deep learning course: Python with numpy (lib/dlcourse/solutions.test.js also runs every example against every
  // problem); the course grows from its sample lesson 13.2
  { course: 'dl', extras: byId(DL_EXTRAS), lessons: byId(DL_LESSONS), display: displayOf(DL_ORDER), engine: 'code', least: 1 },
  // the NLP course: plain Python (lib/nlcourse/solutions.test.js also runs every example against every problem); the
  // course grows from its sample lesson 2.2
  { course: 'nl', extras: byId(NL_EXTRAS), lessons: byId(NL_LESSONS), display: displayOf(NL_ORDER), engine: 'code', least: 1 },
  // the MLOps course: plain Python, numpy and pandas (lib/mlopscourse/solutions.test.js also runs every example against
  // every problem); the course grows from its sample lesson 7.3
  { course: 'mlops', extras: byId(MLOPS_EXTRAS), lessons: byId(MLOPS_LESSONS), display: displayOf(MLOPS_ORDER), engine: 'code', least: 1 },
  { course: 'sql', extras: byId(SQL_EXTRAS), lessons: byId(SQL_LESSONS), display: displayOf(SQL_ORDER), engine: 'sql' },
  // the Power BI course: nothing runs (DAX measures and written answers are scored by a checklist), so a task leaks
  // when a cheat sheet example as it is would pass it; the course grows from its sample lesson 3.3
  { course: 'pb', extras: byId(PB_EXTRAS), lessons: byId(PB_LESSONS), display: displayOf(PB_ORDER), engine: 'checklist', least: 1 },
  // the Excel course: every task is a formula judged on nm7's own sheet with hidden checks, so a task leaks when a
  // cheat sheet example typed into its cell would pass it; the course grows from its sample lesson 6.4
  { course: 'excel', extras: byId(EXCEL_EXTRAS), lessons: byId(EXCEL_LESSONS), display: displayOf(EXCEL_ORDER), engine: 'sheet', least: 1 },
  // the Aptitude course (PR APT-L): no equation on a cheat sheet is one its lesson's questions ask to solve, and (part 2,
  // lib/aptitudecourse/leak.js) no cheat sheet entry holds a question's numbers with its answer, or an English
  // question's sentence; the course grows from its sample lesson 3.2
  { course: 'aptitude', extras: byId(APT_EXTRAS), lessons: byId(APT_LESSONS), display: displayOf(APT_ORDER), engine: 'equation', least: 1 },
];

const report = ({ course, display }, id, leaks) => leaks.map((x) => `${course} lesson ${display[id] || id} (${id}): `
  + `the cheat sheet gives away ${x.question} "${x.title}" (${x.kind}): ${x.where ? `${x.where}: ` : ''}${x.line.replace(/\n/g, ' ')}`
  + `${x.why ? ` (${x.why})` : ''}`);

describe('cheat sheet leak rule', () => {
  it('cleans code lines lightly', () => {
    expect(codeKey('    return a[len(a) - 1]')).toBe(codeKey('return a[len(a)-1];'));
    expect(codeKey('lastItem(a)')).toBe(codeKey('last_item(a)'));
    expect(codeKey('x = 1  # one')).toBe('x=1');
    expect(codeKey('# just a comment')).toBe('');
  });
  it('knows headers and braces', () => {
    for (const h of ['def last_item(a):', 'function lastItem(a) {', 'public long lastItem(long[] a) {', 'long long f(vector<long long> a) {', '};', '}'])
      expect(isHeader(h), h).toBe(true);
    for (const l of ['return a[len(a) - 1]', 'if (a[i] > best) {', 'for (int i = 0; i < n; i++) {'])
      expect(isHeader(l), l).toBe(false);
  });
  it('flags the DSA 2.3 example: the cheat sheet shows the fix of the warm-up "The last mark"', () => {
    const q = { display: '2.3.1', title: 'The last mark', kind: 'practice',
      starter: { python: 'def last_item(a):\n    return a[0]\n', javascript: 'function lastItem(a) {\n  return a[0];\n}\n' },
      solution: { python: 'def last_item(a):\n    return a[len(a) - 1]\n', javascript: 'function lastItem(a) {\n  return a[a.length - 1];\n}\n' } };
    const leak = { syntax: [{ code: 'def last_item(a):\n    return a[len(a) - 1]', langs: { javascript: 'function lastItem(a) {\n  return a[a.length - 1];\n}' } }] };
    expect(codeLeaks(leak, [q])).toEqual([expect.objectContaining({ question: '2.3.1', where: 'syntax 1 (python)', line: 'return a[len(a) - 1]' })]);
    // The same in JavaScript only, or spelled out in a key point, still leaks.
    expect(codeLeaks({ syntax: [{ code: 'def f(b):\n    return b[1]', langs: { javascript: 'function lastItem(a) {\n  return a[a.length - 1];\n}' } }] }, [q])).toHaveLength(1);
    expect(codeLeaks({ keyPoints: ['Write return a[len(a) - 1] for the last one.'], syntax: [] }, [q])).toHaveLength(1);
    // Teaching O(1) reads with another example is fine.
    expect(codeLeaks({ syntax: [{ code: 'def item_at(a, k):\n    return a[k]', langs: { javascript: 'function itemAt(a, k) {\n  return a[k];\n}' } }] }, [q])).toEqual([]);
  });
  it('flags a cheat sheet that holds most of a solution, not one that shares a pattern line', () => {
    const q = { display: '9.9.2', title: 'Total', kind: 'practice',
      solution: { python: 'def total(a):\n    s = 0\n    for x in a:\n        s = s + x\n    return s\n' } };
    // Renaming only the list still shows 3 of the 4 body lines word for word: a leak.
    expect(codeLeaks({ syntax: [{ code: 'def add_all(nums):\n    s = 0\n    for x in nums:\n        s = s + x\n    return s' }] }, [q])).toHaveLength(1);
    expect(codeLeaks({ syntax: [{ code: 'def total(a):\n    s = 0\n    for x in a:\n        s = s + x\n    return s' }] }, [q])).toHaveLength(1);
    expect(codeLeaks({ syntax: [{ code: 's = 0\nfor x in a:\n    s = s + x\nprint(s)' }] }, [q])).toHaveLength(1);
    expect(codeLeaks({ syntax: [{ code: 'best = a[0]\nfor x in a:\n    if x > best:\n        best = x' }] }, [q])).toEqual([]);
  });
  it('reads a JavaScript course cheat sheet: its code is JavaScript', () => {
    const q = { display: '4.4.1', title: 'Total', kind: 'practice',
      solution: { javascript: 'const n = Number(prompt());\nlet s = 0;\nfor (let i = 1; i <= n; i++) {\n  s = s + i;\n}\nconsole.log(s);\n' } };
    const sheet = { syntax: [{ code: 'let s = 0;\nfor (let i = 1; i <= n; i++) {\n  s = s + i;\n}\nconsole.log(s);' }] };
    expect(codeLeaks(sheet, [q], 'javascript')).toHaveLength(1);
    expect(codeLeaks(sheet, [q])).toEqual([]); // read as Python, its code would not be compared
    expect(codeLeaks({ syntax: [{ code: 'let best = a[0];\nfor (const x of a) {\n  if (x > best) best = x;\n}' }] }, [q], 'javascript')).toEqual([]);
  });
  it('splits SQL into statements and clauses', () => {
    expect(sqlStatements("SELECT 'a;b' FROM t; -- x\nSELECT 1;")).toEqual(["select 'a;b' from t", 'select 1']);
    expect(sqlClauses('select name,cgpa from students where cgpa>8 order by cgpa desc')).toEqual(['select name,cgpa', 'from students', 'where cgpa>8', 'order by cgpa desc']);
  });
  it('flags a SQL solution or its fix, not a shared FROM', () => {
    const q = { display: '9.9.1', title: 'T', kind: 'practice', starter: 'SELECT *\nFROM students;', solution: 'SELECT name, cgpa\nFROM students\nWHERE cgpa > 8;' };
    expect(sqlLeaks({ syntax: [{ code: 'select name,cgpa from students where cgpa>8' }] }, [q])).toHaveLength(1);
    expect(sqlLeaks({ syntax: [{ code: 'SELECT name, cgpa FROM students WHERE cgpa > 8 ORDER BY name;' }] }, [q])).toHaveLength(1);
    expect(sqlLeaks({ syntax: [{ code: 'SELECT name FROM students WHERE cgpa > 8;' }] }, [q])).toEqual([]);
    expect(sqlLeaks({ syntax: [{ code: 'SELECT * FROM students;' }] }, [q])).toEqual([]);
  });
});

describe('the checklist leak rule (the Power BI course)', () => {
  const q = { display: '3.3.1', title: 'Hyderabad Sales', kind: 'practice', refTokens: 19, mustHaves: [
    { id: 'name', concepts: [['hyderabad sales']] }, { id: 'calculate', concepts: [['calculate']] }, { id: 'base', concepts: [['total sales']] },
    { id: 'col', concepts: [['stores city']] }, { id: 'value', concepts: [['city hyderabad']] }] };
  it('an example that would pass the task leaks; one for another city does not', () => {
    const leak = { syntax: [{ code: 'Hyderabad Sales = CALCULATE([Total Sales], Stores[City] = "Hyderabad")' }] };
    expect(checklistLeaks(leak, [q], scorePrompt).map((x) => x.question)).toEqual(['3.3.1']);
    expect(checklistLeaks({ syntax: [{ code: 'Guntur Sales = CALCULATE([Total Sales], Stores[City] = "Guntur")' }] }, [q], scorePrompt)).toEqual([]);
  });
});

describe('the sheet leak rule (the Excel course)', () => {
  const q = { display: '6.4.1', title: 'Product name', kind: 'practice', cell: 'C2', solution: '=XLOOKUP(B2,$A$5:$A$6,$B$5:$B$6)',
    sheet: { rows: [['x', 'Code', 'Name'], [null, 'K2'], [], [], ['K1', 'Pen'], ['K2', 'Ink']] }, checks: [{ name: 'other code', set: { B2: 'K1' } }] };
  it('an example that passes the task leaks; a typed answer or another layout does not', () => {
    expect(sheetLeaks({ syntax: [{ code: '=XLOOKUP(B2,$A$5:$A$6,$B$5:$B$6)' }] }, [q], submitSheet).map((x) => x.question)).toEqual(['6.4.1']);
    expect(sheetLeaks({ syntax: [{ code: '=XLOOKUP(H2,$A$2:$A$9,$C$2:$C$9)' }, { code: 'Ctrl+T' }] }, [q], submitSheet)).toEqual([]);
  });
  it('a choice task leaks when the cheat sheet holds its right option; an order task when it lists every step in order', () => {
    const c = { display: '13.1.1', title: 'Spaces', kind: 'practice', type: 'choice', options: ['Transform, Format, Trim', 'Home, Sort', 'Insert, Chart'], answer: 0 };
    const o = { display: '13.1.2', title: 'Load', kind: 'practice', type: 'order', steps: ['Data, From Text/CSV', 'Transform Data', 'Remove blank rows', 'Close & Load'] };
    expect(sheetLeaks({ keyPoints: ['Trim spaces with Transform, Format, Trim.'] }, [c], submitSheet).map((x) => x.question)).toEqual([]); // 3 words: a menu path may be taught
    const c4 = { ...c, options: ['Transform, Format, Trim, then Close', 'Home', 'Insert'] };
    expect(sheetLeaks({ keyPoints: ['Do Transform, Format, Trim, then Close.'] }, [c4], submitSheet).map((x) => x.question)).toEqual(['13.1.1']);
    expect(sheetLeaks({ syntax: [{ code: 'Data, From Text/CSV; Transform Data; Remove blank rows; Close & Load', note: 'n' }] }, [o], submitSheet).map((x) => x.question)).toEqual(['13.1.2']);
    expect(sheetLeaks({ syntax: [{ code: 'Close & Load; Transform Data', note: 'n' }] }, [o], submitSheet)).toEqual([]);
  });
});

describe('the equation leak rule (the Aptitude course)', () => {
  const q = { display: '3.2.1', title: 'Signs first', kind: 'practice', solve: { kind: 'compare', x: [1, 5, 6], y: [1, -11, 30] } };
  it('reads equations in text', () => {
    expect(equationsIn('x² - 8x + 15 = 0 and 3y² - 10y + 8 = 0')).toEqual([[1, -8, 15], [3, -10, 8]]);
    expect(equationsIn('x² = 49: x = 7 or x = -7\ny = √49: y = 7 only')).toEqual([[1, 0, -49], [0, 1, -7]]);
  });
  it('the same equation, also written another way, leaks; another one does not', () => {
    expect(equationLeaks({ syntax: [{ code: '2x² + 10x + 12 = 0', note: 'n' }] }, [q], APT_RULE).map((x) => x.question)).toEqual(['3.2.1']);
    expect(equationLeaks({ keyPoints: ['In y² - 11y + 30 = 0 both roots are positive.'] }, [q], APT_RULE).map((x) => x.question)).toEqual(['3.2.1']);
    expect(equationLeaks({ syntax: [{ code: 'x² + 5x + 4 = 0', note: 'n' }] }, [q], APT_RULE)).toEqual([]);
  });
});

describe('the number and sentence leak rule (the Aptitude course, part 2)', () => {
  const q = { display: '1.6.1', title: 'T', kind: 'practice', type: 'number', prompt: 'Simplify 18 + 24 ÷ 6 × 2 - 5.', answer: 21, solve: { kind: 'expr', expr: '18 + 24 / 6 * 2 - 5' } };
  it('an entry with every number of the prompt and the answer leaks; the same idea with other numbers does not', () => {
    expect(aptLeaks({ syntax: [{ code: '18 + 24 ÷ 6 × 2 - 5\n= 18 + 8 - 5 = 21', note: 'n' }] }, [q]).map((x) => x.question)).toEqual(['1.6.1']);
    expect(aptLeaks({ syntax: [{ code: '20 + 36 ÷ 6 × 2 - 4\n= 20 + 12 - 4 = 28', note: 'n' }] }, [q])).toEqual([]);
  });
  it('an English question\'s sentence or its corrected form leaks', () => {
    const e = { display: '21.2.1', title: 'T', kind: 'practice', type: 'choice', prompt: 'Find the part with the error.', options: ['Each of the boys', 'have done', 'the homework', 'on time.', 'No error'], answer: 1,
      solve: { kind: 'edit', parts: ['Each of the boys', 'have done', 'the homework', 'on time.'], fixed: ['Each of the boys', 'has done', 'the homework', 'on time.'] } };
    expect(aptLeaks({ keyPoints: ['Each of the boys has done the homework on time.'] }, [e])).toHaveLength(1);
    expect(aptLeaks({ keyPoints: ['Each of the girls has a bag.'] }, [e])).toEqual([]);
  });
});

describe('no cheat sheet gives away a coding question of its lesson', () => {
  for (const c of COURSES) {
    it(`${c.course}: every lesson`, () => {
      const lessonIds = Object.keys(c.extras).filter((id) => c.extras[id]?.cheatSheet && c.lessons[id]?.questions?.length);
      expect(lessonIds.length).toBeGreaterThanOrEqual(c.least ?? (c.course === 'py' ? 6 : 11)); // py: grows by PR (Chapters 1-2 first); js: written after its shell
      const problems = lessonIds.flatMap((id) => {
        const sheet = c.extras[id].cheatSheet;
        const qs = c.lessons[id].questions;
        if (c.engine === 'checklist') return report(c, id, checklistLeaks(sheet, qs, scorePrompt));
        if (c.engine === 'sheet') return report(c, id, sheetLeaks(sheet, qs, submitSheet));
        if (c.engine === 'equation') return report(c, id, aptLeaks(sheet, qs));
        return report(c, id, c.engine === 'code' ? codeLeaks(sheet, qs, c.codeLang) : sqlLeaks(sheet, qs));
      });
      expect(problems, problems.join('\n')).toEqual([]);
    });
  }
});
