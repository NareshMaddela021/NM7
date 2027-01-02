import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { viteSingleFile } from 'vite-plugin-singlefile';
import enStrings from './scripts/en-strings.mjs';
import { copyFileSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { jsonLdTags, siteJsonLd } from './src/lib/structuredData.js';
import { robotsTxt } from './src/lib/robots.js';

// After the build:
// - Vercel serves dist/404.html with a real 404 status for paths that aren't app routes (see vercel.json); it's the
//   app itself, which then shows its "page doesn't exist" screen.
// - the blog is pre-rendered from Hygraph into static pages, and dist/sitemap.xml is written (scripts/prerender-blog.mjs);
//   the public static routes get their own head tags (scripts/prerender-static.mjs); the official pages about Nm7
//   (/about and the feature pages) get their words and JSON-LD, plus /llms-full.txt and /pricing.md
//   (scripts/prerender-features.mjs); the home and /jobs share images are drawn again with the live jobs count
//   (scripts/og-images.mjs).
// - dist/app-shell.html: the app shell that api/page.js fills with a job's, company's or salary page's words.
//   A Hygraph problem only logs a warning: the build still succeeds.
export const withoutHomePreload = (html) => html.replace(/[^\n]*<!-- The home page's first hero image[^\n]*\n/, '').replace(/[^\n]*data-home-only[^\n]*\n/, '');

// The sitewide Organization and WebSite JSON-LD (src/lib/structuredData.js) go in index.html's <head>, so every page
// made from it (the app shell, the pre-rendered blog and static pages, 404.html) carries them in its raw HTML.
export const withSiteJsonLd = (html) => (html.includes('data-nm7-ld="site"') ? html : html.replace('</head>', `    ${jsonLdTags(siteJsonLd(), ' data-nm7-ld="site"')}\n  </head>`));
const siteJsonLdPlugin = () => ({ name: 'nm7-site-jsonld', transformIndexHtml: { order: 'post', handler: withSiteJsonLd } });

// /robots.txt is a Vercel function on the live site (api/robots.js, with Admin's AI-training setting); `vite` and
// `vite preview` answer with the same file's default (training crawlers allowed).
const robotsMiddleware = (req, res, next) => {
  if (req.url?.split('?')[0] !== '/robots.txt') return next();
  res.setHeader('Content-Type', 'text/plain; charset=utf-8');
  res.end(robotsTxt());
};
const robotsPlugin = () => ({ name: 'nm7-robots', configureServer: (s) => { s.middlewares.use(robotsMiddleware); }, configurePreviewServer: (s) => { s.middlewares.use(robotsMiddleware); } });

// P2 speed: the site fonts come from nm7.si itself. The `<!-- nm7:fonts -->` line in index.html becomes the @font-face
// rules of src/styles/fonts.css as an inline <style> (no request before the first paint). The one-file preview build
// (opened without a server, so /fonts/ isn't there) links Google Fonts instead, as before.
export const GOOGLE_FONTS = 'https://fonts.googleapis.com/css2?family=EB+Garamond:wght@500;600&family=Manrope:wght@400;500;600;700;800&display=swap';
export const minCss = (css) => css.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\s+/g, ' ').replace(/\s*([{}:;,])\s*/g, '$1').replace(/;}/g, '}').trim();
export function withFonts(html, { single: one = false, css } = {}) {
  if (one) return html.replace(/[^\n]*rel="preload"[^\n]*as="font"[^\n]*\n/g, '').replace('<!-- nm7:fonts -->', `<link href="${GOOGLE_FONTS}" rel="stylesheet" />`);
  return html.replace('<!-- nm7:fonts -->', `<style>${minCss(css ?? readFileSync(resolve('src/styles/fonts.css'), 'utf8'))}</style>`);
}
const siteFonts = () => ({ name: 'nm7-fonts', transformIndexHtml: { order: 'pre', handler: (html) => withFonts(html, { single }) } });

