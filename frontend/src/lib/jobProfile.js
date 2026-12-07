// The Job Profile: one master career record per customer. Resumes are copies made from it.
// Same sections as the builder (so copying is exact).
// Every list entry has a `pid` (stable id) and `pu` (last changed, ms); a resume entry copied from the profile
// keeps that `pid` and the `pv` it was copied at, which is how "Save this change to my Job Profile" and
// "Your profile has N updates" work.
import { DEFAULT_SKILL_GROUPS, DECL_TEXT, emptyResume, splitList } from '../pages/builder/schema';
import { stripSample } from './sampleData';
import { IDENT, cleanParagraph, entryKey, findGroup, normFields, normKey, normLinks, normList, normPersonal, normSkillGroups, splitSkillText } from './profileNormalize';

export const PROFILE_LISTS = ['exp', 'intern', 'proj', 'edu', 'certs', 'ach', 'langs', 'extra'];
export const EXTRA_TITLE = 'Extracurricular Activities';
const META = ['pid', 'pv', 'pu', 'off'];
const uid = () => `p${Date.now().toString(36)}${Math.random().toString(36).slice(2, 7)}`;
export const newPid = uid;

export function emptyProfile(u) {
  return {
    personal: { name: u?.name || '', headline: '', email: u?.email || '', phone: u?.phone || '', location: '', level: '' },
    links: { linkedin: '', github: '', portfolio: '' },
    summaries: [{ id: 's1', name: 'Main', text: '' }],
    exp: [], intern: [], proj: [], edu: [], certs: [], ach: [], langs: [], extra: [],
    skillGroups: DEFAULT_SKILL_GROUPS.map((g) => ({ id: g.id, label: g.label, value: '' })),
    hobbies: '', strengths: '', offLines: {},
    pinfo: { father: '', mother: '', dob: '', gender: '', marital: '', nationality: 'Indian', languages: '', address: '' },
    decl: { text: DECL_TEXT, place: '', date: '', name: '' },
  };
}

/** Fills missing parts (old/partial records) and gives every entry a pid. */
export function normalizeProfile(p, u) {
  const base = emptyProfile(u);
  const out = { ...base, ...(p || {}) };
  ['personal', 'links', 'pinfo', 'decl'].forEach((k) => { out[k] = { ...base[k], ...(p?.[k] || {}) }; });
  // Job preferences were removed (Oct 2026). Old values stay stored, unused, until they are cleared; only the
  // experience level moved to Personal info, so an old record keeps the level it had.
  out.personal.level = out.personal.level || p?.prefs?.level || '';
  PROFILE_LISTS.forEach((k) => { out[k] = (Array.isArray(p?.[k]) ? p[k] : []).map((x) => (x.pid ? x : { ...x, pid: uid(), pu: Date.now() })); });
  out.skillGroups = (Array.isArray(p?.skillGroups) && p.skillGroups.length ? p.skillGroups : base.skillGroups).map((x) => (x.pid ? x : { ...x, pid: uid(), pu: Date.now() }));
  out.summaries = Array.isArray(p?.summaries) && p.summaries.length ? p.summaries : base.summaries;
  out.offLines = p?.offLines || {};
  return out;
}

/* ---------- how complete is it ---------- */
const CHECKS = [
  ['Your name', (p) => p.personal.name.trim()],
  ['Headline / target role', (p) => p.personal.headline.trim()],
  ['Email', (p) => p.personal.email.trim()],
  ['Phone', (p) => p.personal.phone.trim()],
  ['City', (p) => p.personal.location.trim()],
  ['LinkedIn', (p) => p.links.linkedin.trim()],
  ['A summary', (p) => p.summaries.some((s) => s.text.trim().length > 40)],
  ['Experience or an internship', (p) => [...p.exp, ...p.intern].some((e) => e.company || e.role)],
  ['A project', (p) => p.proj.some((x) => x.title)],
  ['Education', (p) => p.edu.some((e) => e.institution || e.degree)],
  ['At least 5 skills', (p) => p.skillGroups.flatMap((g) => (g.value || '').split(',').map((x) => x.trim()).filter(Boolean)).length >= 5],
  ['A certification or achievement', (p) => p.certs.some((c) => c.name) || p.ach.some((a) => a.title)],
  ['Languages', (p) => p.langs.some((l) => l.name)],
];
/** { pct, missing: ['Phone', …] } */
export function profileCompleteness(p) {
  const missing = CHECKS.filter(([, ok]) => !ok(p)).map(([l]) => l);
  return { pct: Math.round(((CHECKS.length - missing.length) / CHECKS.length) * 100), missing };
}

