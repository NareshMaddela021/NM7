// The built index.html (the app shell) with one page's own head tags and content: <title>, description, robots,
// canonical, OpenGraph / Twitter tags (with the share image's size, type and alt text), JSON-LD, and HTML inside <div id="root">. Plain JS with no browser or React
// imports, so the build-time pre-render (scripts/prerender-blog.mjs, prerender-static.mjs) and the Vercel function
// that makes job, company and salary pages ready for search engines (api/page.js, src/lib/seo/botReady.js) share it.
import { esc } from '../blog/richtext.js';
import { OG_HEIGHT, OG_TYPE, OG_WIDTH } from './ogMeta.js';

/** JSON safe to put inside a <script> element (no "</script>", no HTML comments). */
export const jsonForScript = (v) => JSON.stringify(v).replace(/</g, '\\u003c').replace(/>/g, '\\u003e').replace(/&/g, '\\u0026').replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029');

/** The built index.html with this page's head tags and content.
 * Options: jsonLd (objects, one <script type="application/ld+json"> each; `jsonLdMark` adds data-nm7="<mark>" so the
 * app can replace it instead of adding a second copy), data (JSON for the app, as #nm7-blog-data), head (extra trusted
 * HTML for <head>). Text from outside (a job, a post) only ever goes in escaped or as script-safe JSON. */
export function page(template, meta, bodyHtml, { jsonLd = [], data = null, jsonLdMark = '', head = '' } = {}) {
  let html = template
    .replace(/<title>[\s\S]*?<\/title>/i, '')
    .replace(/\s*<meta\s+(name="(description|robots|twitter:[^"]*)"|property="(og|article):[^"]*")[^>]*>/gi, '')
    .replace(/\s*<link\s+rel="canonical"[^>]*>/gi, '');
  const tags = [
    `<title>${esc(meta.title)}</title>`,
    `<meta name="description" content="${esc(meta.description)}" />`,
    `<meta name="robots" content="${meta.noindex ? 'noindex, follow' : 'index, follow'}" />`,
    `<link rel="canonical" href="${esc(meta.canonical)}" />`,
    `<meta property="og:type" content="${meta.type}" />`,
    `<meta property="og:title" content="${esc(meta.title)}" />`,
    `<meta property="og:description" content="${esc(meta.description)}" />`,
    `<meta property="og:url" content="${esc(meta.canonical)}" />`,
    '<meta property="og:site_name" content="Nm7" />',
    `<meta property="og:image" content="${esc(meta.image)}" />`,
    // the share images are all 1200 x 630 PNG (src/lib/seo/ogCard.js)
    `<meta property="og:image:width" content="${OG_WIDTH}" />`,
    `<meta property="og:image:height" content="${OG_HEIGHT}" />`,
    `<meta property="og:image:type" content="${OG_TYPE}" />`,
    `<meta property="og:image:alt" content="${esc(meta.imageAlt || 'Nm7')}" />`,
    ...(meta.published ? [`<meta property="article:published_time" content="${esc(meta.published)}" />`] : []),
    ...(meta.modified ? [`<meta property="article:modified_time" content="${esc(meta.modified)}" />`] : []),
    '<meta name="twitter:card" content="summary_large_image" />',
    `<meta name="twitter:title" content="${esc(meta.title)}" />`,
    `<meta name="twitter:description" content="${esc(meta.description)}" />`,
    `<meta name="twitter:image" content="${esc(meta.image)}" />`,
    `<meta name="twitter:image:alt" content="${esc(meta.imageAlt || 'Nm7')}" />`,
    ...jsonLd.map((j) => `<script type="application/ld+json"${jsonLdMark ? ` data-nm7="${esc(jsonLdMark)}"` : ''}>${jsonForScript(j)}</script>`),
    ...(head ? [head] : []),
  ].map((t) => `    ${t}`).join('\n');
  // replacer functions, not strings: a "$&" or "$'" in a job's text must stay those characters
  html = html.replace('</head>', () => `${tags}\n  </head>`);
  const dataTag = data ? `\n    <script type="application/json" id="nm7-blog-data">${jsonForScript(data)}</script>` : '';
  return html.replace(/<div id="root"><\/div>/, () => `<div id="root">${bodyHtml}</div>${dataTag}`);
}