// P2 speed: the app's main stylesheet no longer blocks the first paint of the app shell (dist/index.html, used by the
// home page and every app route; their <div id="root"> is empty until the script runs, so there is nothing to show
// unstyled). It is preloaded at high priority, and main.jsx switches it on and waits for it before the first render.
// Pages written with content inside #root (the pre-rendered blog) keep the normal, blocking stylesheet.
export const withAsyncCss = (html) => html.replace(/<link rel="stylesheet" crossorigin href="(\/assets\/index-[\w-]+\.css)">/, (m, href) =>
  `<link rel="preload" as="style" crossorigin href="${href}">\n    <link rel="stylesheet" crossorigin href="${href}" media="print" data-async-css>\n    <noscript><link rel="stylesheet" crossorigin href="${href}"></noscript>`);

// The app's header (and the box of the picture beside the list heading) as static HTML, for the pre-rendered blog
// pages: rendered from the app's own components (src/pages/blog/chrome.jsx), so the static page and the app have the
// same layout and nothing moves when the app takes over. A problem only logs a warning (a plain header is used).
async function blogChrome() {
  let server;
  try {
    const { createServer } = await import('vite');
    server = await createServer({ configFile: false, root: resolve('.'), plugins: [react()], logLevel: 'error', appType: 'custom', optimizeDeps: { noDiscovery: true, include: [] }, server: { middlewareMode: true, hmr: false, ws: false } });
    return (await server.ssrLoadModule('/src/pages/blog/chrome.jsx')).blogChrome();
  } catch (e) {
    console.warn(`[blog] WARNING: could not render the page header for the blog pages (${e.message}); using a plain one.`);
    return null;
  } finally {
    await server?.close();
  }
}

const afterBuild = () => ({
  name: 'nm7-after-build',
  apply: 'build',
  async closeBundle() {
    if (single) return;
    // the hero image preload is for the home page only: every page made from index.html below is made without it
    const home = readFileSync(resolve('dist/index.html'), 'utf8');
    writeFileSync(resolve('dist/index.html'), withoutHomePreload(home));
    copyFileSync(resolve('dist/index.html'), resolve('dist/404.html'));
    // the shell the bot-ready job, company and salary pages are made from (api/page.js reads it)
    copyFileSync(resolve('dist/index.html'), resolve('dist/app-shell.html'));
    const { prerenderBlog } = await import('./scripts/prerender-blog.mjs');
    await prerenderBlog({ dist: resolve('dist'), chrome: await blogChrome() });
    const { prerenderStatic } = await import('./scripts/prerender-static.mjs');
    await prerenderStatic({ dist: resolve('dist') });
    // the official pages about Nm7, /llms-full.txt and /pricing.md, from src/content/featurePages.js (rounds G1/G2)
    const { prerenderFeatures } = await import('./scripts/prerender-features.mjs');
    await prerenderFeatures({ dist: resolve('dist') });
    // the home and /jobs share images, drawn again with today's live jobs count (scripts/og-images.mjs)
    const { buildOgImages } = await import('./scripts/og-images.mjs');
    await buildOgImages({ dist: resolve('dist') });
    // the home page's words for robots that don't run scripts, and its FAQPage JSON-LD (src/lib/seo/homeSsr.js)
    const { withHomeSsr } = await import('./src/lib/seo/homeSsr.js');
    writeFileSync(resolve('dist/index.html'), withHomeSsr(withAsyncCss(home)));
  },
});

// `npm run build:preview` makes one self-contained HTML file (hash URLs + preview bar)
// that can be opened anywhere without a server.
const single = process.env.SINGLE === '1';

// nm7 Courses: which lesson files are in the app, as "course/lesson-id" (lib/lessons/index.js marks lessons live from
// this). The lessons themselves load through lib/lessons/load.js on the lesson page; the course pages only need this
// list, so it is written into the code here instead of a loader per lesson file (the course page budget).
const COURSES_DIR = resolve('src/content/courses');
const LESSON_FILES = readdirSync(COURSES_DIR, { withFileTypes: true }).filter((d) => d.isDirectory()).flatMap((d) => {
  try { return readdirSync(resolve(COURSES_DIR, d.name, 'lessons')).filter((f) => f.endsWith('.json')).map((f) => `${d.name}/${f.slice(0, -5)}`); }
  catch { return []; }
}).sort();

