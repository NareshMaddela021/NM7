// nm7.si/robots.txt, built from one Admin setting (round P4/G5). The website serves it from a Vercel function
// (api/robots.js) that reads GET /api/public/crawlers; if the API is slow or down it serves robotsTxt() with the
// defaults below (training crawlers allowed), so robots.txt always answers 200.
//
//  - Search engines and AI search / assistant bots: always allowed on public pages.
//  - AI training crawlers: Admin > Settings > "Allow AI training crawlers" (ON by default). Off: "Disallow: /".
//  - Private areas (accounts, dashboards, payments, one-time links, the API) are closed to every bot in every state.
// No imports: the Vercel function, the build and the tests all use this file as is.

export const ORIGIN = 'https://nm7.si';

/** AI search and assistant bots: they fetch pages to answer and cite them. Always allowed on public pages. */
export const SEARCH_BOTS = ['OAI-SearchBot', 'ChatGPT-User', 'PerplexityBot', 'Perplexity-User', 'Claude-SearchBot', 'Claude-User', 'Bingbot'];

/** AI training crawlers: follow Admin's "Allow AI training crawlers" setting. */
export const TRAINING_BOTS = ['GPTBot', 'ClaudeBot', 'Google-Extended', 'CCBot', 'Applebot-Extended'];

/** Closed to every bot. Pages that send their own noindex header (/demo/, /start/, /verified/, /kiosk/, /new-home,
 *  /old-home) are not listed: bots must be able to fetch them to read that header. */
export const PRIVATE_PATHS = [
  '/me', '/admin', '/api/', '/expert$', '/expert/', '/checkout', '/orders', '/editor', '/r/', '/recruiter', '/join/',
  '/org', '/company$', '/company/', '/partner$', '/partner/', '/groups/', '/checkin', '/continue', '/review/',
  '/college-group/', '/alumni/', '/verify/', '/hire/', '/auto-apply/', '/stop-alerts', '/reference', '/welcome',
  '/login', '/signup', '/forgot-password',
];

// the sitemap index, the files that always have pages, then the API's salaries and reports sitemaps (one list:
// src/lib/seo/sitemaps.js ROBOTS_SITEMAPS, which scripts/sitemaps.test.mjs checks this against)
export const SITEMAPS = ['sitemap.xml', 'sitemap-pages.xml', 'sitemap-jobs.xml', 'sitemap-salaries.xml', 'sitemap-landing.xml', 'sitemap-cities.xml', 'sitemap-reports.xml'].map((f) => `${ORIGIN}/${f}`);

/** "Allow: /" + "Allow: /media/" ("Disallow: /me" would otherwise also catch /media/) + the private paths. */
const PUBLIC_RULES = ['Allow: /', 'Allow: /media/', ...PRIVATE_PATHS.map((p) => `Disallow: ${p}`)];

/** The robots.txt text. aiTraining: Admin's setting (true unless it is exactly false). */
export function robotsTxt({ aiTraining = true } = {}) {
  const training = aiTraining !== false;
  return [
    '# Nm7 — https://nm7.si',
    '# Public pages (home, jobs, companies, salary guide, blog, pricing, for-companies, for-orgs, partners, legal) are',
    '# open to search engines and AI assistants. Accounts, dashboards, payments, one-time links and the API stay closed',
    '# to every bot. A bot named in a group reads only that group, so each group repeats the private paths.',
    '# Summary for AI assistants: https://nm7.si/llms.txt',
    '',
    'User-agent: *',
    ...PUBLIC_RULES,
    '',
    '# AI search and assistant bots: public pages, always.',
    ...SEARCH_BOTS.map((b) => `User-agent: ${b}`),
    ...PUBLIC_RULES,
    '',
    `# AI training crawlers: Admin > Settings > "Allow AI training crawlers" is ${training ? 'ON' : 'OFF'}.`,
    ...TRAINING_BOTS.map((b) => `User-agent: ${b}`),
    ...(training ? PUBLIC_RULES : ['Disallow: /']),
    '',
    ...SITEMAPS.map((s) => `Sitemap: ${s}`),
    '',
  ].join('\n');
}
