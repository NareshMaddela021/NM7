// Ready resumes for freshers: the samples (content/readyResumes.json, data only), the search, the four steps' answers
// (pre-filled from the Job Profile, which is only ever read) and the resume made from a sample plus those answers.
// Guide text the person did not replace (the template's career objective, its project) is kept and marked as sample
// (lib/readySample.js).
import READY from '../content/readyResumes.json';
import { TEMPLATE_PRESETS } from '../pages/builder/design';
import { emptyResume, EXP_LEVELS, splitList } from '../pages/builder/schema';
import { cleanText, dedupeSkills, normKey, splitSkillText } from './profileNormalize';
import { sampleKey } from './readySample';
import { isPhone, maskPhone, showPhone } from './phone';

export const SAMPLES = READY.samples;
export const FILTERS = READY.filters;
export const COMMON_HOBBIES = READY.commonHobbies;
export const READY_DECLARATION = READY.declaration;
export const MAX_HOBBIES = 4;
export const SUBTITLE = 'Pick your course, add your details, and your resume is ready in 2 minutes.';
export const SEARCH_HINT = 'Search your course or job, e.g. B.Com, ECE, Accounts, Data Analyst';
export const NO_RESULT = 'No ready resume for this course yet. Start from scratch or use your Job Profile.';
export const READ_NOTE = 'Read every line. Change or delete anything that isn’t true for you.';

export const sampleName = (s) => `${s.course} · ${s.spec}, Fresher`;
export const sampleById = (id) => SAMPLES.find((s) => s.id === id) || null;
export const filterLabel = (k) => (FILTERS.find(([f]) => f === k) || [])[1] || '';
export const BRACKETS = /\[[^\]]*\]/;
export const hasBrackets = (s) => BRACKETS.test(String(s || ''));
/** Diploma after 10th: the school step asks for SSC (Class 10) only, no Class 12. */
export const sscOnly = (s) => (s?.class12Streams || []).includes('SSC (10th)');
export const projectLabel = (s) => s?.projectLabel || 'Project';
export const internshipLabel = (s) => s?.internshipLabel || 'Internship';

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

/* ---------- the person's answers (the four steps) ---------- */

// Every answer starts from the person's Job Profile where it has one (else from the account, else empty). The Job
// Profile is only read here: nothing in the ready resume flow ever writes it. Changing a value changes it for this
// resume only.
export const MAX_STRENGTHS = 5;
export const FRESHER = EXP_LEVELS[0];
/** A fresher template: every ready resume is one unless its data says another level (a sample's optional `level`). */
export const isFresherSample = (s) => !t(s?.level) || /fresher/i.test(s.level);
/** At most this many Job Profile skills can be ticked (suggestions; they print under "Other skills"). */
export const MAX_SKILL_PICKS = 10;
/** The weakness answer: kept with this resume (its record, outside the resume content) for mock interview practice
 * only. Never printed: not in the resume data, the preview, the PDF or the Word file. */
export const WEAKNESS_PURPOSE = 'mock_interview';
export const WEAKNESS_MAX = 500;

/** A LinkedIn profile address: linkedin.com/in/<handle>, with or without https:// and www. */
export const LINKEDIN_RE = /^(https?:\/\/)?(www\.|[a-z]{2}\.)?linkedin\.com\/in\/[A-Za-z0-9\-_%.]{2,100}\/?$/i;
export const linkedinOk = (v) => LINKEDIN_RE.test(String(v || '').trim());
export const GITHUB_RE = /^(https?:\/\/)?(www\.)?github\.com\/[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})\/?$/i;
export const githubOk = (v) => !String(v || '').trim() || GITHUB_RE.test(String(v).trim());
export const websiteOk = (v) => { const u = String(v || '').trim(); return !u || /^(https?:\/\/)?[a-z0-9-]+(\.[a-z0-9-]+)+(\/\S*)?$/i.test(u); };
export const EMAIL_OK = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

const t = (v) => String(v ?? '').trim();
const lc = (v) => t(v).toLowerCase();
const year = (v) => (String(v || '').match(/(19|20)\d{2}/) || [''])[0];
const pctOf = (v) => (String(v || '').match(/\d{1,3}(\.\d+)?/) || [''])[0];
const uniq = (xs) => { const seen = new Set(); return xs.filter((x) => { const k = lc(x); if (!k || seen.has(k)) return false; seen.add(k); return true; }); };
const on = (x) => x && !x.off;

