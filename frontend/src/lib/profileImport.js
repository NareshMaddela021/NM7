// Profile import (Integrations, step E2): what a reader found, as the fields Nm7's import preview takes
// (POST /api/me/integrations/import/preview). Never the phone number, email address, photo or personal details: only
// headline, location, summary, skills, experience, education, projects, certificates and profile links.
const s = (v) => (typeof v === 'string' ? v.trim() : '');
const pick = (x, keys) => Object.fromEntries(keys.map((k) => [k, typeof x?.[k] === 'boolean' ? x[k] : s(x?.[k])]));
const EXP = ['company', 'role', 'employmentType', 'location', 'from', 'to', 'current', 'description'];
const EDU = ['institution', 'degree', 'field', 'from', 'to', 'current', 'grade', 'location'];
const PROJ = ['title', 'tagline', 'type', 'status', 'from', 'to', 'ongoing', 'description', 'tech'];
const CERT = ['name', 'issuer', 'issueDate', 'expiryDate', 'credentialId', 'noExpiry'];
const filled = (keys) => (x) => keys.some((k) => s(x[k]));

/** The skills in the builder's groups, once each. */
export function skillsOf(d) {
  const out = [];
  for (const g of d?.skillGroups || []) for (const x of String(g?.value || '').split(',')) {
    const t = x.trim();
    if (t && !out.some((y) => y.toLowerCase() === t.toLowerCase())) out.push(t);
  }
  return out;
}

/** A reader's result (R.data, the builder's shape) -> the import fields. */
export function importFields(d = {}) {
  const p = d.personal || {};
  const links = d.links || {};
  return {
    headline: s(p.headline), location: s(p.location), summary: s(d.summary),
    skills: skillsOf(d),
    exp: (d.exp || []).map((x) => pick(x, EXP)).filter(filled(['company', 'role'])),
    edu: (d.edu || []).map((x) => pick(x, EDU)).filter(filled(['institution', 'degree'])),
    proj: (d.proj || []).map((x) => ({ ...pick(x, PROJ), links: (x.links || []).filter((l) => l?.url).slice(0, 2).map((l) => ({ url: s(l.url), label: s(l.label) })) })).filter(filled(['title'])),
    certs: (d.certs || []).map((x) => pick(x, CERT)).filter(filled(['name'])),
    links: { linkedin: s(links.linkedin), github: s(links.github), portfolio: s(links.portfolio) },
  };
}

/** One line saying what a change would do, for the preview. */
export function changeText(c) {
  if (c.kind === 'add') {
    const items = c.items || [];
    if (c.key === 'skills') return `Add ${items.length} skill${items.length === 1 ? '' : 's'}: ${items.join(', ')}`;
    const name = (x) => [x.role || x.degree || x.title || x.name, x.company || x.institution || x.issuer].filter(Boolean).join(' at ');
    return `Add ${items.length}: ${items.map(name).join('; ')}`;
  }
  return c.replaces ? `Change to: ${c.proposed}` : `Add: ${c.proposed}`;
}

/** Ticked at first: additions, and values that fill an empty field. A value that would replace one is left unticked. */
export const tickedAtFirst = (changes) => (changes || []).filter((c) => c.kind === 'add' || !c.replaces).map((c) => c.key);