/** Holds more than the account's contact details: a headline, summary, job, internship, project, college or skill. */
export function profileHasData(p) {
  if (!p) return false;
  const any = (list, keys) => (list || []).some((x) => keys.some((k) => String(x?.[k] || '').trim()));
  return !!(p.personal?.headline?.trim() || (p.summaries || []).some((s) => s.text?.trim()) || any(p.exp, ['company', 'role']) || any(p.intern, ['company', 'role'])
    || any(p.proj, ['title']) || any(p.edu, ['institution', 'degree']) || (p.skillGroups || []).some((g) => g.value?.trim()));
}

/* ---------- profile -> resume ---------- */
// The profile's own fields going into a resume: trimmed, +91 on mobiles, never dropped as samples.
const OWN = { samples: false };
// The resume remembers what its contact fields were when copied, as short fingerprints (not the values, so
// a phone number removed from a resume doesn't linger in its data or on its share link).
const PERSONAL_SYNC = ['name', 'headline', 'email', 'phone', 'location'];
export function fp(v) {
  let h = 0x811c9dc5;
  for (const c of String(v || '').trim()) { h ^= c.codePointAt(0); h = Math.imul(h, 0x01000193) >>> 0; }
  return h.toString(36);
}
const fingerprints = (personal) => Object.fromEntries(PERSONAL_SYNC.map((k) => [k, fp(personal?.[k])]));
const strip = (x, keep = []) => Object.fromEntries(Object.entries(x).filter(([k]) => !META.includes(k) || keep.includes(k)));
/** A resume entry copied from a profile entry (remembers where it came from). */
export const copyEntry = (x) => ({ ...strip(x, ['off']), pid: x.pid, pv: x.pu || 0 });
const internAsExp = (x) => ({ ...copyEntry(x), employmentType: x.employmentType || 'Internship' });
/** Resume list -> profile entries feeding it. */
export function sourcesFor(p, section) {
  switch (section) {
    case 'exp': return [...p.exp.map((x) => ({ x, list: 'exp' })), ...p.intern.map((x) => ({ x, list: 'intern' }))];
    case 'skills': return p.skillGroups.filter((g) => g.value?.trim()).map((x) => ({ x, list: 'skillGroups' }));
    case 'extra': return p.extra.map((x) => ({ x, list: 'extra' }));
    default: return (p[section] || []).map((x) => ({ x, list: section }));
  }
}
/** The resume copy of a profile entry, ready for that resume section. */
export const toResumeEntry = (src) => (src.list === 'intern' ? internAsExp(src.x) : copyEntry(src.x));

/** A full new resume pre-filled from the profile. */
export function profileToResume(p, base = emptyResume()) {
  const d = structuredClone(base);
  const summary = p.summaries.find((s) => s.text.trim()) || p.summaries[0];
  d.personal = { ...d.personal, ...normPersonal(p.personal, OWN), level: p.personal.level || d.personal?.level || '' };
  d.summary = summary?.text || '';
  d.exp = sourcesFor(p, 'exp').map(toResumeEntry);
  ['proj', 'edu', 'certs', 'ach', 'langs'].forEach((k) => { d[k] = p[k].map(copyEntry); });
  d.skillGroups = p.skillGroups.map((g) => ({ ...copyEntry(g), id: g.id, label: g.label, value: g.value }));
  d.hobbies = p.hobbies; d.strengths = p.strengths; d.offLines = { ...(p.offLines || {}) };
  d.pinfo = { ...d.pinfo, ...p.pinfo }; d.decl = { ...d.decl, ...p.decl };
  const links = normLinks(p.links, OWN);
  d.links = { ...(d.links || {}), linkedin: links.linkedin, github: links.github, portfolio: links.portfolio };
  d.custom = p.extra.length ? [{ id: 'c_extra', title: EXTRA_TITLE, items: p.extra.map(copyEntry) }] : [];
  d.hidden = { ...(d.hidden || {}), hobbies: !p.hobbies.trim(), strengths: !p.strengths.trim() };
  d.fromProfile = { personal: fingerprints(d.personal), at: Date.now() };
  return d;
}