/** "a, b (c, d), e" -> ["a", "b (c, d)", "e"]: commas inside brackets stay with their skill. */
export function splitChips(v) {
  const out = []; let cur = ''; let depth = 0;
  for (const ch of String(v || '')) {
    if (ch === '(') depth += 1;
    if (ch === ')') depth = Math.max(0, depth - 1);
    if (ch === ',' && !depth) { out.push(cur); cur = ''; } else cur += ch;
  }
  out.push(cur);
  return out.map((x) => x.trim()).filter(Boolean);
}
/** The template's skills as chips, by category: [{ label, items }]. */
export const skillChips = (s) => (s?.skills || []).map((g) => ({ label: g.label, items: splitChips(g.value) }));
export const skillKey = (label, item) => `${lc(label)}|${lc(item)}`;

const SCHOOL12 = /class\s*(12|xii)|12th|intermediate|\binter\b|hsc|puc|senior secondary|\+2/i;
const SCHOOL10 = /class\s*(10|x)\b|10th|ssc|matric|secondary school|sslc/i;
const schoolOf = (e) => { const k = `${e?.degree || ''} ${e?.field || ''}`; return SCHOOL12.test(k) ? 12 : SCHOOL10.test(k) ? 10 : 0; };
const firstLine = (v) => String(v || '').split('\n').map((x) => x.trim().replace(/^[•\-*]\s*/, '')).find(Boolean) || '';

/* ---------- Job Profile skills as suggestions ---------- */
const wordsOf = (x) => cleanText(x).split(/\s+/).filter(Boolean);
const oneWord = (x) => wordsOf(x).length === 1;
/** A skill's name without its bracket part, compared without case and punctuation: "Python (basics)" -> "python". */
export const skillBase = (x) => normKey(String(x || '').replace(/\s*[([][^)\]]*[)\]]/g, ' '));

/**
 * The Job Profile's skills the template does not already have, cleaned, as suggestions (never ticked to start with):
 * - split and tidied with lib/profileNormalize: no trailing full stops, "FastAPI." and "FastAPI" are one skill;
 * - a skill the template covers goes, compared on the name without its bracket part ("Python" = "Python (basics)");
 * - fragments of old copies: adjacent one-word skills that together make a multi-word skill the profile also has
 *   ("Machine", "Learning" next to "Machine Learning") are joined back, and a one-word skill that is a word of a
 *   multi-word skill the profile has ("Data" with "Data Visualization") goes. Other one-word skills stay as they are.
 */
export function profileSkillSuggestions(s, profile) {
  const raw = ((profile || {}).skillGroups || []).filter(on).flatMap((g) => splitSkillText(g.value));
  const multi = new Map(raw.filter((x) => !oneWord(x)).map((x) => [normKey(x), x]));
  const joined = [];
  for (let i = 0; i < raw.length;) {
    let hit = null;
    for (let j = i + 2; j <= raw.length && oneWord(raw[j - 1]) && oneWord(raw[i]); j += 1) {
      const full = multi.get(normKey(raw.slice(i, j).join(' ')));
      if (full) hit = [full, j]; // the longest run wins
    }
    if (hit) { joined.push(hit[0]); i = hit[1]; } else { joined.push(raw[i]); i += 1; }
  }
  const list = dedupeSkills(joined);
  const partOf = new Set(list.filter((x) => !oneWord(x)).flatMap((x) => wordsOf(x).map(normKey)));
  const tpl = skillChips(s).flatMap((g) => g.items);
  const tplKeys = new Set([...tpl.map(normKey), ...tpl.map(skillBase)]);
  return list.filter((x) => !(oneWord(x) && partOf.has(normKey(x))) && !tplKeys.has(normKey(x)) && !tplKeys.has(skillBase(x)));
}