// What goes in the app: a course whose every planned lesson (course.json) has its file is written as "course/*" (DSA's
// 109 and SQL's 64 names would otherwise ride on every course and lesson page); the others list their files.
const LESSON_FILES_IN_APP = [...new Set(LESSON_FILES.map((key) => key.split('/')[0]))].flatMap((course) => {
  const plan = (() => { try { return JSON.parse(readFileSync(resolve(COURSES_DIR, course, 'course.json'), 'utf8')); } catch { return null; } })();
  const planned = (plan?.chapters || []).flatMap((ch) => (ch.lessons || []).map((l) => `${course}/${l.id}`));
  const mine = LESSON_FILES.filter((key) => key.startsWith(`${course}/`));
  return planned.length && planned.every((key) => mine.includes(key)) ? [`${course}/*`] : mine;
}).sort();

// nm7 Courses, the course page (PR L2): what each lesson has, without loading the lessons or their extras: "course/id" ->
// { m: minutes (only when not the course's minutesPerLesson), v: 1 with a video, c: 1 cheat sheet, q: 1 quiz,
// a: the assignment's engine }. Only lessons with something to say are listed, so it stays a few bytes per course
// (lib/lessons/overview.js reads it for the step dots, total hours and This course includes).
const readJson = (p) => { try { return JSON.parse(readFileSync(p, 'utf8')); } catch { return null; } };
const LESSON_META = {};
for (const key of LESSON_FILES) {
  const [course, id] = key.split('/');
  const plan = readJson(resolve(COURSES_DIR, course, 'course.json'));
  const l = readJson(resolve(COURSES_DIR, course, 'lessons', `${id}.json`)) || {};
  const x = readJson(resolve(COURSES_DIR, course, 'extras', `${id}.json`));
  const m = {};
  if (Number.isFinite(l.minutes) && l.minutes !== (plan?.minutesPerLesson || 5)) m.m = l.minutes;
  if (l.video?.src) m.v = 1;
  if (x?.cheatSheet) m.c = 1;
  if (Array.isArray(x?.quiz) && x.quiz.length) m.q = 1;
  if (x?.assignment?.engine) m.a = x.assignment.engine;
  // Plan SQLP: a SQL course lesson has one assignment, the last question of content/sqlcourse/questions/<lesson>.json
  // (its extras file holds none), checked by the course's own marking
  else if (course === 'sql' && readJson(resolve('src/content/sqlcourse/questions', `${id}.json`))?.questions?.some((q) => q.kind === 'assignment')) m.a = 'sql';
  if (Object.keys(m).length) LESSON_META[key] = m;
}

// Plan SQL-COURSE-FIX (E16): on the live site (a build with VITE_API_BASE) the SQL course's lesson MCQ right options
// and explanations are left out of its lesson extras files: the server marks the answers and sends the key and the
// explanations only after a pass or after 3 attempts (backend app/lessons/steps.py reveal). The preview build (no
// API) and the tests keep the files whole, and are marked in the browser.
// PLAN DSA-BEGINNER: the DSA course too (its lessons' MCQ, and the Start here quick check, whose answers the server
// sends only after a pass: app/lessons/dsacourse.py).
// PLAN PY: and the Python course (its lessons' MCQ and its quick check, app/lessons/pycourse.py), and the JavaScript
// course the same way (app/lessons/jscourse.py), and the Prompt engineering course's lessons (app/lessons/pecourse.py;
// it has no quick check), and the GenAI engineering course's (app/lessons/gecourse.py; no quick check either), the
// Agentic AI course's (app/lessons/agcourse.py), the AI product management course's (app/lessons/pmcourse.py) and the
// Data analysis course's (app/lessons/dacourse.py) and the Statistics course's (app/lessons/stcourse.py).
// PR EXCEL-L and PR APT-L: and the Excel and Aptitude courses' (app/lessons/excelcourse.py, app/lessons/aptitudecourse.py).
export const SERVER_KEYED_EXTRAS = /\/content\/(courses\/(sql|dsa|py|js|pe|ge|ag|pm|da|st|pb|excel|aptitude|ml|dl|nl|mlops)\/extras|(dsa|py|js)course\/start)\/[^/]+\.json$/;
export function withoutQuizKey(code) {
  const x = JSON.parse(code);
  if (!Array.isArray(x?.quiz)) return code;
  // (the Aptitude course's MCQs also carry how their answer is worked out, `solve`: it goes too)
  return JSON.stringify({ ...x, quiz: x.quiz.map(({ answer: _a, explain: _e, solve: _s, ...q }) => q) });
}
export const quizKeyPlugin = () => {
  let live = false;
  return {
    name: 'nm7-sql-quiz-key',
    apply: 'build',
    enforce: 'pre',
    configResolved(c) { live = !!c.env?.VITE_API_BASE; },
    transform(code, id) {
      if (!live || !SERVER_KEYED_EXTRAS.test(id.split('?')[0])) return null;
      return { code: withoutQuizKey(code), map: null };
    },
  };
};

