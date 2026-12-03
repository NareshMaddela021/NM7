// Search landing pages (P5): "Jobs in Hyderabad", "Data analyst jobs in Bengaluru", "Fresher jobs in Hyderabad",
// "Customer support jobs". The API (backend/app/jobs/landing.py) decides which pages exist (5+ live, real, deduplicated
// jobs) and sends each page's numbers; this file turns those numbers into words, the same for the Vercel function's
// first HTML (src/lib/seo/botReady.js) and the app's page (src/pages/jobs/LandingPage.jsx). No AI, no made-up text:
// every sentence is a template filled with the page's own counts, companies, pay and date.
//
// URLs (the API makes the same ones):
//   /jobs/in/<city>            two parts, so never a job page (/jobs/<slug> is one part)
//   /jobs/<role>-in-<city>     one part, but a job slug always ends in "-" + 6 hex characters and these never do;
//   /jobs/<level>-in-<city>    vercel.json sends only these exact names (the lists below) to the landing function,
//   /jobs/<role>               everything else under /jobs/<slug> stays a job page.
// Plain JS, no browser or React imports.
import { ORIGIN } from './jobPosting.js';

/** The role families of backend/app/jobs/search_terms.json, "_" as "-" (a test keeps the two lists the same). */
export const ROLE_SLUGS = ['customer-support', 'bpo', 'telecaller', 'back-office', 'data-analyst', 'data-scientist', 'data-engineer', 'software-developer', 'java-developer', 'frontend-developer', 'mobile-developer', 'tester', 'devops', 'system-admin', 'sales-executive', 'marketing-executive', 'digital-marketing', 'content-writer', 'graphic-designer', 'accountant', 'hr-recruiter', 'admin-executive', 'teacher', 'nurse', 'healthcare', 'delivery', 'driver', 'warehouse', 'electrician', 'technician', 'medical-technician', 'electrical-engineer', 'mechanical-engineer', 'civil-engineer', 'security-guard', 'hospitality', 'banking', 'operations', 'product-manager'];
export const LEVEL_SLUGS = ['fresher', 'internship'];
/** The cities of backend/app/jobsearch/parse.py, one spelling each (a test keeps them the same). */
export const CITY_SLUGS = ['agra', 'ahmedabad', 'amritsar', 'anantapur', 'asansol', 'aurangabad', 'belagavi', 'bengaluru', 'bhopal', 'bhubaneswar', 'chandigarh', 'chennai', 'coimbatore', 'cuttack', 'dehradun', 'delhi', 'durgapur', 'faridabad', 'gandhinagar', 'ghaziabad', 'goa', 'greater-noida', 'guntur', 'gurugram', 'guwahati', 'hubli', 'hyderabad', 'indore', 'jaipur', 'jammu', 'jamshedpur', 'jodhpur', 'kanpur', 'karimnagar', 'kochi', 'kolkata', 'kota', 'kozhikode', 'kurnool', 'lucknow', 'ludhiana', 'madurai', 'mangaluru', 'meerut', 'mohali', 'mumbai', 'mysuru', 'nagpur', 'nashik', 'navi-mumbai', 'nellore', 'noida', 'panaji', 'patna', 'prayagraj', 'puducherry', 'pune', 'raipur', 'rajkot', 'ranchi', 'salem', 'secunderabad', 'shimla', 'siliguri', 'srinagar', 'surat', 'thane', 'thiruvananthapuram', 'thrissur', 'tiruchirappalli', 'tirupati', 'udaipur', 'vadodara', 'varanasi', 'vijayawada', 'visakhapatnam', 'warangal'];
/** Old or other spellings: the API answers a redirect to the one URL (bangalore -> bengaluru). */
export const CITY_ALIASES = { allahabad: 'prayagraj', bangalore: 'bengaluru', baroda: 'vadodara', belgaum: 'belagavi', bengalooru: 'bengaluru', bombay: 'mumbai', calcutta: 'kolkata', calicut: 'kozhikode', cochin: 'kochi', gurgaon: 'gurugram', hubballi: 'hubli', madras: 'chennai', mangalore: 'mangaluru', mysore: 'mysuru', 'new-delhi': 'delhi', panjim: 'panaji', pondicherry: 'puducherry', poona: 'pune', trichy: 'tiruchirappalli', trivandrum: 'thiruvananthapuram', visakapatnam: 'visakhapatnam', vishakhapatnam: 'visakhapatnam', vizag: 'visakhapatnam' };