/** The answers, pre-filled from the Job Profile (normalized, read only) and the account. */
export function readyAnswers(s, profile = null, account = {}) {
  const p = profile || {};
  const per = p.personal || {};
  const links = p.links || {};
  const edu = (p.edu || []).filter(on);
  const college = edu.find((e) => !schoolOf(e) && (t(e.institution) || t(e.degree))) || {};
  const school = (n) => { const e = edu.find((x) => schoolOf(x) === n); return e ? { board: t(e.field) || t(e.institution), year: year(e.to || e.from), pct: pctOf(e.grade) } : { board: '', year: '', pct: '' }; };
  const proj = (p.proj || []).find((x) => on(x) && t(x.title));
  const intern = (p.intern || []).find((x) => on(x) && (t(x.role) || t(x.company)));
  const work = proj ? { kind: 'project', title: t(proj.title), line: firstLine(proj.description) }
    : intern ? { kind: 'internship', title: [t(intern.role), t(intern.company)].filter(Boolean).join(', '), line: firstLine(intern.description) }
      : { kind: 'project', title: '', line: '' };
  const summary = (p.summaries || []).find((x) => on(x) && t(x.text));
  const anyDegree = /^any/i.test(s?.course || '');
  return {
    name: t(per.name) || t(account.name), email: t(per.email) || t(account.email), phone: maskPhone(per.phone || account.phone),
    city: t(per.location), level: isFresherSample(s) ? FRESHER : t(per.level) || t(account.level) || FRESHER, // a fresher template starts as Fresher
    linkedin: t(links.linkedin), github: t(links.github), portfolio: t(links.portfolio),
    college: t(college.institution), degree: t(college.degree) || (anyDegree ? '' : s.course), branch: t(college.field) || (s.spec === 'Any' ? '' : s.spec),
    from: year(college.from), to: year(college.to), expected: !!college.current, grade: t(college.grade),
    c12: school(12), c10: school(10), schoolSkip: false,
    // the Job Profile's other skills are suggestions (skillsSuggest), ticked into skillsPicked; skillsOwn: typed here
    skillsOff: [], skillsSuggest: profileSkillSuggestions(s, p), skillsPicked: [], skillsOwn: [],
    work,
    certs: uniq((p.certs || []).filter(on).map((c) => t(c.name))),
    hobbies: uniq(splitList(p.hobbies)).slice(0, MAX_HOBBIES),
    strengths: uniq(splitList(p.strengths)).slice(0, MAX_STRENGTHS),
    // the career objective starts as the template's (sample text until edited: summary null = untouched); with a profile
    // summary, "Use my Job Profile summary instead" sets summaryFrom 'profile' (profileEdit: its edits, null = as it is)
    summary: null, summaryFrom: 'template', profileSummary: summary ? t(summary.text) : null, profileEdit: null,
    weakness: '',
  };
}

/** The template's career objective, with the person's degree and branch where the template names its own: "B.Com
 * (Accounting & Finance)" or "B.Tech Electronics and Communication Engineering" (the long form only changes when their
 * degree or branch is not the template's, so "ECE" does not shorten the template's wording). */
export function objectiveOf(s, a) {
  const deg = t(a?.degree) || s.course; const br = t(a?.branch) || s.spec;
  const out = s.objective.replace(`${s.course} (${s.spec})`, `${deg} (${br})`);
  const same = normKey(deg) === normKey(s.course) && [s.spec, s.specLong].some((x) => x && normKey(x) === normKey(br));
  return same || !s.specLong || s.spec === 'Any' ? out : out.replace(`${s.course} ${s.specLong}`, `${deg} ${br}`);
}
/** The career objective that prints: the Job Profile summary when chosen, else the template's (or its edit). */
export function summaryOf(s, a) {
  if (a?.summaryFrom === 'profile' && a.profileSummary != null) return t(a.profileEdit ?? a.profileSummary);
  return a?.summary == null ? objectiveOf(s, a) : t(a.summary);
}

/* ---------- the resume ---------- */

const lines = (xs) => (xs || []).map((x) => String(x || '').trim()).filter(Boolean).join('\n');
const month = (y) => (/^\d{4}$/.test(String(y || '').trim()) ? `${String(y).trim()}-05` : String(y || '').trim());
const today = () => { const d = new Date(); return `${String(d.getDate()).padStart(2, '0')}/${String(d.getMonth() + 1).padStart(2, '0')}/${d.getFullYear()}`; };
const phoneOf = (p) => {
  const v = t(p); if (!v) return '';
  if (isPhone(v)) return showPhone(v);
  return v.startsWith('+') ? v : `+91 ${v.replace(/^0+/, '')}`;
};
const pct = (v) => (t(v) ? `${t(v).replace(/%$/, '')}%` : '');
const blankEntry = { tagline: '', type: 'Academic / Research', status: 'Completed', from: '', to: '', ongoing: false, tech: '', links: [] };

