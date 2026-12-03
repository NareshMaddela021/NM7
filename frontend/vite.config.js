import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { viteSingleFile } from 'vite-plugin-singlefile';
import { copyFileSync, readFileSync, writeFileSync } from 'node:fs';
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
    writeFileSync(resolve('dist/index.html'), home);
  },
});

// `npm run build:preview` makes one self-contained HTML file (hash URLs + preview bar)
// that can be opened anywhere without a server.
const single = process.env.SINGLE === '1';

export default defineConfig({
  plugins: [react(), siteJsonLdPlugin(), robotsPlugin(), ...(single ? [viteSingleFile()] : [afterBuild()])],
  base: single ? './' : '/',
  build: { outDir: single ? 'dist-preview' : 'dist' },
  // /playground: React's browser builds (react/umd, not in the package's exports) are served from nm7.si for the
  // React preview; the engines' web workers are ES modules (they load chunks), and their files start with "engine-"
  // so vercel.json can give them their own Content-Security-Policy (they run the visitor's code).
  resolve: { alias: { 'nm7-umd': resolve('node_modules') } },
  worker: { format: 'es' },
  // Unit tests (vitest). The Playwright end-to-end tests live in e2e/ and run with `npm run test:e2e`.
  test: { include: ['src/**/*.test.{js,jsx}', 'scripts/**/*.test.mjs'], environment: 'node' },
});
