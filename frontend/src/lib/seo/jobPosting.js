// Google JobPosting structured data for a job page
// (https://developers.google.com/search/docs/appearance/structured-data/job-posting). Plain JS, no browser or React
// imports: the job page in the app (src/lib/jobBoard.js re-exports it) and the bot-ready first HTML that the Vercel
// function sends (src/lib/seo/botReady.js) put the very same object in the page.
import { jobTitle } from '../jobTitle.js';

export const ORIGIN = 'https://nm7.si';
const EMPLOYMENT = { full_time: 'FULL_TIME', internship: 'INTERN', contract: 'CONTRACTOR', part_time: 'PART_TIME' };
const MONTHS = { '1_3': 12, '3_5': 36, '5_8': 60, '8_12': 96, '12_15': 144, '15_plus': 180, '3_plus': 36 };
const escHtml = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const iso = (ms) => new Date(ms).toISOString();

// city -> state for PostalAddress.addressRegion (Google recommends it); a city not listed just leaves it out
const STATES = {
  Karnataka: ['bengaluru', 'bangalore', 'mysuru', 'mysore', 'mangaluru', 'mangalore', 'hubli', 'hubballi', 'belagavi', 'belgaum'],
  Telangana: ['hyderabad', 'secunderabad', 'warangal', 'karimnagar'],
  'Andhra Pradesh': ['visakhapatnam', 'vizag', 'vijayawada', 'guntur', 'tirupati', 'nellore', 'kakinada', 'amaravati'],
  'Tamil Nadu': ['chennai', 'coimbatore', 'madurai', 'tiruchirappalli', 'trichy', 'salem', 'tirunelveli', 'vellore', 'hosur'],
  Maharashtra: ['mumbai', 'navi mumbai', 'thane', 'pune', 'nagpur', 'nashik', 'aurangabad', 'kolhapur'],
  Delhi: ['delhi', 'new delhi'],
  Haryana: ['gurugram', 'gurgaon', 'faridabad', 'panipat'],
  'Uttar Pradesh': ['noida', 'greater noida', 'ghaziabad', 'lucknow', 'kanpur', 'varanasi', 'agra', 'prayagraj'],
  'West Bengal': ['kolkata', 'howrah', 'durgapur', 'siliguri'],
  Gujarat: ['ahmedabad', 'surat', 'vadodara', 'rajkot', 'gandhinagar'],
  Rajasthan: ['jaipur', 'udaipur', 'jodhpur', 'kota'],
  Kerala: ['kochi', 'cochin', 'thiruvananthapuram', 'trivandrum', 'kozhikode', 'calicut', 'thrissur'],
  'Madhya Pradesh': ['indore', 'bhopal', 'gwalior', 'jabalpur'],
  Punjab: ['mohali', 'ludhiana', 'amritsar', 'jalandhar'],
  Chandigarh: ['chandigarh'],
  Odisha: ['bhubaneswar', 'cuttack'],
  Bihar: ['patna'],
  Assam: ['guwahati'],
  Goa: ['goa', 'panaji', 'margao'],
  Uttarakhand: ['dehradun'],
  Jharkhand: ['ranchi', 'jamshedpur'],
  Chhattisgarh: ['raipur'],
};
const REGION = Object.fromEntries(Object.entries(STATES).flatMap(([state, cities]) => cities.map((c) => [c, state])));

/** The state a city is in ("Bengaluru" -> "Karnataka"); '' when not known. */
export const regionFor = (city) => REGION[String(city || '').trim().toLowerCase()] || '';

/** Plain text with line breaks -> simple HTML paragraphs (Google shows the description as HTML). */
export const descriptionHtml = (text) => String(text || '').trim().split(/\n\s*\n/).map((p) => `<p>${escHtml(p).replace(/\n/g, '<br>')}</p>`).join('');

