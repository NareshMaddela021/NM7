// Ready resumes for freshers: the samples (content/readyResumes.json, data only), the search, and the resume made
// from a sample plus the person's answers. Sections the person didn't tick are left out completely.
import READY from '../content/readyResumes.json';
import { TEMPLATE_PRESETS } from '../pages/builder/design';
import { emptyResume } from '../pages/builder/schema';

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

/* ---------- the resume ---------- */

export const blankAnswers = (s, account = {}) => ({
  course: s.course, spec: s.spec,
  name: account.name || '', phone: account.phone || '', email: account.email || '', city: '',
  college: '', university: '', from: '', to: '', studying: false, grade: '',
  c12: { skip: false, stream: '', board: '', year: '', pct: '' },
  c10: { skip: false, board: '', year: '', pct: '' },
  intern: { on: false, role: hasBrackets(s.internship?.role) ? '' : s.internship?.role || '', company: '', city: '', from: '', to: '', lines: s.internship?.lines || [] },
  // the sample's project, its certificates (not the [fill in] ones) and hobbies are in from the start; the person
  // changes or removes them. The internship is not: it is only in the resume when the person fills it in.
  project: { on: !!s.project?.title, title: s.project?.title || '', lines: s.project?.lines || [] },
  mini: { on: false, title: '', lines: ['', ''] },
  certs: (s.certificates || []).filter((c) => !hasBrackets(c)), certOther: '',
  ach: { on: false, text: '' },
  hobbies: (s.hobbies || []).slice(0, MAX_HOBBIES),
  linkedin: '', github: '', link: '',
});

const lines = (xs) => (xs || []).map((x) => String(x || '').trim()).filter(Boolean).join('\n');
const month = (y) => (/^\d{4}$/.test(String(y || '').trim()) ? `${String(y).trim()}-05` : String(y || '').trim());
const today = () => { const d = new Date(); return `${String(d.getDate()).padStart(2, '0')}/${String(d.getMonth() + 1).padStart(2, '0')}/${d.getFullYear()}`; };
const phoneOf = (p) => { const t = String(p || '').trim(); if (!t) return ''; return t.startsWith('+') ? t : `+91 ${t.replace(/^0+/, '')}`; };

