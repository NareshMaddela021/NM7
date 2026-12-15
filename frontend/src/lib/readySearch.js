// Ready resumes for freshers: the samples (content/readyResumes.json, data only) and their search. Kept apart from
// lib/readyResumes.js (the steps and the resume) so the home page's ready resume cards load without the resume code.
import READY from '../content/readyResumes.json';

export const SAMPLES = READY.samples;
export const FILTERS = READY.filters;
export const sampleName = (s) => `${s.course} · ${s.spec}, Fresher`;
export const filterLabel = (k) => (FILTERS.find(([f]) => f === k) || [])[1] || '';

/* ---------- search ---------- */

export const norm = (s) => String(s || '').toLowerCase().replace(/&/g, ' and ').replace(/\./g, '').replace(/[^a-z0-9]+/g, ' ').trim();
const compact = (s) => norm(s).replace(/ /g, '');

const ALIASES = Object.fromEntries(Object.entries(READY.aliases).map(([k, v]) => [norm(k).replace(/ /g, ''), norm(v).split(' ')]));
const MULTI = Object.keys(READY.aliases).map(norm).filter((k) => k.includes(' ')).sort((a, b) => b.length - a.length);

/** The typed words, each with its spelled-out forms: "comp sci" -> [["compsci", "computer", "science"]]. */
export function queryWords(q) {
  let t = ` ${norm(q)} `;
  MULTI.forEach((k) => { t = t.split(` ${k} `).join(` ${k.replace(/ /g, '')} `); });
  return [...new Set(t.trim().split(' ').filter(Boolean))].map((w) => [w, ...(ALIASES[w] || [])]);
}

function editDistance(a, b, max) {
  if (Math.abs(a.length - b.length) > max) return max + 1;
  let prev = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i += 1) {
    const cur = [i];
    let best = i;
    for (let j = 1; j <= b.length; j += 1) {
      cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      best = Math.min(best, cur[j]);
    }
    if (best > max) return max + 1;
    prev = cur;
  }
  return prev[b.length];
}

/** How well one typed word matches a list of words: exact 3, start of a word 2, one or two typos 1, none 0. */
function wordScore(w, words, joined) {
  if (words.includes(w)) return 3;
  if (w.length >= 2 && words.some((x) => x.startsWith(w))) return 2;
  if (w.length >= 4 && joined && joined.includes(w)) return 2; // "bcom" in "bcomaccountingfinance"
  const max = w.length >= 7 ? 2 : w.length >= 5 ? 1 : 0; // "mech" is not a typo of "tech"
  if (max && words.some((x) => x.length >= 5 && editDistance(w, x, max) <= max)) return 1;
  return 0;
}

const fieldsOf = (s) => ({
  main: [s.course, s.spec, s.specLong, ...(s.keywords || [])].join(' '),
  more: [s.headline, filterLabel(s.filter), ...(s.subjects || [])].join(' '),
});

/** Every typed word must match somewhere; course, branch and job words count double; closest first. */
export function searchSamples(q, filter = 'all', list = SAMPLES) {
  const inFilter = list.filter((s) => filter === 'all' || s.filter === filter);
  const groups = queryWords(q);
  if (!groups.length) return inFilter;
  const typedCompact = compact(q);
  return inFilter.map((s) => {
    const f = fieldsOf(s);
    const main = norm(f.main).split(' '); const more = norm(f.more).split(' ');
    const mainJoined = compact(f.main);
    let score = 0;
    for (const forms of groups) {
      // the typed word or one of its spelled-out forms (all of a form's words) must match
      const best = Math.max(...[[forms[0]], forms.slice(1)].filter((g) => g.length).map((g) => {
        const each = g.map((w) => Math.max(wordScore(w, main, mainJoined) * 2, wordScore(w, more, '')));
        return each.every(Boolean) ? Math.min(...each) : 0;
      }));
      if (!best) return null; // a word that matches nothing
      score += best;
    }
    if (typedCompact.length >= 3 && (mainJoined.startsWith(typedCompact) || compact(s.course + s.spec).includes(typedCompact))) score += 4;
    return score > 0 ? { s, score } : null;
  }).filter(Boolean).sort((a, b) => b.score - a.score).map((x) => x.s);
}


/** The home page's search: the same search, plus any sample whose id holds the typed text ("btech-cse", "bsc"). */
export function searchWithId(q, filter = 'all') {
  const found = searchSamples(q, filter);
  const typed = compact(q);
  if (typed.length < 2) return found;
  const more = SAMPLES.filter((s) => (filter === 'all' || s.filter === filter) && !found.includes(s) && compact(s.id).includes(typed));
  return [...found, ...more];
}
