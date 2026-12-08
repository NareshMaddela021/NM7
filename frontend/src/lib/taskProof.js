// Hands-on task proof in learning paths: every task asks for one kind of proof, and a task can only be marked done
// once it has proof. The server checks the same rules (backend/app/seek/roadmap_proofs.py).
//
// Proof kinds: 'github' (a GitHub repo link), 'link' (any https link), 'file' (JPG, PNG or PDF up to 5 MB) and
// 'text' (a written answer of at least 40 words). Tasks in content/quizzes/<role>.json are {text, proof}; an old
// plain-string task is classified here with the same rules as scripts/paths/classify_task_proof.py (word
// boundaries, first match wins), and a test checks both give the same answer for every task.

const NUM = '(?:\\d+|one|two|three|four|five|six|seven|eight|nine|ten)';
export const PROOF_RULES = [
  ['github', /\b(?:code|codes|script|scripts|program|programs|api|apis|app|apps|repo|repos|repository)\b/],
  ['file', /\b(?:draw|drawing|drawings|sketch|sketches|diagram|diagrams|handwritten|on paper|by hand)\b/],
  ['link', /\b(?:design|designs|figma|canva|simulate|simulation|sheet|sheets|spreadsheet|spreadsheets|dashboard|dashboards|deck|decks|video|videos)\b/],
  ['text', new RegExp(`\\b(?:explain|write|describe|list|compare|in ${NUM} sentences)\\b`)],
];
export const PROOFS = ['github', 'file', 'link', 'text'];

/** The proof a task's wording asks for (first rule that matches; 'link' when none does). */
export function classifyTask(text) {
  const t = String(text || '').toLowerCase();
  for (const [proof, rx] of PROOF_RULES) if (rx.test(t)) return proof;
  return 'link';
}

/** A task from the content files: {text, proof}, also for an old plain string. */
export function normTask(t) {
  if (typeof t === 'string') return { text: t, proof: classifyTask(t) };
  const text = String(t?.text || '');
  return { text, proof: PROOFS.includes(t?.proof) ? t.proof : classifyTask(text) };
}

/* ---------- checks (the same on the server) ---------- */
export const MIN_WORDS = 40;
export const MAX_TEXT = 3000;
export const MAX_URL = 500;
export const MAX_FILE = 5 * 1024 * 1024;
export const FILE_TYPES = ['image/jpeg', 'image/png', 'application/pdf'];
export const GITHUB_RX = /^https:\/\/github\.com\/[A-Za-z0-9][A-Za-z0-9-]{0,38}\/[A-Za-z0-9._-]{1,100}(?:[/?#]\S*)?$/;

export const wordCount = (s) => String(s || '').trim().split(/\s+/).filter(Boolean).length;

export function isHttpsUrl(v) {
  const s = String(v || '').trim();
  if (!s || s.length > MAX_URL || /\s/.test(s)) return false;
  try {
    const u = new URL(s);
    return u.protocol === 'https:' && u.hostname.includes('.') && !u.username && !u.password;
  } catch { return false; }
}
export const isGithubUrl = (v) => GITHUB_RX.test(String(v || '').trim()) && String(v).trim().length <= MAX_URL;

/** '' when the value is good proof of this kind, else what to fix. */
export function proofError(kind, value) {
  const v = String(value || '').trim();
  if (kind === 'github') return isGithubUrl(v) ? '' : 'Add a GitHub repo link, for example https://github.com/you/project';
  if (kind === 'link') return isHttpsUrl(v) ? '' : 'Add a full https link, for example https://example.com/your-work';
  if (kind === 'text') {
    if (v.length > MAX_TEXT) return `Keep your answer under ${MAX_TEXT} characters.`;
    const n = wordCount(v);
    return n >= MIN_WORDS ? '' : `Write at least ${MIN_WORDS} words (${n} so far).`;
  }
  return 'Unknown proof.';
}

/** A file picked in the browser: JPG, PNG or PDF up to 5 MB (the server checks the bytes again). */
export function fileError(file) {
  if (!file) return 'Choose a file.';
  const typeOk = FILE_TYPES.includes(file.type) || /\.(jpe?g|png|pdf)$/i.test(file.name || '');
  if (!typeOk) return 'Add a JPG, PNG or PDF file.';
  if (file.size > MAX_FILE) return 'This file is over 5 MB. Add a smaller one.';
  if (!file.size) return 'This file is empty.';
  return '';
}

/* ---------- a task's saved state ---------- */

/** A task's saved value, also from before proofs ({done, github}): {done, proof, show, needsProof, github?}. */
export function normValue(v) {
  const x = v || {};
  let proof = x.proof && PROOFS.includes(x.proof.type) ? x.proof : null;
  let github;
  if (!proof && x.github) {
    const url = String(x.github).trim();
    if (isHttpsUrl(url)) proof = { type: isGithubUrl(url) ? 'github' : 'link', url };
    else github = url;
  }
  const done = !!x.done;
  return { done, proof, show: !!x.show && done && !!proof, needsProof: done && !proof, ...(github ? { github } : {}) };
}

/** 'none' (Not started), 'proof' (Proof added) or 'done' (Done). */
export const taskStatus = (v) => { const n = normValue(v); return n.done ? 'done' : n.proof ? 'proof' : 'none'; };
export const STATUS_LABEL = { none: 'Not started', proof: 'Proof added', done: 'Done' };
export const PROOF_LABEL = { github: 'GitHub link', link: 'Link', file: 'File', text: 'Written answer' };

/** "N of M done" for a step's tasks. */
export function stepTaskProgress(tasks, values, ids) {
  const m = tasks.length;
  const n = ids.filter((id) => normValue(values?.[id]).done).length;
  return { n, m, pct: m ? Math.round((100 * n) / m) : 0 };
}

export const fileSize = (b) => (b >= 1024 * 1024 ? `${(b / 1024 / 1024).toFixed(1)} MB` : `${Math.max(1, Math.round(b / 1024))} KB`);
