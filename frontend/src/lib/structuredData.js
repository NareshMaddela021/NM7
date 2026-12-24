// Shared schema.org JSON-LD builders: one place for the sitewide Organization and WebSite blocks and the per-page
// BreadcrumbList / FAQPage / HowTo blocks. Pure functions with no browser or Vite imports, so the build
// (vite.config.js puts the sitewide blocks in every page's raw HTML), the pre-render scripts and the app all use the
// same code. The job page's JobPosting stays in lib/jobBoard.js (jobPostingJsonLd).
import { LEGAL } from './legal.js';
import { SOCIAL } from './social.js';
import { TAGLINE } from '../pages/newhome/tagline.js';

export const ORIGIN = 'https://nm7.si';
export const LOGO = `${ORIGIN}/logo-512.png`;
const CTX = 'https://schema.org';

/** The one-sentence answer to "what is Nm7?" (also in /llms.txt). */
export const NM7_SUMMARY = 'Nm7 (nm7.si) is a hiring and career platform for India: companies hire any role in 60 minutes, job seekers from freshers to 15+ years and college students get free jobs, resumes and interview support, and colleges run placements.';

/** Only real profiles: the footer's social links that are filled in (lib/social.js). */
export const sameAsLinks = (social = SOCIAL) => Object.values(social).map((u) => String(u || '').trim()).filter((u) => /^https:\/\//.test(u));

/** The founder's own LinkedIn profile (public; given by him, Dec 2026). */
export const FOUNDER_LINKEDIN = 'https://www.linkedin.com/in/naresh-maddela-54b943161';

export function organizationJsonLd({ origin = ORIGIN, social = SOCIAL } = {}) {
  const sameAs = sameAsLinks(social);
  return {
    '@context': CTX,
    '@type': 'Organization',
    '@id': `${origin}/#organization`,
    name: 'Nm7',
    // the other ways people write the brand, so search engines and AI tools join them to this one company (and not to
    // other businesses abroad that use the letters NM7)
    alternateName: ['NM7', 'nm7.si', 'Nm7.si'],
    slogan: TAGLINE,
    legalName: LEGAL.company,
    url: `${origin}/`,
    logo: { '@type': 'ImageObject', url: `${origin}/logo-512.png`, width: 512, height: 512 },
    description: `Nm7: ${TAGLINE}. ${NM7_SUMMARY} Nm7 is a brand of ${LEGAL.company}, a DPIIT-recognised startup based in Bengaluru.`,
    email: LEGAL.email,
    address: {
      '@type': 'PostalAddress',
      streetAddress: 'BHIVE Premium Whitefield Campus, Plot No. 77, JBR Tech Park, 6th Rd, Whitefield, EPIP Zone',
      addressLocality: 'Bengaluru',
      addressRegion: 'Karnataka',
      postalCode: '560066',
      addressCountry: 'IN',
    },
    areaServed: { '@type': 'Country', name: 'India' },
    founder: { '@type': 'Person', name: LEGAL.grievance.name, jobTitle: 'Founder and CEO', sameAs: [FOUNDER_LINKEDIN] },
    knowsAbout: ['Hiring in India', 'Job search', 'Resume building', 'ATS-friendly resumes', 'Campus placements', 'Internships', 'Fresher jobs', 'Interview preparation', 'Coding practice'],
    contactPoint: { '@type': 'ContactPoint', contactType: 'customer support', email: LEGAL.email, url: `${origin}/contact`, availableLanguage: ['English'] },
    ...(sameAs.length ? { sameAs } : {}),
  };
}

/** The site, with the jobs search box (the /jobs page reads ?q=). */
export function websiteJsonLd({ origin = ORIGIN } = {}) {
  return {
    '@context': CTX,
    '@type': 'WebSite',
    '@id': `${origin}/#website`,
    name: 'Nm7',
    url: `${origin}/`,
    inLanguage: 'en-IN',
    publisher: { '@id': `${origin}/#organization` },
    potentialAction: {
      '@type': 'SearchAction',
      target: { '@type': 'EntryPoint', urlTemplate: `${origin}/jobs?q={search_term_string}` },
      'query-input': 'required name=search_term_string',
    },
  };
}

/** The blocks every page carries in its raw HTML. */
export const siteJsonLd = (opts) => [organizationJsonLd(opts), websiteJsonLd(opts)];

const abs = (item, origin) => (/^https?:\/\//.test(item) ? item : `${origin}${item.startsWith('/') ? '' : '/'}${item}`);

/** items: [[name, path or URL], ...] starting at the home page. Items without a name are dropped. */
export function breadcrumbJsonLd(items, { origin = ORIGIN } = {}) {
  const list = items.filter(([name, item]) => String(name || '').trim() && item);
  return {
    '@context': CTX,
    '@type': 'BreadcrumbList',
    itemListElement: list.map(([name, item], i) => ({ '@type': 'ListItem', position: i + 1, name: String(name).trim(), item: abs(item, origin) })),
  };
}

/** pairs: [[question, answer], ...] taken from Q&A already shown on the page. null when there are none. */
export function faqPageJsonLd(pairs) {
  const qs = (pairs || []).filter(([q, a]) => String(q || '').trim() && String(a || '').trim());
  if (!qs.length) return null;
  return {
    '@context': CTX,
    '@type': 'FAQPage',
    mainEntity: qs.map(([q, a]) => ({ '@type': 'Question', name: String(q).trim(), acceptedAnswer: { '@type': 'Answer', text: String(a).trim() } })),
  };
}

/** A HowTo from steps already shown on the page: steps = [[name, text], ...]. null with fewer than 2 steps. */
export function howToJsonLd(name, steps, { description } = {}) {
  const list = (steps || []).filter(([n, txt]) => String(n || '').trim() || String(txt || '').trim());
  if (!String(name || '').trim() || list.length < 2) return null;
  return {
    '@context': CTX,
    '@type': 'HowTo',
    name: String(name).trim(),
    ...(description ? { description } : {}),
    step: list.map(([n, txt], i) => ({ '@type': 'HowToStep', position: i + 1, name: String(n || txt).trim(), text: String(txt || n).trim() })),
  };
}

/** JSON safe to put inside a <script> element (no "</script>", no HTML comments). */
export const jsonForScript = (v) => JSON.stringify(v).replace(/</g, '\\u003c').replace(/>/g, '\\u003e').replace(/&/g, '\\u0026').replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029');

/** <script type="application/ld+json"> tags for raw HTML (build time). */
export const jsonLdTags = (blocks, attrs = '') => blocks.filter(Boolean).map((b) => `<script type="application/ld+json"${attrs}>${jsonForScript(b)}</script>`).join('\n    ');