/** The resume (builder data) from a sample and the answers. Only what the person ticked or typed is in it. */
export function readyResume(s, a) {
  const d = emptyResume();
  d.personal = { ...d.personal, name: a.name.trim(), headline: s.headline, email: a.email.trim(), phone: phoneOf(a.phone), location: a.city.trim(), level: 'Fresher (0–1 yr)' };
  d.links = { ...d.links, linkedin: a.linkedin.trim(), github: s.github ? a.github.trim() : '', portfolio: s.link ? String(a.link || '').trim() : '' };
  d.summary = s.objective.replace(`${s.course} (${s.spec})`, `${a.course} (${a.spec})`);
  const edu = [{
    institution: [a.college.trim(), a.university.trim()].filter(Boolean).join(', '), degree: a.course.trim(), field: a.spec.trim(),
    from: month(a.from), to: a.studying ? '' : month(a.to), current: !!a.studying, grade: a.grade.trim(), courses: s.subjects || [],
  }];
  if (!sscOnly(s) && !a.c12.skip && (a.c12.board || a.c12.year || a.c12.pct)) edu.push({ institution: '', degree: 'Class 12', field: [a.c12.stream, a.c12.board].filter(Boolean).join(', '), from: '', to: month(a.c12.year), current: false, grade: a.c12.pct ? `${a.c12.pct.replace(/%$/, '')}%` : '' });
  if (!a.c10.skip && (a.c10.board || a.c10.year || a.c10.pct)) edu.push({ institution: '', degree: sscOnly(s) ? 'SSC (Class 10)' : 'Class 10', field: a.c10.board, from: '', to: month(a.c10.year), current: false, grade: a.c10.pct ? `${a.c10.pct.replace(/%$/, '')}%` : '' });
  d.edu = edu;
  d.skillGroups = (s.skills || []).map((g, i) => ({ id: `ready${i}`, label: g.label, value: g.value }));
  d.proj = [
    ...(a.project.on && a.project.title.trim() ? [{ title: a.project.title.trim(), tagline: '', type: 'Academic / Research', status: 'Completed', from: '', to: '', ongoing: false, description: lines(a.project.lines), tech: '', links: [] }] : []),
    ...(s.miniProject && a.mini.on && a.mini.title.trim() ? [{ title: a.mini.title.trim(), tagline: 'Mini project', type: 'Academic / Research', status: 'Completed', from: '', to: '', ongoing: false, description: lines(a.mini.lines), tech: '', links: [] }] : []),
  ];
  d.exp = a.intern.on ? [{ company: a.intern.company.trim(), role: a.intern.role.trim() || 'Intern', employmentType: 'Internship', location: a.intern.city.trim(), from: a.intern.from, to: a.intern.to, current: false, description: lines(a.intern.lines), links: [] }] : [];
  d.certs = [...a.certs, ...(a.certOther.trim() ? [a.certOther.trim()] : [])].map((name) => ({ name, issuer: '', issueDate: '', expiryDate: '', credentialId: '', noExpiry: false, links: [] }));
  d.ach = a.ach.on && a.ach.text.trim() ? [{ title: a.ach.text.trim(), type: '', date: '', issuer: '', description: '', links: [] }] : [];
  d.hobbies = a.hobbies.slice(0, MAX_HOBBIES).join(', ');
  d.langs = [];
  d.decl = { text: READY_DECLARATION, place: a.city.trim(), date: today(), name: a.name.trim() };
  d.hidden = { strengths: true, pinfo: true, langs: true, hobbies: !d.hobbies, decl: false, ...(d.exp.length ? {} : { exp: true }) };
  // no internship filled in: the builder offers the sample's one as an optional prompt (never printed as it is)
  if (!d.exp.length && s.internship) d.readyIntern = { label: internshipLabel(s), role: hasBrackets(s.internship.role) ? '' : s.internship.role || '', lines: s.internship.lines || [] };
  d.order = ['summary', 'edu', 'skills', 'proj', 'exp', 'certs', 'ach', 'hobbies', 'decl'];
  d.titles = { summary: 'Career Objective', exp: internshipLabel(s), proj: s.projectLabel || (d.proj.length > 1 ? 'Projects' : 'Project') };
  d.design = { ...TEMPLATE_PRESETS.fresher.design, preset: 'fresher', coursesLabel: 'Key subjects' };
  return d;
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
  const a = blankAnswers(s, { name: 'Sai Varsha', email: 'saivarsha@example.com', phone: '+91 98XXX XXXXX' });
  Object.assign(a, { city: 'Chennai', college: s.college || 'Lakeview Degree College', university: s.university || '', from: '2022', to: '2025', grade: 'CGPA 8.4/10' });
  a.c12 = { skip: false, stream: ((s.class12Streams || [])[0] || '').replace(/^Any$/, ''), board: 'State Board', year: '2022', pct: '91' };
  a.c10 = { skip: false, board: 'State Board', year: '2020', pct: '93' };
  a.project = { on: true, title: demoText(s.project?.title), lines: (s.project?.lines || []).map(demoText) };
  a.intern = { on: !!s.internship, role: demoText(s.internship?.role), company: demoText(s.internship?.company), city: 'Chennai', from: '2024-05', to: '2024-07', lines: (s.internship?.lines || []).map(demoText) };
  a.certs = (s.certificates || []).slice(0, 2);
  const ach = demoAchievementOf(sample);
  a.ach = { on: !!ach, text: ach || '' };
  a.hobbies = [...(s.hobbies || []).slice(0, 2), 'Cricket'];
  a.linkedin = 'linkedin.com/in/sai-varsha-example';
  if (s.github) a.github = 'github.com/sai-varsha-example';
  if (s.link) a.link = 'behance.net/sai-varsha-example';
  return readyResume(s, a);
}
