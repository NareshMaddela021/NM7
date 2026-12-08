// Written English (Nm7 Practice): the pieces the essay pages share. The server (backend/app/seek/essay) keeps the
// topics, the essays and the AI feedback, and counts the 3 AI checks per India day; the browser counts words and
// paragraphs as the person types, with the same rules as the server's basic checks (backend/app/seek/essay/checks.py).

export const MINUTES = 20;
export const TARGET = [200, 300];
export const LONG_SENTENCE = 35;
export const MAX_CHARS = 6000;
/** What the page says when no AI feedback could be made (no key, the AI is down): the basic checks show instead. */
export const FALLBACK = 'AI feedback will be added when available.';
export const PASTE_OFF = 'Paste is turned off in the test. Type your essay.';

const WORD = /[\p{L}\p{N}]+(?:['’.-][\p{L}\p{N}]+)*/gu;
const BULLET = /^\s*(?:[-*•>]|\d{1,2}[.)])\s+/;

export const wordCount = (text) => (String(text || '').match(WORD) || []).length;
export const paragraphCount = (text) => String(text || '').split(/\n+/).filter((p) => p.trim()).length;
export const bulletCount = (text) => String(text || '').split('\n').filter((l) => BULLET.test(l)).length;
export const longSentenceCount = (text) => String(text || '').split(/(?<=[.!?])\s+|\n+/).filter((s) => wordCount(s) > LONG_SENTENCE).length;

/** "180 words · aim for 200 to 300" style line parts, and whether the count is inside the target. */
export function wordsLine(n) {
  const [lo, hi] = TARGET;
  const unit = n === 1 ? 'word' : 'words';
  if (n < lo) return { text: `${n} ${unit}. Aim for ${lo} to ${hi}.`, ok: false };
  if (n > hi) return { text: `${n} ${unit}. Over ${hi}: cut what repeats.`, ok: false };
  return { text: `${n} ${unit}. Good length.`, ok: true };
}

/** The hints under the editor: paragraphs (required), bullets (discouraged), very long sentences. */
export function editorHints(text) {
  const out = [];
  const words = wordCount(text);
  if (!words) return out;
  const paras = paragraphCount(text);
  if (paras < 3) out.push(`${paras} ${paras === 1 ? 'paragraph' : 'paragraphs'}. Write at least 3: an opening, the body and a conclusion. Press Enter between paragraphs.`);
  if (bulletCount(text)) out.push('Write in full sentences and paragraphs, not bullet points.');
  if (longSentenceCount(text)) out.push(`Split sentences over ${LONG_SENTENCE} words into shorter ones.`);
  return out;
}

/** "2 of 3 left today" (the AI checks), or the fallback line when the AI is off. */
export function leftLine({ left, perDay, aiOn }) {
  if (aiOn === false) return FALLBACK;
  return `${left} of ${perDay ?? 3} left today`;
}

/** mm:ss for the practice timer. */
export function clock(seconds) {
  const s = Math.max(0, Math.round(Number(seconds) || 0));
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
}

/** Short words for an essay's state on the lists. */
export const STATE_NAME = {
  checked: 'AI feedback',
  saved: 'Saved, not checked',
  queued: 'Waiting for AI feedback',
  checking: 'Checking',
  basic: 'Basic checks',
};

/** The topics in their themes, in the server's order; `q` filters by words in the title or prompt. */
export function topicsByTheme(themes, topics, q = '') {
  const want = q.trim().toLowerCase();
  const hit = (t) => !want || `${t.title} ${t.prompt}`.toLowerCase().includes(want);
  return (themes || []).map((th) => ({ ...th, topics: (topics || []).filter((t) => t.theme === th.id && hit(t)) })).filter((g) => g.topics.length);
}