/** The resume (builder data) from a sample and the answers. Never holds the weakness answer (see readyRecord). */
export function readyResume(s, a) {
  const d = emptyResume();
  const name = t(a.name); const city = t(a.city);
  d.personal = { ...d.personal, name, headline: s.headline, email: t(a.email), phone: phoneOf(a.phone), location: city, level: a.level || FRESHER };
  d.links = { ...d.links, linkedin: t(a.linkedin), github: t(a.github), portfolio: t(a.portfolio) };
  const objective = objectiveOf(s, a);
  d.summary = summaryOf(s, a);
  const sampleLeft = [sampleKey('summary', objective)];
  const edu = [{
    institution: t(a.college), degree: t(a.degree), field: t(a.branch),
    from: month(a.from), to: month(a.to), current: !!a.expected, grade: t(a.grade), courses: s.subjects || [],
  }];
  const c12 = a.c12 || {}; const c10 = a.c10 || {};
  if (!a.schoolSkip && !sscOnly(s) && (t(c12.board) || t(c12.year) || t(c12.pct))) edu.push({ institution: '', degree: 'Class 12', field: t(c12.board), from: '', to: month(c12.year), current: false, grade: pct(c12.pct) });
  if (!a.schoolSkip && (t(c10.board) || t(c10.year) || t(c10.pct))) edu.push({ institution: '', degree: sscOnly(s) ? 'SSC (Class 10)' : 'Class 10', field: t(c10.board), from: '', to: month(c10.year), current: false, grade: pct(c10.pct) });
  d.edu = edu;
  const off = new Set(a.skillsOff || []);
  d.skillGroups = skillChips(s).map((g, i) => ({ id: `ready${i}`, label: g.label, value: g.items.filter((x) => !off.has(skillKey(g.label, x))).join(', ') })).filter((g) => g.value);
  const own = uniq([...(a.skillsPicked || []).slice(0, MAX_SKILL_PICKS), ...(a.skillsOwn || [])]); // only ticked suggestions print
  if (own.length) d.skillGroups.push({ id: 'readyown', label: d.skillGroups.length ? 'Other skills' : 'Skills', value: own.join(', ') });
  const w = a.work || {};
  d.proj = []; d.exp = [];
  if (t(w.title) && w.kind === 'internship') {
    d.exp = [{ company: '', role: t(w.title), employmentType: 'Internship', location: '', from: '', to: '', current: false, description: t(w.line), links: [] }];
  } else if (t(w.title)) {
    d.proj = [{ ...blankEntry, title: t(w.title), description: t(w.line) }];
  } else if (s.project?.title) { // nothing of their own: the template's project stays as a guide, marked as sample
    const guide = { ...blankEntry, title: s.project.title, description: lines(s.project.lines) };
    d.proj = [guide];
    sampleLeft.push(sampleKey('proj', guide));
  }
  d.certs = uniq(a.certs || []).map((nm) => ({ name: nm, issuer: '', issueDate: '', expiryDate: '', credentialId: '', noExpiry: false, links: [] }));
  d.ach = [];
  d.hobbies = uniq(a.hobbies || []).slice(0, MAX_HOBBIES).join(', ');
  d.strengths = uniq(a.strengths || []).slice(0, MAX_STRENGTHS).join(', ');
  d.langs = [];
  d.decl = { text: READY_DECLARATION, place: city, date: today(), name };
  d.hidden = { strengths: !d.strengths, pinfo: true, langs: true, hobbies: !d.hobbies, decl: false, ...(d.exp.length ? {} : { exp: true }) };
  d.order = ['summary', 'edu', 'skills', 'proj', 'exp', 'certs', 'ach', 'hobbies', 'strengths', 'decl'];
  d.titles = { summary: 'Career Objective', exp: internshipLabel(s), proj: projectLabel(s) };
  d.design = { ...TEMPLATE_PRESETS.fresher.design, preset: 'fresher', coursesLabel: 'Key subjects' };
  d.sampleLeft = sampleLeft;
  return d;
}

