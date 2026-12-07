// One clean-up for everything copied between a resume and the Job Profile ("Copy from one of my resumes", "Upload my
// old resume", "Import from photos" and "Fill these into my resume"), so every path gets the same rules:
// - skills split on commas and semicolons only (a line break inside a skill is a space), trailing full stops go,
//   "PostgreSQL. JSON" is two skills, duplicates go (case and punctuation ignored, the first spelling stays);
// - skill categories keep the resume's own names; same-name categories merge (case and spaces ignored);
// - "Present", "Current", "Till date", "Now", "Ongoing" end dates mean "I currently work here" with no end date;
// - separators and spaces are trimmed at both ends of text fields; email and link case is never changed;
// - a 10-digit Indian mobile is kept as "+91 98765 43210"; other numbers are left as they are;
// - template placeholders ("[Company Name]", "Your Name", lorem ipsum, example.com emails, 98XXX XXXXX) are skipped in
//   what is copied into the profile (the profile's own typed fields going into a resume are never dropped).
// The backend has the same rules for what it reads (backend/app/core/profile_norm.py).
import { DEFAULT_SKILL_GROUPS } from '../pages/builder/schema';
import { findDates } from './import/dates';
import { isPhone, showPhone } from './phone';

/* ---------- text ---------- */
const EDGE = /^[\s·|\-–—,;:•]+|[\s·|\-–—,;:•]+$/g;
/** One-line text: spaces collapsed, separators (· | - – — , ; :) and spaces trimmed at both ends. */
export const cleanText = (v) => (typeof v === 'string' ? v.replace(/\s+/g, ' ').replace(EDGE, '') : '');
/** Email and link fields: spaces and stray separators at the ends only. The case is never changed. */
export const cleanContact = (v) => (typeof v === 'string' ? v.replace(/\s+/g, '').replace(/^[,;|·]+|[,;|·.]+$/g, '') : '');

/* ---------- template placeholders ---------- */
const BRACKETS = /\[[^\]\n]*[A-Za-z][^\]\n]*\]/; // "[Company Name]", "[Your City]"
const LOREM = /\blorem\s+ipsum\b/i;
const YOUR = /\byour\s+(?:full\s+)?(?:name|e-?mail|phone(?:\s+number)?|mobile|company(?:\s+name)?|city|address|job\s+title|college|university|school)\b/i;
const SAMPLE_EMAIL = /@example\.com\b/i;
const SAMPLE_PHONE = /(?:^|[^A-Za-z])\d*[Xx]{3,}(?![A-Za-z])/; // "98XXX XXXXX", "+91 XXXXX XXXXX"
const SAMPLE_PHONE_IN_TEXT = /\b\d{2,5}[Xx]{3,}\b|\b[Xx]{5}\s?[Xx]{5}\b/;
/** A template's placeholder or sample value. `line` (default): a one-line field, all rules; `text`: a paragraph, where
 * only brackets, lorem ipsum and sample emails / phones count (so "your company" in a sentence stays). */
export function isPlaceholder(v, kind = 'line') {
  const s = typeof v === 'string' ? v : '';
  if (!s.trim()) return false;
  if (BRACKETS.test(s) || LOREM.test(s) || SAMPLE_EMAIL.test(s)) return true;
  return kind === 'text' ? SAMPLE_PHONE_IN_TEXT.test(s) : YOUR.test(s) || SAMPLE_PHONE.test(s);
}
/** A paragraph without its placeholder lines (and its lines' trailing spaces). */
export function cleanParagraph(v) {
  if (typeof v !== 'string') return '';
  return v.replace(/\r/g, '').split('\n').filter((l) => !isPlaceholder(l, 'text')).map((l) => l.replace(/\s+$/, '')).join('\n').replace(/\n{3,}/g, '\n\n').trim();
}

/* ---------- comparing ---------- */
/** The same value however it is written: case, spaces and punctuation ignored ("FastAPI." = "fastapi", "Node.js" =
 * "NodeJS"). + and # count, so C, C++ and C# stay three skills. */
