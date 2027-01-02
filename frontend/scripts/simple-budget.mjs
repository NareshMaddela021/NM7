// The Easy dashboard's size budget (Phase 4): the JavaScript a phone downloads to open /me/simple, gzipped, must stay
// under 150 KB in English. Telugu / Hindi (their strings load when that language is on) are hidden on nm7.si for now,
// so their size is printed but no longer blocks a build; the translations stay in the code. Run after the build:
//   npm run build && npm run budget
// It follows the built files: the entry script in dist/index.html and everything it imports statically, plus the
// /me/simple chunk (SimpleApp) and its static imports, plus the largest language's strings (pages.json and home.json). The resume questions
// and the jobs screens load later, when they open; their sizes are printed too. A rough slow-3G time is printed
// (400 kbit/s, 400 ms round trips: 3 round trips + the bytes).
// Courses: the lesson page (/me/courses/<course>/<lesson>, LessonPage) on top of the main bundle, and the Excel lesson
// files (the sheet drawing ExcelScene, the live sheet and its formula engine ExcelTryIt) on top of both, each under its
// budget. The lesson page must never carry the Excel files, the .xlsx writer or the coding problems (several MB): every
// lesson (SQL, DSA, Web, Excel) would wait for them. The sheet drawing must not carry the .xlsx writer (it loads on
// Download). The course pages (a course's page, CoursePage, and the Courses list, CoursesHome, whose cards show each
// course's progress) are checked the same way: under their budget, and never the coding problems or the Excel files
// (the SQL course page once waited about 16 s for the 4.9 MB coding problems it never used).
import { readFileSync, readdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';

const here = dirname(fileURLToPath(import.meta.url));
export const BUDGET = 150 * 1024;
const DIST = join(here, '..', 'dist');
const ASSETS = join(DIST, 'assets');

const gz = (f) => gzipSync(readFileSync(join(ASSETS, f)), { level: 9 }).length;
const staticImports = (f) => [...readFileSync(join(ASSETS, f), 'utf8').matchAll(/(?:import|from)\s*["']\.\/([\w.-]+\.js)["']/g)].map((m) => m[1]);

export function closure(starts) {
  const seen = new Set();
  const todo = [...starts];
  while (todo.length) {
    const f = todo.pop();
    if (seen.has(f)) continue;
    seen.add(f);
    todo.push(...staticImports(f));
  }
  return seen;
}

export function measure() {
  const html = readFileSync(join(DIST, 'index.html'), 'utf8');
  const entry = html.match(/<script[^>]+src="\/assets\/([\w.-]+\.js)"/)[1];
  const files = readdirSync(ASSETS);
  const pick = (prefix) => files.filter((f) => f.startsWith(prefix) && f.endsWith('.js'));
  const simple = pick('SimpleApp-');
  if (simple.length !== 1) throw new Error(`expected one SimpleApp chunk, found ${simple.length}`);
  const route = closure([entry, simple[0]]);
  const base = [...route].reduce((a, f) => a + gz(f), 0);
  // the larger language's strings: its pages.json part and its home.json part (each a chunk of its own, round L)
  const strings = Math.max(0, ...pick('pages-').map(gz)) + Math.max(0, ...pick('home-').map(gz));
  const later = Object.fromEntries(['GuidedResume-', 'SimpleJobs-'].map((p) => [p.slice(0, -1), pick(p).reduce((a, f) => a + gz(f), 0)]));
  // the new home page (/new-home): its own chunk, and the 3D dots (three.js) in another one loaded after the first paint;
  // neither may ever be part of the main bundle
  const entryFiles = closure([entry]);
  const newHome = pick('NewHome-');
  const particles = pick('particles-');
  const leaked = [...entryFiles].filter((f) => f.startsWith('NewHome-') || f.startsWith('particles-'));
  const page = newHome.length ? [...closure(newHome)].filter((f) => !entryFiles.has(f) && !f.startsWith('particles-')).reduce((a, f) => a + gz(f), 0) : 0;
  return { files: [...route].sort(), english: base, telugu: base + strings, later, newHome: { page, threeD: particles.reduce((a, f) => a + gz(f), 0), leaked } };
}

export const NEW_HOME_BUDGET = 40 * 1024; // the page's own JavaScript on top of the main bundle, before the 3D

// Courses (measured 9 Dec 2026: lesson page 71.3 KB, Excel files 18.8 KB; budgets about 15% above)
// 22 Dec 2026: +3 KB each for the Python course (its chapter and lesson titles, about 2 KB, which the course menu needs)
// 23 Dec 2026: 90 KB for the JavaScript course. The lesson page carries one lazy-load entry per lesson file of every course
// (each about 0.03 KB gzipped, the lesson itself loads only when opened); the JS course adds about 75 lessons of them
// 23 Dec 2026: 94 KB for the GenAI engineering and AI product management courses (about 70 more lessons of lazy-load
// entries, each about 0.03 KB gzipped; measured 90.1 KB with both courses), with room for the Agentic AI course next
// 24 Dec 2026: 97 KB for the Statistics course next to Data analysis (each code course adds its lesson-file map entries
// and kit; measured 94.0 KB with both, before Statistics Chapters 2 to 8)
// 26 Dec 2026: 99 KB for the Aptitude course next to Excel in the course mode (PR APT-L after PR EXCEL-L: its 120
// lessons' lazy-load entries and its kit; measured 98.0 KB with both)
// 28 Dec 2026: 103 KB as the 115 missing Aptitude, Excel and Data analysis lessons go live (each lesson file adds one
// lazy-load entry; measured 99.1 KB with Aptitude chapters 12-15 and 19-20).
// 30 Dec 2026: 107 KB for the Machine learning course (92 lessons, one lazy-load entry each; measured 102.9 KB with
// Chapters 1-3 written).
// 31 Dec 2026: 112 KB for the Deep learning course; 106.7 KB measured with Chapters 1-8 written and 107.1 KB with
// Chapters 1-12 (each lesson file adds one lazy-load entry; room for the course's last 17 lessons).
export const LESSON_BUDGET = 112 * 1024;
// 26 Dec 2026: 23 KB for the Excel course in the course mode (PR EXCEL-L). Its practice workspace and step-through use
// the sheet grid and the formula engine too, so the build splits them into one more shared file (ExcelGrid); the same
// code in one more file costs about 0.6 KB gzipped (measured 22.6 KB)
// 27 Dec 2026: 25 KB for Excel chapters 12 to 18 (Excel course part 2): the engine learns Excel Tables and structured
// references, Name Manager names, LET, LAMBDA, PERCENTILE, QUARTILE, NPV, IRR and FORECAST (measured 24.7 KB)
export const EXCEL_BUDGET = 25 * 1024;
// the course page and the Courses list together, on top of the main bundle (measured 9 Dec 2026: 84.9 KB, most of it the
// /me layout and the course words that every /me page and lesson share)
// 24 Dec 2026: 103 KB for AI product management with GenAI engineering and Agentic AI (the three courses' titles,
// chapters and card words on the Courses list and the course menu; measured 101.7 KB with all three)
// 25 Dec 2026: 106 KB for Power BI next to Data analysis and Statistics (each course adds its titles and card words;
// measured 103.3 KB with all three)
// 28 Dec 2026: 109 KB as the missing Aptitude, Excel and Data analysis lessons and the role programs go live
// (measured 105.5 KB with Aptitude chapters 12-15 and 19-20).
// 2 Jan 2027: 110 KB for the MLOps course (its title, 10 chapters and 37 lesson titles on the Courses list and the
// course menu; measured 109.8 KB with the course listed).
export const COURSE_PAGE_BUDGET = 110 * 1024;
// Words only these files have (they survive minifying): the formula engine, the .xlsx writer, the sheet drawing, the
// coding problems.
export const MARKERS = {
  'the Excel formula engine': 'The formula ends too soon',
  'the .xlsx writer': 'xl/worksheets/sheet1.xml',
  'the Excel sheet drawing': '"xl-scene"',
  'the coding problems': '"id":"arrays-e1"',
};
const EXCEL_FILE = /^(ExcelScene|ExcelTryIt|LiveSheet|xlsx)-[\w-]{8}\.js$/;
const CODING_FILE = /^coding-[\w-]{8}\.js$/;

/** What a set of built files must not hold: [why] for each file named like, or holding the words of, a forbidden one.
 *  `read(f)` gives a file's text. */
export function leaks(files, read, forbid) {
  const out = [];
  for (const f of files) {
    if (forbid.includes('excel') && EXCEL_FILE.test(f)) out.push(`${f} (an Excel file)`);
    if (forbid.includes('coding') && CODING_FILE.test(f)) out.push(`${f} (the coding problems)`);
    const text = read(f);
    for (const [what, word] of Object.entries(MARKERS)) {
      const banned = what === 'the coding problems' ? forbid.includes('coding') : what === 'the .xlsx writer' ? forbid.includes('xlsx') || forbid.includes('excel') : forbid.includes('excel');
      if (banned && text.includes(word)) out.push(`${f} holds ${what}`);
    }
  }
  return out;
}

/** The lesson page and the Excel lesson files: { lesson, excel, xlsx, leaks: { lesson, excel } } (bytes gzipped). */
export function measureCourses() {
  const html = readFileSync(join(DIST, 'index.html'), 'utf8');
  const entry = html.match(/<script[^>]+src="\/assets\/([\w.-]+\.js)"/)[1];
  const files = readdirSync(ASSETS);
  const one = (prefix) => {
    const found = files.filter((f) => f.startsWith(prefix) && /^[A-Za-z]+-[\w-]{8}\.js$/.test(f));
    if (found.length !== 1) throw new Error(`expected one ${prefix} chunk, found ${found.length}`);
    return found[0];
  };
  const entryFiles = closure([entry]);
  const lessonFiles = [...closure([one('LessonPage-')])].filter((f) => !entryFiles.has(f));
  const shared = new Set([...entryFiles, ...lessonFiles]);
  const scene = [...closure([one('ExcelScene-')])].filter((f) => !shared.has(f));
  const excelFiles = [...closure([one('ExcelScene-'), one('ExcelTryIt-')])].filter((f) => !shared.has(f));
  const sum = (list) => list.reduce((a, f) => a + gz(f), 0);
  const read = (f) => readFileSync(join(ASSETS, f), 'utf8');
  const courseFiles = [...closure([one('CoursePage-'), one('CoursesHome-')])].filter((f) => !entryFiles.has(f));
  return {
    lesson: sum(lessonFiles),
    course: sum(courseFiles),
    courseFiles: courseFiles.sort(),
    excel: sum(excelFiles),
    xlsx: sum(files.filter((f) => /^xlsx-[\w-]{8}\.js$/.test(f))),
    lessonFiles: lessonFiles.sort(),
    excelFiles: excelFiles.sort(),
    leaks: { lesson: leaks(lessonFiles, read, ['excel', 'coding']), scene: leaks(scene, read, ['xlsx', 'coding']), course: leaks(courseFiles, read, ['excel', 'coding']) },
  };
}

const kb = (n) => `${(n / 1024).toFixed(1)} KB`;
export const slow3g = (bytes) => 3 * 0.4 + bytes / (400_000 / 8); // seconds

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const m = measure();
  console.log(`/me/simple JavaScript (gzip): English ${kb(m.english)} · Telugu / Hindi ${kb(m.telugu)} (budget ${kb(BUDGET)}, English only)`);
  console.log(`  later, when opened: resume questions ${kb(m.later.GuidedResume)} · jobs screens ${kb(m.later.SimpleJobs)}`);
  console.log(`  slow 3G estimate: English ${slow3g(m.english).toFixed(1)} s · Telugu / Hindi ${slow3g(m.telugu).toFixed(1)} s (first visit, nothing cached)`);
  console.log(`  files: ${m.files.join(', ')}`);
  console.log(`/new-home JavaScript (gzip): the page ${kb(m.newHome.page)} (budget ${kb(NEW_HOME_BUDGET)}) · 3D, loaded after the first paint ${kb(m.newHome.threeD)}`);
  if (m.newHome.leaked.length) { console.error(`The new home page or its 3D is in the main bundle: ${m.newHome.leaked.join(', ')}`); process.exit(1); }
  if (m.newHome.page > NEW_HOME_BUDGET) { console.error('Over the new home page budget.'); process.exit(1); }
  if (m.telugu > BUDGET) console.warn('Telugu / Hindi is over 150 KB (not blocking: those languages are hidden on nm7.si).');
  if (m.english > BUDGET) { console.error('Over the Easy dashboard budget.'); process.exit(1); }
  const c = measureCourses();
  console.log(`Courses lesson page JavaScript (gzip, on top of the main bundle): ${kb(c.lesson)} (budget ${kb(LESSON_BUDGET)})`);
  console.log(`  Excel lessons only, loaded with an Excel lesson: ${kb(c.excel)} (budget ${kb(EXCEL_BUDGET)}) · the .xlsx writer, on Download: ${kb(c.xlsx)}`);
  console.log(`  Excel files: ${c.excelFiles.join(', ')}`);
  console.log(`Courses course page and Courses list JavaScript (gzip, on top of the main bundle): ${kb(c.course)} (budget ${kb(COURSE_PAGE_BUDGET)}) · slow 3G ${slow3g(c.course).toFixed(1)} s`);
  if (c.leaks.course.length) { console.error(`The course pages carry what only lessons or practice need: ${c.leaks.course.join('; ')}`); process.exit(1); }
  if (c.course > COURSE_PAGE_BUDGET) { console.error('Over the course page budget.'); process.exit(1); }
  if (c.leaks.lesson.length) { console.error(`The lesson page carries what only some lessons need: ${c.leaks.lesson.join('; ')}`); process.exit(1); }
  if (c.leaks.scene.length) { console.error(`The Excel sheet drawing carries what loads later: ${c.leaks.scene.join('; ')}`); process.exit(1); }
  if (c.lesson > LESSON_BUDGET) { console.error('Over the lesson page budget.'); process.exit(1); }
  if (c.excel > EXCEL_BUDGET) { console.error('Over the Excel lesson budget.'); process.exit(1); }
}