const alt = (xs) => xs.join('|');
const CITIES = alt([...CITY_SLUGS, ...Object.keys(CITY_ALIASES)]);
/** The one-part landing slugs (role in city, level in city, role), as a pattern without anchors. */
export const ONE_PART = `(?:${alt(ROLE_SLUGS)}|${alt(LEVEL_SLUGS)})-in-(?:${CITIES})|(?:${alt(ROLE_SLUGS)})`;
const ONE = new RegExp(`^(?:${ONE_PART})$`);
const CITY_PART = /^in\/[a-z0-9-]{2,40}$/;

/** "data-analyst-in-bengaluru", "customer-support" or "in/hyderabad" (the part after /jobs/): a landing page? */
export const isLandingSlug = (slug) => ONE.test(String(slug || '')) || CITY_PART.test(String(slug || ''));
/** The vercel.json rewrite sources (a test checks vercel.json has exactly these). */
export const VERCEL_SOURCES = { city: '/jobs/in/:city', one: `/jobs/:slug(${ONE_PART})` };

/* ---------- words from the numbers ---------- */

const inr = (n) => `₹${Math.round(Number(n)).toLocaleString('en-IN')}`;
const num = (n) => Number(n).toLocaleString('en-IN');
export const longDay = (ms) => new Date(ms).toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Asia/Kolkata' });
// "Data analyst" -> "data analyst" in a sentence; "BPO / call centre", "HR recruiter", "DevOps" keep their capitals
const inSentence = (s) => (/^[A-Z][a-z]/.test(s) && !/^[A-Z][a-z]+[A-Z]/.test(s) ? s.charAt(0).toLowerCase() + s.slice(1) : s);
const list = (xs) => (xs.length < 2 ? xs.join('') : `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}`);
const plural = (n, one, many) => `${num(n)} ${n === 1 ? one : many}`;

/** "data analyst jobs in Bengaluru", "fresher jobs in Hyderabad", "jobs in Pune", "customer support jobs". */
export function whatPhrase(d) {
  const where = d.city ? ` in ${d.city.name}` : '';
  if (d.role) return `${inSentence(d.role.label)} jobs${where}`;
  if (d.level) return `${d.level.slug === 'internship' ? 'internships' : `${inSentence(d.level.label)} jobs`}${where}`;
  return `jobs${where}`;
}

/** The intro: one sentence per fact the page's own jobs give. Nothing is said for a fact the data doesn't have. */
export function landingIntro(d) {
  const out = [];
  const from = d.companyCount > 1 ? `, from ${plural(d.companyCount, 'company', 'companies')}` : d.companies?.[0] ? `, all from ${d.companies[0].name}` : '';
  // a page always has 5 or more jobs (the API's threshold), so the words are plural
  out.push(`There are ${num(d.count)} open ${whatPhrase(d)} on Nm7 right now${from}.`);
  const top = (d.companies || []).filter((c) => c.count > 1);
  if (d.companyCount > 1 && top.length) out.push(`The most come from ${list(top.map((c) => `${c.name} (${num(c.count)})`))}.`);
  if (d.salary) out.push(`${num(d.salary.jobs)} of them state the pay: from ${inr(d.salary.min)} to ${inr(d.salary.max)} a month.`);
  const exp = (d.experience || []).slice(0, 3).map((e) => `${e.label} (${num(e.count)})`);
  if (exp.length) out.push(`Experience asked: ${list(exp)}.`);
  if (d.remote > 0) out.push(`${d.remote === 1 ? 'One of them' : `${num(d.remote)} of them`} can be done from home.`);
  if (d.updatedAt) out.push(`Last updated ${longDay(d.updatedAt)}.`);
  return out;
}

export const landingTitle = (d) => `${d.title} · ${num(d.count)} open · Nm7`;
export const landingDescription = (d) => landingIntro(d).slice(0, 2).join(' ');

/** BreadcrumbList, plus ItemList of the jobs listed. */
export function landingJsonLd(d, origin = ORIGIN) {
  const crumbs = { '@context': 'https://schema.org', '@type': 'BreadcrumbList', itemListElement: (d.breadcrumbs || []).map((c, i) => ({ '@type': 'ListItem', position: i + 1, name: c.name, item: `${origin}${c.path}` })) };
  const jobs = (d.jobs || []).filter((j) => j.slug);
  if (!jobs.length) return [crumbs];
  const items = { '@context': 'https://schema.org', '@type': 'ItemList', name: d.title, numberOfItems: jobs.length, itemListElement: jobs.map((j, i) => ({ '@type': 'ListItem', position: i + 1, url: `${origin}/jobs/${j.slug}`, name: j.displayTitle || j.title })) };
  return [crumbs, items];
}
