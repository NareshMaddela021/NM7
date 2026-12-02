// The fixed share images (home, /jobs, /for-companies, /for-orgs, the blog, Playground, Auto Apply): what each says
// and its alt text. Build only (scripts/og-images.mjs, scripts/prerender-static.mjs): it reads the brand words from
// the home page (content.js), which is too big to go into an Edge Function.
import { HERO_HEADLINE, HERO_HIGHLIGHT, HIRE_MINUTES, TAGLINE } from '../../pages/newhome/content.js';
import { BLOG_ALT, JOBS_ALT, OG_FILES, card, countFoot, ogUrl } from './ogCard.js';

/** og:image:alt for each fixed image. */
export const OG_ALTS = {
  home: `Nm7, ${TAGLINE}. ${HERO_HEADLINE}`,
  jobs: JOBS_ALT,
  companies: `Nm7 for companies, ${TAGLINE}: hire any role in ${HIRE_MINUTES} minutes`,
  colleges: 'Nm7 for colleges: every student’s resume, ready for placements',
  blog: BLOG_ALT,
  playground: 'Nm7 Playground: practise real skills and show your work',
  autoApply: 'Nm7 Auto Apply: jobs found for you, and you approve each one',
};
export const STATIC_KEYS = Object.keys(OG_FILES);
/** { image, imageAlt } for a fixed image, in the shape page() takes. */
export const staticImage = (key) => ({ image: ogUrl(key), imageAlt: OG_ALTS[key] });

/** Which share image a public static route uses. */
export function imageKeyFor(path) {
  if (/^\/jobs\/?$/.test(path)) return 'jobs';
  if (/^\/for-companies\/?$/.test(path)) return 'companies';
  if (/^\/for-orgs\/?$/.test(path)) return 'colleges'; // the colleges page is /for-orgs
  if (/^\/playground(\/|$)/.test(path)) return 'playground';
  if (/^\/auto-apply\/?$/.test(path)) return 'autoApply';
  return 'home';
}

const AUDIENCE_CHIPS = ['Job seekers', 'Companies', 'Colleges', 'Students'];

/** The fixed cards. count = the live open-jobs total, or null (then no number is shown). */
export function staticCard(key, { count = null } = {}) {
  const tag = [[TAGLINE, true]];
  switch (key) {
    case 'home': return card({ badge: TAGLINE, headline: HERO_HEADLINE.replace('. ', '.\n'), highlight: `${HERO_HIGHLIGHT}.`, chips: AUDIENCE_CHIPS, foot: countFoot(count) });
    case 'jobs': return card({ badge: 'Jobs on Nm7', headline: 'Jobs in India for freshers to 15+ years.', highlight: 'freshers to 15+ years.', chips: ['Internships', 'Freshers', 'Experienced', 'Remote'], foot: countFoot(count) });
    case 'companies': return card({ badge: 'For companies', headline: `Hire any role in ${HIRE_MINUTES} minutes.`, highlight: `${HIRE_MINUTES} minutes.`, chips: ['Post a job free', 'Ranked shortlist', 'Interviews', 'Offer'], foot: tag });
    case 'colleges': return card({ badge: 'For colleges', headline: 'Every student’s resume, ready for placements.', highlight: 'ready for placements.', chips: ['Resume drives', 'Placements', 'Verified companies'], foot: tag });
    case 'blog': return card({ badge: 'Nm7 Blog', headline: 'Resume and job-search advice for India.', highlight: 'advice', chips: ['Resumes', 'ATS', 'Interviews', 'Freshers'], foot: [['Read on ', false], ['Nm7', true]] });
    case 'playground': return card({ badge: 'Nm7 Playground', headline: 'Practise real skills. Show your work.', highlight: 'Show your work.', chips: ['Students', 'Freshers', 'Skills'], foot: tag });
    case 'autoApply': return card({ badge: 'Nm7 Auto Apply', headline: 'Jobs found for you. You approve each one.', highlight: 'You approve each one.', chips: ['Approve each', 'Real jobs', 'Free'], foot: tag });
    default: throw new Error(`no share image called ${key}`);
  }
}
