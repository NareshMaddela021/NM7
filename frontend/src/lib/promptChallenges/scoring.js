// nm7 Practice, Prompt challenges: the score of a prompt, worked out in the browser (no AI is ever called). The server
// works out the same score again before it saves a result or gives points (backend app/prompt_challenges/match.py is
// a line-by-line copy of this file; a test runs both on the same cases).
//
// Score out of 100 = checklist (75) + fewer tokens (25).
//   Checklist: 5 must-haves per challenge, 15 points each. A must-have is a list of concept groups: every group must
//   be found in the prompt, and a group is found when any one of its synonyms is. Matching ignores case, punctuation,
//   accents and word order, reads number words as digits (one -> 1) and compares light word stems, so "labels",
//   "label" and "labelled", or "summarise" and "summarize", match each other. A synonym of several words matches when
//   all its words appear close together (within its length + 3 words), in any order.
//   Fewer tokens: tokenPoints = round(25 x min(1, refTokens / tokens) x met / 5). Full 25 at or below the reference
//   prompt's token count, falling off smoothly (in proportion) as the prompt grows: 1.25x the reference keeps 20,
//   2x keeps 12.5. It is scaled by the share of must-haves met, so a tiny prompt that misses the point cannot collect
//   the token points. An empty prompt scores 0.
// Rounding is half up (floor(x + 0.5)) in both languages, so the browser and the server always agree.

export const MUST_HAVES = 5;
export const PER_MUST_HAVE = 15;
export const CHECKLIST_MAX = MUST_HAVES * PER_MUST_HAVE; // 75
export const TOKENS_MAX = 25;
export const PASS = 90; // the score that earns the points once and shows the reference prompt
export const WINDOW_EXTRA = 3; // a phrase of n words matches within n + 3 words

const NUMBERS = { one: '1', two: '2', three: '3', four: '4', five: '5', six: '6', seven: '7', eight: '8', nine: '9', ten: '10' };

/** A light, deterministic word stem (the same rules as match.py). */
export function stem(word) {
  let w = word;
  if (w.length <= 3 || /^[0-9]+$/.test(w)) return w;
  w = w.replace(/is(e|ed|es|ing|ation|ations)$/, 'iz$1'); // British -ise spellings read as -ize
  if (w.length > 4 && w.endsWith('ies')) w = `${w.slice(0, -3)}y`;
  else if (w.length > 4 && w.endsWith('ied')) w = `${w.slice(0, -3)}y`;
  else if (w.endsWith('ing') && w.length - 3 >= 3) w = w.slice(0, -3);
  else if (w.endsWith('ed') && !w.endsWith('eed') && w.length - 2 >= 3) w = w.slice(0, -2);
  else if (/(sses|xes|ches|shes|zes)$/.test(w)) w = w.slice(0, -2);
  else if (w.endsWith('ly') && w.length - 2 >= 4) w = w.slice(0, -2);
  else if (w.endsWith('s') && !/(ss|us|is)$/.test(w)) w = w.slice(0, -1);
  if (w.length >= 4 && w[w.length - 1] === w[w.length - 2] && !/[0-9]/.test(w[w.length - 1])) w = w.slice(0, -1);
  if (w.length >= 4 && w.endsWith('e')) w = w.slice(0, -1);
  return w;
}

/** The text as a list of word stems: accents and case dropped, anything but a-z and 0-9 is a space. */
export function words(text) {
  return String(text || '')
    .normalize('NFKD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, ' ')
    .trim()
    .split(' ')
    .filter(Boolean)
    .map((w) => stem(NUMBERS[w] || w));
}

/** Whether one synonym (one or more words) is in the prompt's stems. */
export function hasPhrase(stems, phrase) {
  const want = words(phrase);
  if (!want.length) return false;
  if (want.length === 1) return stems.includes(want[0]);
  const span = want.length + WINDOW_EXTRA;
  for (let s = 0; s < stems.length; s += 1) {
    if (!want.includes(stems[s])) continue;
    const win = stems.slice(s, s + span);
    if (want.every((w) => win.includes(w))) return true;
  }
  return false;
}

/** Whether a must-have is met: every concept group has at least one synonym in the prompt. */
export function meets(stems, mustHave) {
  const groups = mustHave.concepts || [];
  return groups.length > 0 && groups.every((g) => g.some((syn) => hasPhrase(stems, syn)));
}

export const half = (x) => Math.floor(x + 0.5);

/** The token part: 25 at or below the reference length, falling off as refTokens / tokens, scaled by met / 5. */
export function tokenPoints(tokens, refTokens, met) {
  const t = Number(tokens) || 0;
  if (t <= 0 || met <= 0) return 0;
  const ratio = Math.min(1, (Number(refTokens) || 1) / t);
  return half(TOKENS_MAX * ratio * (met / MUST_HAVES));
}

/** The full score of a prompt for a challenge: { score, checklist, tokenPoints, met: [ids], missed: [{id, text, hint}] }. */
export function scorePrompt(challenge, prompt, tokens) {
  const stems = words(prompt);
  const results = (challenge.mustHaves || []).map((m) => ({ ...m, ok: meets(stems, m) }));
  const met = results.filter((r) => r.ok).length;
  const checklist = met * PER_MUST_HAVE;
  const tp = tokenPoints(tokens, challenge.refTokens, met);
  return {
    score: checklist + tp,
    checklist,
    tokenPoints: tp,
    met: results.filter((r) => r.ok).map((r) => r.id),
    missed: results.filter((r) => !r.ok).map(({ id, text, hint }) => ({ id, text, hint })),
    results: results.map(({ id, text, hint, ok }) => ({ id, text, hint, ok })),
  };
}