export function normKey(v) {
  const s = cleanText(String(v ?? '')).toLowerCase().normalize('NFKD');
  const k = s.replace(/[^\p{L}\p{N}+#]/gu, '');
  return k || s;
}

/* ---------- dates ---------- */
const NOW_RE = /^(?:present|current(?:ly)?(?:\s+working)?|till\s*(?:date|now)|to\s*date|now|ongoing|continuing)$/i;
/** "Present", "Current", "Till date", "Now", "Ongoing" (any case). */
export const isPresent = (v) => typeof v === 'string' && NOW_RE.test(cleanText(v).replace(/\.$/, ''));

/* ---------- phone ---------- */
/** A 10-digit Indian mobile (6-9, with or without +91 / 91 / 0 in front) as "+91 98765 43210"; anything else as it
 * was (trimmed). A sample number ("98XXX XXXXX") is dropped. */
/** A made-up number: one digit repeated ("77777 77777") or counting up ("12345 67890"), with or without +91 / 0. */
export function isSamplePhone(v) {
  const d = String(v || '').replace(/\D/g, '');
  if (d.length < 10) return false;
  const ten = d.slice(-10);
  return /^(\d)\1{9}$/.test(ten) || '01234567890123456789'.includes(ten);
}
export const normPhone = (v) => (isPlaceholder(v) || isSamplePhone(v) ? '' : plusIndia(v));
function plusIndia(v) {
  const s = typeof v === 'string' ? v.trim() : '';
  return isPhone(s) ? showPhone(s) : s;
}

/* ---------- skills ---------- */
const BULLET = /^[•\u25CF\u25AA\u25A0\u25E6\u2023\-*\u27A2\u27A4\u2713\u2714\u25BA\u25B6\u25C6\u25C7\u25A1\u2756·]\s*/;
/** "Languages: Python, SQL" -> ['Languages', 'Python, SQL']. The name has at most 5 words; "Scikit-learn" is not one. */
export function categoryLine(text) {
  const m = String(text || '').replace(BULLET, '').match(/^([A-Za-z][A-Za-z0-9 /&+().]{1,40}?)\s*(?::|\s[–—-]\s)\s*(.*)$/);
  if (!m || m[1].trim().split(/\s+/).length > 5) return null;
  return [m[1].trim(), m[2].trim()];
}

/**
 * Lines of a skills section -> logical lines. In a comma (or semicolon) list a line break is a space: the line was
 * wrapped ("Machine" + "Learning"), unless the next line is a bullet or a new "Category: ..." line (a line ending in a
 * comma just goes on after it). Lines with no comma or semicolon anywhere are a one-skill-per-line list and stay apart.
 */
export function joinSkillLines(lines) {
  const rows = (lines || []).map((raw) => String(raw || '').replace(/\s+/g, ' ').trim()).filter(Boolean);
  const commaList = rows.some((t) => /[,;]/.test(t));
  const out = [];
  rows.forEach((t) => {
    const range = findDates(t);
    const fresh = BULLET.test(t) || categoryLine(t) || (range && !range.single);
    if (!out.length || fresh || !commaList) out.push(t);
    else out[out.length - 1] = `${out[out.length - 1]} ${t}`;
  });
  return out;
}

const ABBR = new Set(['e.g', 'i.e', 'etc', 'vs', 'viz', 'approx', 'no', 'dr', 'mr', 'ms', 'mrs', 'jr', 'sr', 'st']);
/** Splits at depth 0 (a comma inside brackets stays: "Python (Pandas, NumPy)"). */
function splitTop(s) {
  const out = [];
  let depth = 0;
  let cur = '';
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (c === '(' || c === '[' || c === '{') depth += 1;
    else if ((c === ')' || c === ']' || c === '}') && depth > 0) depth -= 1;
    if (depth === 0 && (c === ',' || c === ';')) { out.push(cur); cur = ''; continue; }
    // "PostgreSQL. JSON": a full stop, a space and a capital is a separator; "Node.js", "ASP.NET", "e.g. Python" are not
    if (depth === 0 && c === '.' && /^\s+[A-Z]/.test(s.slice(i + 1))) {
      const word = (cur.match(/([A-Za-z.]+)$/) || [''])[0];
      if (word.length >= 2 && !word.includes('.') && !ABBR.has(word.toLowerCase())) { out.push(cur); cur = ''; continue; }
    }
    cur += c;
  }
  out.push(cur);
  return out;
}
const tidySkill = (s) => cleanText(s.replace(BULLET, '')).replace(/\.+$/, '').replace(EDGE, '');
/** A skills value (one category) -> its skills, in order, once each, without placeholders. */
export function splitSkillText(value) {
  const text = joinSkillLines(String(value || '').replace(/\r/g, '').split('\n')).join(', ');
  return dedupeSkills(splitTop(text).map(tidySkill).filter((s) => s && s.length <= 80 && !isPlaceholder(s)));
}
/** Keeps the first spelling of each skill (case and punctuation ignored). */
export function dedupeSkills(list, seen = new Set()) {
  const out = [];
  for (const s of list || []) {
    const t = typeof s === 'string' ? tidySkill(s) : '';
    const k = normKey(t);
    if (!k || seen.has(k)) continue;
    seen.add(k);
    out.push(t);
  }
  return out;
}

/* ---------- skill categories ---------- */
const DEFAULT_LABEL = Object.fromEntries(DEFAULT_SKILL_GROUPS.map((g) => [g.id, g.label]));
/** A category name compared without case and spaces. */
export const labelKey = (v) => cleanText(String(v || '')).toLowerCase().replace(/\s+/g, '');
/** The names a category answers to: its own, and for a builder default ("Soft Skills / Domains") its first part too. */
function labelKeys(label) {
  const keys = [labelKey(label)];
  if (Object.values(DEFAULT_LABEL).some((l) => labelKey(l) === keys[0]) && label.includes(' / ')) keys.push(labelKey(label.split(' / ')[0]));
  return keys.filter(Boolean);
}
const isDefaultLabel = (g) => !cleanText(g?.label) || labelKey(g.label) === labelKey(DEFAULT_LABEL[g.id]);
// a builder category kept or only shortened ("Core" for "Core Technologies / Languages"), not given another meaning
const sameMeaning = (x) => isDefaultLabel(x) || labelKey(DEFAULT_LABEL[x.id]).startsWith(labelKey(x.label));
/** The group in `groups` that `g` belongs to: the same name (case and spaces ignored), or the same builder category
 * when `g` kept the builder's name and the other was not renamed to something else. Never by id alone: a resume's
 * 4th category renamed "Tools" is not "Soft Skills". */
export function findGroup(groups, g) {
  const want = labelKeys(cleanText(g?.label || ''));
  const byName = want.length && groups.find((x) => labelKeys(cleanText(x.label || '')).some((k) => want.includes(k)));
  if (byName) return byName;
  if (g?.id && DEFAULT_LABEL[g.id] && isDefaultLabel(g)) return groups.find((x) => x.id === g.id && sameMeaning(x)) || null;
  return null;
}
/** Skill groups as they are, cleaned: names trimmed, same-name groups merged, skills split and deduped (a skill
 * listed under two categories stays under the first). Nothing is moved to another category. */
export function normSkillGroups(groups) {
  const out = [];
  const seen = new Set();
  (Array.isArray(groups) ? groups : []).forEach((g) => {
    if (!g || typeof g !== 'object' || isPlaceholder(g.label || '')) return;
    const skills = dedupeSkills(splitSkillText(g.value), seen);
    const label = cleanText(g.label || '');
    const into = findGroup(out, { ...g, label });
    if (into) { if (skills.length) into.value = [into.value, ...skills].filter(Boolean).join(', '); return; }
    out.push({ ...g, label, value: skills.join(', ') });
  });
  return out;
}

/* ---------- entries ---------- */
// What names an entry: a placeholder here skips the whole entry. The same fields say whether two entries are the same.
export const IDENT = { exp: ['role', 'company'], intern: ['role', 'company'], proj: ['title'], edu: ['institution', 'degree'], certs: ['name'], ach: ['title'], langs: ['name'], extra: ['title'] };
const NOW_FLAG = { exp: 'current', intern: 'current', edu: 'current', proj: 'ongoing' };
const PARAGRAPH = new Set(['description', 'summary']);
const CONTACT_KEYS = new Set(['url', 'email', 'linkedin', 'github', 'portfolio', 'website']);

/** The key that says two entries are the same ("only add what the profile doesn't have"). */
export const entryKey = (kind, x) => (IDENT[kind] || []).map((k) => normKey(x?.[k])).join('|');

/** One entry cleaned; null when it is a template placeholder. */
export function normEntry(kind, x) {
  if (!x || typeof x !== 'object') return null;
  if ((IDENT[kind] || []).some((k) => isPlaceholder(x[k]))) return null;
  const out = { ...x };
  Object.entries(out).forEach(([k, v]) => {
    if (typeof v === 'string') {
      if (PARAGRAPH.has(k) || v.includes('\n')) out[k] = cleanParagraph(v);
      else if (CONTACT_KEYS.has(k)) out[k] = isPlaceholder(v) ? '' : cleanContact(v);
      else out[k] = isPlaceholder(v) ? '' : cleanText(v);
    } else if (k === 'links' && Array.isArray(v)) {
      out[k] = v.filter((l) => l && typeof l === 'object').map((l) => ({ ...l, url: cleanContact(l.url || ''), label: cleanText(l.label || '') })).filter((l) => l.url && !isPlaceholder(l.url));
    } else if (k === 'courses' && Array.isArray(v)) {
      out[k] = dedupeSkills(v.map((c) => cleanText(String(c || ''))).filter((c) => c && !isPlaceholder(c)));
    }
  });
  const flag = NOW_FLAG[kind];
  if (flag) {
    // "Aug 2026 - Present" read whole into the start date
    const range = typeof out.from === 'string' && !out.to ? findDates(out.from) : null;
    if (range && !range.single) { out.from = range.from || out.from; out.to = range.to; if (range.current) out[flag] = true; }
    if (isPresent(out.to)) { out.to = ''; out[flag] = true; }
    if (out[flag] === true) out.to = '';
  }
  return out;
}
/** A list of entries cleaned, placeholders dropped. */
export const normList = (kind, list) => (Array.isArray(list) ? list : []).map((x) => normEntry(kind, x)).filter(Boolean);

/* ---------- contact ---------- */
const PERSONAL_TEXT = ['name', 'headline', 'location', 'level'];
/** Name / headline / email / phone / city cleaned (email case kept; an Indian mobile gets +91). `samples: false` for
 * the profile's own fields going into a resume: they are trimmed and get +91, but what the person typed in their
 * profile is never thrown away as a "sample". */
export function normPersonal(p, { samples = true } = {}) {
  const out = { ...(p || {}) };
  const drop = (v) => samples && isPlaceholder(v);
  PERSONAL_TEXT.forEach((k) => { if (k in out) out[k] = drop(out[k]) ? '' : cleanText(out[k]); });
  if ('email' in out) out.email = drop(out.email) || (samples && /^your[._-]?(?:name|email|mail)@/i.test(out.email || '')) ? '' : cleanContact(out.email);
  if ('phone' in out) out.phone = samples ? normPhone(out.phone) : plusIndia(out.phone);
  return out;
}
/** Links cleaned (case kept); `samples: false` keeps sample-looking ones (the profile's own). */
export const normLinks = (links, { samples = true } = {}) => Object.fromEntries(Object.entries(links || {}).map(([k, v]) => [k, typeof v === 'string' && !(samples && isPlaceholder(v)) ? cleanContact(v) : '']));
/** Other one-line fields (Personal information). */
export const normFields = (o) => Object.fromEntries(Object.entries(o || {}).map(([k, v]) => [k, typeof v === 'string' ? (isPlaceholder(v) ? '' : v.includes('\n') ? cleanParagraph(v) : cleanText(v)) : v]));

/* ---------- inputs ---------- */
/** Props for an email or link box: phone keyboards must not capitalise the first letter ("Test.user@..."). */
export function contactInputProps(type) {
  if (type === 'email') return { type: 'email', inputMode: 'email', autoCapitalize: 'none', autoCorrect: 'off', spellCheck: false };
  if (type === 'url') return { type: 'url', inputMode: 'url', autoCapitalize: 'none', autoCorrect: 'off', spellCheck: false };
  return {};
}
