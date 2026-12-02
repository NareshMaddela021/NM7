// p2d: the match band and the one-line "why you match" on a signed-in job seeker's job card and job page, made from
// the match score's own parts (app/jobs/fit.py: skills found on the resume, the place, the experience), by rules only
// and with no call per card. It only says what the resume shows: skills it found, the job's city when it is one of
// the resume's, the level when the resume's years fit it. Plus the company-type tags the API sends when the type is
// known (never guessed). The words are in searchStrings.js (this page's chunk).

export const BANDS = [[85, 'best'], [70, 'strong'], [60, 'good'], [0, 'look']];

/** best (85+) · strong (70-84) · good (60-69) · look (below 60). */
export function matchBand(score) {
  const n = Number(score) || 0;
  return BANDS.find(([min]) => n >= min)[1];
}

/** "Your SQL and Power BI match; Hyderabad; 2-5 years", or '' when the score's parts have nothing good to say. */
export function whyLine(m, s, t) {
  if (!m) return '';
  const out = [];
  const found = m.found || [];
  if (found.length === 1) out.push(s('js.why.one', { a: found[0] }));
  else if (found.length > 1) out.push(s('js.why.two', { a: found[0], b: found[1] }));
  if (m.place === 'remote') out.push(s('js.why.remote'));
  else if (m.place === 'city' && m.city) out.push(m.city);
  if (m.experience === 'ok' && m.level && m.level !== 'not_stated') out.push(t(`jobs.exp.${m.level}`));
  return out.join('; ');
}

export const COMPANY_TYPES = ['mnc', 'startup', 'staffing', 'listed'];

/** The known tags in a fixed order (unknown values dropped). */
export const companyTags = (types) => COMPANY_TYPES.filter((k) => (types || []).includes(k));