// PLAN DSA-BEGINNER: a DSA chapter's grand assignment runs in the browser (Python or JavaScript, against its tests), so
// its file is loaded there (lib/dsacourse/load.js); every build takes its answer out first (the reference solutions
// and the tutorial that walks to them), as the SQL grand assignments never reach the browser at all. The tests and the
// preview keep the whole file (lib/dsacourse/solutions.test.js runs the solutions).
// (PLAN PY: the Python course's grand assignments too, and the JavaScript course's)
export const DSA_GRAND = /\/content\/(dsa|py|js)course\/grand\/[^/]+\.json$/;
export function withoutGrandAnswer(code) {
  const x = JSON.parse(code);
  if (!x?.problem) return code;
  const { solution: _s, tutorial: _t, ...problem } = x.problem;
  return JSON.stringify({ ...x, problem });
}
export const dsaGrandPlugin = () => ({
  name: 'nm7-dsa-grand-answer',
  apply: 'build',
  enforce: 'pre',
  transform(code, id) { return DSA_GRAND.test(id.split('?')[0]) ? { code: withoutGrandAnswer(code), map: null } : null; },
});

// The content files' `_note` (a few lines for the people who write them) never needs to reach a student: every build
// leaves it out of the JSON under src/content, so the course pages carry only what they show (the notes stay in the
// files, the tests and the validators read them as before).
export const CONTENT_JSON = /\/src\/content\/.+\.json$/;
export function withoutNote(code) {
  if (!code.includes('"_note"')) return null;
  let x;
  try { x = JSON.parse(code); } catch { return null; }
  if (!x || typeof x !== 'object' || Array.isArray(x) || !('_note' in x)) return null;
  const { _note: _n, ...rest } = x;
  return JSON.stringify(rest);
}
export const contentNotePlugin = () => ({
  name: 'nm7-content-note',
  apply: 'build',
  enforce: 'pre',
  transform(code, id) {
    if (id.includes('?') || !CONTENT_JSON.test(id)) return null;
    const out = withoutNote(code);
    return out === null ? null : { code: out, map: null };
  },
});

export default defineConfig({
  plugins: [enStrings(), contentNotePlugin(), quizKeyPlugin(), dsaGrandPlugin(), react(), siteJsonLdPlugin(), robotsPlugin(), siteFonts(), ...(single ? [viteSingleFile()] : [afterBuild()])],
  base: single ? './' : '/',
  define: { __NM7_LESSON_FILES__: JSON.stringify(LESSON_FILES_IN_APP), __NM7_LESSON_META__: JSON.stringify(LESSON_META) },
  build: { outDir: single ? 'dist-preview' : 'dist' },
  // /playground: React's browser builds (react/umd, not in the package's exports) are served from nm7.si for the
  // React preview; the engines' web workers are ES modules (they load chunks), and their files start with "engine-"
  // so vercel.json can give them their own Content-Security-Policy (they run the visitor's code).
  resolve: { alias: { 'nm7-umd': resolve('node_modules') } },
  worker: { format: 'es' },
  // Unit tests (vitest). The Playwright end-to-end tests live in e2e/ and run with `npm run test:e2e`.
  test: { include: ['src/**/*.test.{js,jsx}', 'scripts/**/*.test.mjs'], environment: 'node' },
});
