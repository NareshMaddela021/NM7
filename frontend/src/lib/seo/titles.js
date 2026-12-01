// Search titles and descriptions: the ONE place for the words Google shows for a page. Read by the blog's head tags
// (src/lib/blog/seo.js, at build time and in the app) and by anything that writes a page's first HTML (the bot-ready
// pages can read POST_SEO / TITLE_MAX from here too). The site's own route titles stay in src/lib/meta.js ROUTE_META.
//
// Why these pages (Search Console, last 28 days to 1 Dec): many impressions, 0 or almost 0 clicks for
//   "ai in talent acquisition" (166) / "ai talent acquisition" (147) -> /blog/ai-in-talent-acquisition
//   "nsr registration" (47)        -> /blog/nasscom-nsr-registration-for-it-jobs
//   "projects on resume" (42)      -> /blog/projects-on-resume (and the older /blog/how-to-list-projects-on-a-resume)
//   "concentrix hiring process"    -> /blog/concentrix-hiring-process-for-freshers
// Rules: the searched words first, a clear benefit, only what the article really says; the title with " · Nm7" at
// most TITLE_MAX characters; the description answers the question first, about 150 characters (at most DESC_MAX).

export const TITLE_MAX = 60;
export const DESC_MAX = 160;
export const SITE_SUFFIX = ' · Nm7';

/** slug -> { title (without " · Nm7"), description } for blog articles. */
export const POST_SEO = {
  'ai-in-talent-acquisition': {
    title: 'AI in Talent Acquisition: Uses, Risks, How to Start',
    description: 'AI in talent acquisition, explained: how it differs from recruitment, which of the 9 hiring steps AI can help with, the risks regulators flag and how to start.',
  },
  'nasscom-nsr-registration-for-it-jobs': {
    title: 'NSR Registration: Rs 400 Fee, Steps, Who Asks for It',
    description: 'NASSCOM NSR registration costs Rs 400 and gives you an ITPIN. See the steps, the KYC options, who can view your profile and which IT companies ask for it.',
  },
  'projects-on-resume': {
    title: 'Projects on a Resume: How to List Them (Examples)',
    description: 'How to list projects on a resume: copy-ready templates, example bullets and a before-and-after example for B.Tech, MCA and BCA students in India.',
  },
  'how-to-list-projects-on-a-resume': {
    title: 'Projects Section on a Resume: Where and How Many',
    description: 'Where to put projects on your resume, how many to include, what each entry needs and how to write result-focused bullet points, with a format and examples.',
  },
  'concentrix-hiring-process-for-freshers': {
    title: 'Concentrix Hiring Process for Freshers: All Rounds',
    description: 'Concentrix hires freshers in India through an online application, Harver assessments, language and typing tests, then an interview. Rounds, tips and scams.',
  },
};

/** The full <title> for a page title: "<title> · Nm7". */
export const fullTitle = (t) => `${t}${SITE_SUFFIX}`;
