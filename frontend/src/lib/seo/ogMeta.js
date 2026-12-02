// The share images' names, sizes and alt texts (no drawing code, so the app, the pre-render and the Edge Functions
// can all read them cheaply). The pictures themselves: src/lib/seo/ogCard.js.
export const ORIGIN = 'https://nm7.si';
export const OG_WIDTH = 1200;
export const OG_HEIGHT = 630;
export const OG_TYPE = 'image/png';
/** Bump with every new design: a new file name makes LinkedIn, WhatsApp and X fetch the new picture. */
export const OG_VERSION = 'v2';

/** The fixed images (in public/; their words and alt text: src/lib/seo/ogStatic.js). */
export const OG_FILES = {
  home: `/og-home-${OG_VERSION}.png`,
  jobs: `/og-jobs-${OG_VERSION}.png`,
  companies: `/og-companies-${OG_VERSION}.png`,
  colleges: `/og-colleges-${OG_VERSION}.png`,
  blog: `/og-blog-${OG_VERSION}.png`,
  playground: `/og-playground-${OG_VERSION}.png`,
  autoApply: `/og-auto-apply-${OG_VERSION}.png`,
};
export const ogUrl = (key) => `${ORIGIN}${OG_FILES[key]}`;
/** Alt text for the images the Edge Function and the blog use (no tagline needed on these). */
export const JOBS_ALT = 'Jobs on Nm7: jobs in India for freshers to 15+ years';
export const BLOG_ALT = 'Nm7 Blog: resume and job-search advice for India';

/** The per-job and per-post cards (drawn by api/og.js; vercel.json sends these paths there). */
export const jobImagePath = (slug) => `/og/job/${encodeURIComponent(slug)}.png`;
export const blogImagePath = (slug) => `/og/blog/${encodeURIComponent(slug)}.png`;

/** The fonts the card uses (public/fonts/og/, from the site's own Google Fonts families: EB Garamond and Manrope). */
export const OG_FONTS = [
  { name: 'EB Garamond', weight: 500, file: '/fonts/og/eb-garamond-latin-500-normal.woff' },
  { name: 'EB Garamond', weight: 600, file: '/fonts/og/eb-garamond-latin-600-normal.woff' },
  { name: 'Manrope', weight: 600, file: '/fonts/og/manrope-latin-600-normal.woff' },
  { name: 'Manrope', weight: 800, file: '/fonts/og/manrope-latin-800-normal.woff' },
];
