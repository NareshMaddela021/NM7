// The home page's words as plain HTML, for robots that read pages without running scripts (most AI search crawlers:
// OAI-SearchBot, PerplexityBot, Claude-SearchBot). The build puts it inside <div id="root"> of dist/index.html in a
// wrapper that shows only when scripts are off (the same `.nm7-ssr` wrapper as /about and the feature pages): people
// get the app, which replaces it on its first render. Everything comes from src/pages/newhome/content.js, the same
// words the home page shows, so the two never drift. The home page's FAQPage JSON-LD goes in the head with it.
import { esc } from '../blog/richtext.js';
import { jsonForScript } from './page.js';
import { AUDIENCES, FAQ, HERO_HEADLINE, SECTIONS, SUMMARY, TAGLINE, TRUST, structuredData } from '../../pages/newhome/content.js';
import { LEGAL } from '../legal.js';

const HIDE = '<style>.nm7-ssr{display:none}@media (scripting:none){.nm7-ssr{display:block}}</style>';
const a = (to, text) => `<a href="${esc(to)}">${esc(text)}</a>`;

/** The home page's words as HTML (no <html>, just what goes inside #root). */
export function homeHtml() {
  const out = [
    `<p>Nm7 · ${esc(TAGLINE)}</p>`,
    `<h1>${esc(HERO_HEADLINE)}</h1>`,
    `<p>${esc(SUMMARY)}</p>`,
    `<p>Nm7 (nm7.si) is a brand of ${esc(LEGAL.company)}, a DPIIT-recognised startup based in Bengaluru, Karnataka, India.</p>`,
    `<ul>${AUDIENCES.map((x) => `<li><strong>${esc(x.who)}:</strong> ${esc(x.headline)}. ${esc(x.sub)} ${a(x.cta.to, x.cta.label)}</li>`).join('')}</ul>`,
  ];
  for (const s of SECTIONS) {
    out.push(`<h2>${esc(s.kicker)}: ${esc(s.title)}</h2>`);
    if (s.journey) out.push(`<ol>${s.journey.map((j) => `<li><strong>${esc(j.step)}:</strong> ${esc(j.text)}</li>`).join('')}</ol>`);
    out.push(`<ul>${s.cards.map((c) => `<li><strong>${esc(c.title)}:</strong> ${esc(c.text)} ${a(c.to, c.link)}</li>`).join('')}</ul>`);
  }
  out.push(`<h2>Why people trust Nm7</h2><ul>${TRUST.map((t) => `<li><strong>${esc(t.title)}:</strong> ${esc(t.text)}</li>`).join('')}</ul>`);
  out.push('<h2>Questions</h2>');
  for (const [group, qs] of FAQ) {
    out.push(`<h3>${esc(group)}</h3>`, ...qs.map(([q, ans]) => `<h4>${esc(q)}</h4><p>${esc(ans)}</p>`));
  }
  out.push(`<p>${a('/about', 'What is Nm7?')} · ${a('/jobs', 'Jobs')} · ${a('/pricing', 'Pricing')} · ${a('/for-companies', 'For companies')} · ${a('/for-orgs', 'For colleges')} · ${a('/blog', 'Blog')} · ${a('/contact', 'Contact')}</p>`);
  return out.join('');
}

/** dist/index.html with the home page's words in #root and its FAQPage JSON-LD in the head. Only the home page gets
 *  this: every other route that used to be served index.html is served app-shell.html (vercel.json). */
export function withHomeSsr(html) {
  const ld = structuredData().map((j) => `<script type="application/ld+json" data-nm7="home-faq">${jsonForScript(j)}</script>`).join('\n    ');
  return html
    .replace('</head>', () => `    ${ld}\n    ${HIDE}\n  </head>`)
    .replace(/<div id="root"><\/div>/, () => `<div id="root"><div class="nm7-ssr"><main id="main" class="container">${homeHtml()}</main></div></div>`);
}