/* ---------- resume / import -> profile ---------- */
// Two entries are the same when their naming fields match however they are written (profileNormalize: normKey).
const KEY = Object.fromEntries(PROFILE_LISTS.map((k) => [k, (x) => entryKey(k, x)]));
const hasContent = (k, x) => IDENT[k].some((f) => normKey(x?.[f]));

/** Builder-shaped data (a resume, an imported file) as profile sections, cleaned the same way for every path
 * (lib/profileNormalize.js): trimmed fields, +91 mobiles, "Present" end dates, skills split and deduped in the
 * resume's own categories, template placeholders left out. */
export function resumeToProfileParts(input) {
  const d = stripSample(input); // the sample person never goes into a Job Profile
  const jobs = normList('exp', d.exp);
  const exp = jobs.filter((e) => !/intern/i.test(e.employmentType || ''));
  const intern = jobs.filter((e) => /intern/i.test(e.employmentType || ''));
  const extra = normList('extra', (d.custom || []).filter((c) => /extra|activit|volunt|club|responsib/i.test(c.title || '')).flatMap((c) => c.items || []));
  const personal = normPersonal({ name: d.personal?.name || '', headline: d.personal?.headline || '', email: d.personal?.email || '', phone: d.personal?.phone || '', location: d.personal?.location || '' });
  const links = normLinks({ linkedin: d.links?.linkedin || '', github: d.links?.github || '', portfolio: d.links?.portfolio || '' });
  return {
    personal, links, summary: cleanParagraph(d.summary || ''),
    exp, intern, proj: normList('proj', d.proj), edu: normList('edu', d.edu), certs: normList('certs', d.certs), ach: normList('ach', d.ach), langs: normList('langs', d.langs), extra,
    skillGroups: normSkillGroups(d.skillGroups), hobbies: cleanParagraph(d.hobbies || ''), strengths: cleanParagraph(d.strengths || ''), pinfo: normFields(d.pinfo), level: d.personal?.level || '',
  };
}