/** "/co-logo/acme.webp?v=7" (a careers-page company's logo, served by nm7.si) -> the full address; else "". */
const ownLogo = (u, origin) => (/^\/co-logo\/[a-z0-9-]+\.webp(\?v=\d+)?$/.test(String(u || '')) ? `${origin}${u}` : '');
const webUrl = (u) => (/^https:\/\/[^\s"<>]+$/i.test(String(u || '')) ? String(u) : '');

/** Is this job open right now? (status active and its closing date, if any, not passed) */
export const jobIsOpen = (j, now = Date.now()) => Boolean(j) && j.status === 'active' && !(j.closesAt && j.closesAt <= now);

/** The JobPosting for an open job; null for a closed one (Google: take the markup off a job that has ended).
 * `now` given: a job past its closing date counts as closed too (the API marks it closed on its daily pass). */
export function jobPostingJsonLd(j, origin = ORIGIN, now = null) {
  if (!j || j.status !== 'active' || (now != null && !jobIsOpen(j, now))) return null;
  const org = { '@type': 'Organization', name: j.company.name };
  const site = j.company.website || j.aboutCompany?.website; // a careers-page company: its checked website
  if (webUrl(site)) org.sameAs = site;
  // a logo kept as a data: URL is not a crawlable image; a careers-page company's logo is on our own site
  const logo = webUrl(j.company.logo) || ownLogo(j.company.logo, origin);
  if (logo) org.logo = logo;
  const ld = {
    '@context': 'https://schema.org/',
    '@type': 'JobPosting',
    title: jobTitle(j),
    description: descriptionHtml(j.description),
    datePosted: iso(j.postedAt),
    employmentType: EMPLOYMENT[j.jobType] || 'FULL_TIME',
    hiringOrganization: org,
    identifier: { '@type': 'PropertyValue', name: 'Nm7', value: j.id },
    url: `${origin}/jobs/${j.slug}`,
    // applying needs an Nm7 account or the employer's own site: not a "direct apply" in Google's sense
    directApply: false,
  };
  if (j.closesAt) ld.validThrough = iso(j.closesAt);
  const places = (j.locations || []).map((city) => {
    const address = { '@type': 'PostalAddress', addressLocality: city };
    const region = regionFor(city);
    if (region) address.addressRegion = region;
    address.addressCountry = 'IN';
    return { '@type': 'Place', address };
  });
  if (places.length) ld.jobLocation = places.length === 1 ? places[0] : places;
  if (j.remote) {
    ld.jobLocationType = 'TELECOMMUTE';
    ld.applicantLocationRequirements = { '@type': 'Country', name: 'India' };
  }
  const s = j.salary;
  if (s && (s.min != null || s.max != null)) {
    const value = { '@type': 'QuantitativeValue', unitText: s.period === 'monthly' ? 'MONTH' : 'YEAR' };
    if (s.min != null && s.max != null && s.min !== s.max) Object.assign(value, { minValue: s.min, maxValue: s.max });
    else value.value = s.min ?? s.max;
    ld.baseSalary = { '@type': 'MonetaryAmount', currency: 'INR', value };
  }
  ld.experienceRequirements = MONTHS[j.experience]
    ? { '@type': 'OccupationalExperienceRequirements', monthsOfExperience: MONTHS[j.experience] }
    : 'no requirements';
  if (j.skills?.length) ld.skills = j.skills.join(', ');
  return ld;
}

/** What Google's rich result needs before it shows a job (used by the tests): missing or wrong field names. */
export function jobPostingProblems(ld) {
  const need = ['title', 'description', 'datePosted', 'hiringOrganization'];
  const out = need.filter((k) => !ld?.[k]);
  if (ld && !ld.jobLocation && ld.jobLocationType !== 'TELECOMMUTE') out.push('jobLocation');
  if (ld?.jobLocationType === 'TELECOMMUTE' && !ld.applicantLocationRequirements) out.push('applicantLocationRequirements');
  if (ld?.hiringOrganization && !ld.hiringOrganization.name) out.push('hiringOrganization.name');
  if (ld?.datePosted && Number.isNaN(Date.parse(ld.datePosted))) out.push('datePosted');
  if (ld?.validThrough && Number.isNaN(Date.parse(ld.validThrough))) out.push('validThrough');
  for (const p of [ld?.jobLocation].flat().filter(Boolean)) {
    if (p['@type'] !== 'Place' || p.address?.['@type'] !== 'PostalAddress') out.push('jobLocation.address');
    else if (!p.address.addressCountry) out.push('jobLocation.address.addressCountry');
  }
  if (ld?.baseSalary && (!ld.baseSalary.currency || !ld.baseSalary.value?.unitText)) out.push('baseSalary');
  return out;
}

/** Google's recommended fields that are missing (they help, but a job still shows without them). */
export function jobPostingWarnings(ld) {
  const out = ['employmentType', 'identifier', 'directApply'].filter((k) => ld?.[k] === undefined);
  if (ld && !ld.validThrough) out.push('validThrough');
  if (ld && !ld.baseSalary) out.push('baseSalary');
  for (const p of [ld?.jobLocation].flat().filter(Boolean)) {
    if (!p.address?.addressLocality) out.push('jobLocation.address.addressLocality');
    if (!p.address?.addressRegion) out.push('jobLocation.address.addressRegion');
  }
  return out;
}