/** What is saved in My resumes: the resume content, and (outside it) the weakness for mock interviews, if given. */
export function readyRecord(s, a) {
  const weakness = t(a.weakness).slice(0, WEAKNESS_MAX);
  return { data: readyResume(s, a), prep: weakness ? { weakness, purpose: WEAKNESS_PURPOSE } : null };
}

/* ---------- the Sai Varsha preview in the list ---------- */

// The made-up details for one sample: its own demoFills first, then neutral ones from its own course, then the shared
// list. (The shared list once filled every course's internship with an embedded-systems trainee and a robot.)
export function demoFillsOf(s) {
  const course = s.spec && s.spec !== 'Any' ? s.spec : s.course;
  const neutral = {
    'Intern / Trainee': `${course} Intern`,
    'Company or Training Centre': 'Lakeview Training Centre',
    'what you made': s.project?.title && !hasBrackets(s.project.title) ? `a small version of my project, ${s.project.title.charAt(0).toLowerCase()}${s.project.title.slice(1)}` : `a small ${course} project`,
  };
  return { ...READY.demoFills, ...neutral, ...(s.demoFills || {}) };
}
// an achievement that fits the course (a sample's own demoAchievement wins; null there means none)
const DEMO_ACHIEVEMENT = {
  engineering: '2nd prize, college technical project expo (2024)',
  commerce: 'Secretary, college commerce and management club (2023–24)',
  management: 'Secretary, college commerce and management club (2023–24)',
  computers: '2nd prize, college coding contest (2024)',
  science: '2nd prize, college science exhibition (2024)',
  arts: 'Editor, college magazine (2023–24)',
  health: 'Volunteer, college health camp (2024)',
  diploma: '2nd prize, polytechnic project exhibition (2024)',
};
export const demoAchievementOf = (s) => ('demoAchievement' in s ? s.demoAchievement : DEMO_ACHIEVEMENT[s.filter] || null);
const fillWith = (fills) => (t) => String(t || '').replace(/\[([^\]]*)\]/g, (_, k) => (k in fills ? fills[k] : k.split('/')[0].trim()));
const fillAll = (f) => { const go = (x) => (typeof x === 'string' ? f(x) : Array.isArray(x) ? x.map(go) : x && typeof x === 'object' ? Object.fromEntries(Object.entries(x).map(([k, v]) => [k, go(v)])) : x); return go; };
/** The sample filled in with the made-up person (only for the list's preview; never saved). */
export function demoResume(sample) {
  const demoText = fillWith(demoFillsOf(sample));
  const s = fillAll(demoText)(sample);
  const a = readyAnswers(s, null, {});
  Object.assign(a, {
    name: 'Sai Varsha', email: 'saivarsha@example.com', phone: '98XXX XXXXX', city: 'Chennai',
    college: s.college || 'Lakeview Degree College', from: '2022', to: '2025', grade: 'CGPA 8.4/10',
    linkedin: 'linkedin.com/in/sai-varsha-example', github: s.github ? 'github.com/sai-varsha-example' : '', portfolio: s.link ? 'behance.net/sai-varsha-example' : '',
    c12: { board: 'State Board', year: '2022', pct: '91' }, c10: { board: 'State Board', year: '2020', pct: '93' },
    certs: (s.certificates || []).slice(0, 2), hobbies: [...(s.hobbies || []).slice(0, 2), 'Cricket'],
  });
  const d = readyResume(s, a);
  if (s.internship) {
    d.exp = [{ company: s.internship.company || '', role: s.internship.role || '', employmentType: 'Internship', location: 'Chennai', from: '2024-05', to: '2024-07', current: false, description: lines(s.internship.lines), links: [] }];
    d.hidden = { ...d.hidden, exp: false };
  }
  const ach = demoAchievementOf(sample);
  if (ach) d.ach = [{ title: ach, type: '', date: '', issuer: '', description: '', links: [] }];
  delete d.sampleLeft; // a picture of the template, not a draft
  return d;
}