/** Adds what the profile doesn't have yet (never overwrites what's there). Returns { profile, added }. */
export function mergeIntoProfile(p, parts) {
  const out = structuredClone(p);
  let added = 0;
  ['name', 'headline', 'email', 'phone', 'location'].forEach((k) => { if (!out.personal[k] && parts.personal[k]) { out.personal[k] = parts.personal[k]; added += 1; } });
  ['linkedin', 'github', 'portfolio'].forEach((k) => { if (!out.links[k] && parts.links[k]) { out.links[k] = parts.links[k]; added += 1; } });
  if (parts.summary?.trim() && !out.summaries.some((s) => normKey(s.text) === normKey(parts.summary))) {
    const empty = out.summaries.find((s) => !s.text.trim());
    if (empty) empty.text = parts.summary;
    else if (out.summaries.length < 3) out.summaries.push({ id: uid(), name: `Version ${out.summaries.length + 1}`, text: parts.summary });
    added += 1;
  }
  const jobKeys = new Set([...out.exp, ...out.intern].map(KEY.exp)); // a job is the same job in either list
  PROFILE_LISTS.forEach((k) => {
    const have = k === 'exp' || k === 'intern' ? jobKeys : new Set(out[k].map(KEY[k]));
    (parts[k] || []).filter((x) => hasContent(k, x) && !have.has(KEY[k](x))).forEach((x) => {
      out[k].push({ ...strip(x), pid: uid(), pu: Date.now() }); have.add(KEY[k](x)); added += 1;
    });
  });
  // skills: into the category of the same name (or a new one with the resume's name); one copy of each skill
  const known = new Set(out.skillGroups.flatMap((x) => splitSkillText(x.value)).map(normKey));
  normSkillGroups(parts.skillGroups).forEach((g) => {
    const fresh = splitSkillText(g.value).filter((s) => { const key = normKey(s); if (known.has(key)) return false; known.add(key); return true; });
    if (!fresh.length) return;
    const target = findGroup(out.skillGroups, g);
    if (target) target.value = [...(target.value || '').split(',').map((s) => s.trim()).filter(Boolean), ...fresh].join(', ');
    else {
      const id = g.id && !out.skillGroups.some((x) => x.id === g.id) ? g.id : uid();
      out.skillGroups.push({ id, label: g.label || 'Skills', value: fresh.join(', '), pid: uid(), pu: Date.now() });
    }
    added += fresh.length;
  });
  ['hobbies', 'strengths'].forEach((k) => {
    const have = new Set(splitList(out[k]).map(normKey));
    const fresh = splitList(parts[k]).filter((x) => { const key = normKey(x); if (have.has(key)) return false; have.add(key); return true; });
    if (fresh.length) { out[k] = [...splitList(out[k]), ...fresh].join('\n'); added += fresh.length; }
  });
  Object.entries(parts.pinfo || {}).forEach(([k, v]) => { if (v && !out.pinfo[k]) { out.pinfo[k] = v; added += 1; } });
  if (parts.level && !out.personal.level) out.personal.level = parts.level;
  return { profile: out, added };
}

/** "Fill these into my resume": the profile's name, contact details and links into resume data `d` (cleaned the
 * same way as the copy the other way: +91 mobiles, trimmed fields, email case kept). */
export function fillResumeFromProfile(d, p) {
  const me = normPersonal(p.personal, OWN);
  const links = Object.fromEntries(Object.entries(normLinks(p.links, OWN)).filter(([, v]) => v));
  return {
    ...d,
    personal: { ...d.personal, name: me.name || d.personal.name, email: me.email || d.personal.email, phone: me.phone || d.personal.phone, location: me.location || d.personal.location, headline: d.personal.headline || me.headline, level: p.personal.level || d.personal.level },
    links: { ...d.links, ...links },
    prefs: { ...d.prefs, locations: p.prefs?.cities || d.prefs?.locations },
  };
}

/* ---------- keeping resumes and the profile in step ---------- */
export const sameEntry = (a, b) => JSON.stringify(strip(a)) === JSON.stringify(strip(b));
const LIST_OF = { exp: ['exp', 'intern'], proj: ['proj'], edu: ['edu'], certs: ['certs'], ach: ['ach'], langs: ['langs'], skills: ['skillGroups'] };
/** The profile entry a resume entry was copied from, if any: { list, x } */
export function profileEntryFor(p, pid) {
  if (!pid || !p) return null;
  for (const k of [...PROFILE_LISTS, 'skillGroups']) { const x = (p[k] || []).find((y) => y.pid === pid); if (x) return { list: k, x }; }
  return null;
}
/** The resume entry differs from the profile (or isn't in it yet): offer "Save this change to my Job Profile". */
export function entryChanged(p, entry) {
  const src = profileEntryFor(p, entry.pid);
  if (!src) return true;
  const mine = src.list === 'intern' ? { ...strip(src.x), employmentType: src.x.employmentType || 'Internship' } : strip(src.x);
  return JSON.stringify(strip(entry)) !== JSON.stringify(mine);
}
/** Writes a resume entry into the profile (updating its source, or adding it to `list`). Returns { profile, pid, pu }. */
export function saveEntryToProfile(p, entry, list) {
  const out = structuredClone(p);
  const now = Date.now();
  const src = profileEntryFor(out, entry.pid);
  const body = strip(entry);
  if (src) {
    out[src.list] = out[src.list].map((x) => (x.pid === entry.pid ? { ...body, pid: x.pid, pu: now, ...(x.off ? { off: true } : {}) } : x));
    return { profile: out, pid: entry.pid, pu: now };
  }
  const pid = uid();
  const target = list === 'exp' && /intern/i.test(entry.employmentType || '') ? 'intern' : list === 'skills' ? 'skillGroups' : list;
  out[target] = [...(out[target] || []), { ...body, pid, pu: now }];
  return { profile: out, pid, pu: now };
}

/** Profile changes a resume hasn't taken yet: [{ key, section, index, label, from, to }] */
export function profileUpdates(d, p) {
  if (!p) return [];
  const out = [];
  const lists = { exp: d.exp, proj: d.proj, edu: d.edu, certs: d.certs, ach: d.ach, langs: d.langs, skills: d.skillGroups };
  (d.custom || []).forEach((c) => { lists[`custom:${c.id}`] = c.items; });
  Object.entries(lists).forEach(([section, list]) => (list || []).forEach((e, index) => {
    const src = profileEntryFor(p, e.pid);
    if (!src || (src.x.pu || 0) <= (e.pv || 0)) return;
    const to = src.list === 'intern' ? { ...strip(src.x), employmentType: src.x.employmentType || 'Internship' } : strip(src.x);
    if (JSON.stringify(strip(e)) === JSON.stringify(to)) return;
    out.push({ key: `${section}:${e.pid}`, section, index, pid: e.pid, pu: src.x.pu, label: entryLabel(to), from: strip(e), to });
  }));
  const snap = d.fromProfile?.personal;
  if (snap) {
    const mine = normPersonal(p.personal, OWN); // what profileToResume copied (and fingerprinted)
    PERSONAL_SYNC.forEach((k) => {
      const now = mine[k] || '';
      if (snap[k] !== undefined && fp(now) !== snap[k] && fp(d.personal?.[k]) === snap[k]) out.push({ key: `personal:${k}`, section: 'personal', field: k, label: k[0].toUpperCase() + k.slice(1), from: d.personal?.[k] || '', to: now });
    });
  }
  return out;
}
/** Takes one update into the resume (accept) or marks it seen (skip). Returns the new resume data. */
export function applyUpdate(d, u, accept) {
  const out = structuredClone(d);
  if (u.section === 'personal') {
    if (accept) out.personal[u.field] = u.to;
    out.fromProfile = { ...(out.fromProfile || {}), personal: { ...(out.fromProfile?.personal || {}), [u.field]: fp(u.to) } };
    return out;
  }
  const set = (list) => list.map((e) => (e.pid === u.pid ? { ...(accept ? { ...u.to } : e), pid: e.pid, pv: u.pu, ...(e.off ? { off: true } : {}) } : e));
  if (u.section.startsWith('custom:')) { const id = u.section.slice(7); out.custom = out.custom.map((c) => (c.id === id ? { ...c, items: set(c.items) } : c)); } else if (u.section === 'skills') out.skillGroups = set(out.skillGroups);
  else out[u.section] = set(out[u.section]);
  return out;
}
export const entryLabel = (x) => x.title || x.name || [x.role, x.company].filter(Boolean).join(' · ') || [x.degree, x.institution].filter(Boolean).join(' · ') || x.label || 'Entry';
export { LIST_OF };

/* ---------- cover letters ---------- */
/** The role a cover letter is for, when the user hasn't typed one: the headline's first part ("Data Analyst · SQL" -> "Data Analyst"). */
export const targetRoleOf = (p) => (p ? (p.personal.headline.split(/[·|]/)[0] || '').trim() : '');
/** Resume data whose empty name / contact fields are taken from the profile (for the cover letter header). */
export function withProfileContact(d, p) {
  if (!p || !d) return d;
  const personal = { ...d.personal };
  const mine = normPersonal(p.personal, OWN);
  ['name', 'email', 'phone', 'location'].forEach((k) => { if (!(personal[k] || '').trim() && mine[k]) personal[k] = mine[k]; });
  return { ...d, personal };
}
