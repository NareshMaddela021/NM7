// College joining check (PR C): the words and small rules the student's My college card and the admin's college
// settings share. The server decides everything (backend/app/college/joinrules.py); these only help the screens.

/** The three ways in, in the order the card offers them. */
export const PATHS = [
  ['email', 'College email', 'Verified: we send a code to the email your college gave you.'],
  ['code', 'College code', 'Verified: the code your college got from Nm7.'],
  ['list', 'Pick from the list', 'Not verified yet: you can verify later with your college email or code.'],
];

const METHOD = {
  domain: 'college email',
  code: 'college code',
  list: 'picked from the list',
  group_code: 'group join code',
  request: 'added on your request',
  invite: 'your college’s student list',
};

export const isVerified = (c) => c?.status === 'verified';
export const statusLabel = (c) => (isVerified(c) ? 'Verified' : 'Not verified');
export const methodLabel = (m) => METHOD[m] || 'joined';

/** "Verified by college email (jntua.ac.in)" / "Verified: on your college's student list" (a personal invite link
 * sent to the student's own email from the college's roll list) / "Not verified (picked from the list)". */
export function checkLine(c) {
  if (!c) return '';
  if (isVerified(c) && c.method === 'invite') return 'Verified: on your college’s student list';
  if (isVerified(c)) return `Verified by ${methodLabel(c.method)}${c.method === 'domain' && c.domain ? ` (${c.domain})` : ''}`;
  return `Not verified (${methodLabel(c.method)})`;
}

export const yearLabel = (y) => (y ? `Batch of ${y}` : '');

/** The branch select's value and the "Other" text for a stored branch. */
export function branchParts(branch, branches) {
  if (!branch) return { branch: '', other: '' };
  return (branches || []).includes(branch) ? { branch, other: '' } : { branch: 'Other', other: branch };
}

/** College, branch and year on one line, e.g. "JNTU Anantapur · Mechanical · Batch of 2027". */
export const collegeLine = (c) => (c ? [c.orgName, c.branch, yearLabel(c.year)].filter(Boolean).join(' · ') : '');

// The same public mail services the server refuses (the server's list is longer; it has the last word).
const PUBLIC = new Set(['gmail.com', 'googlemail.com', 'yahoo.com', 'yahoo.co.in', 'yahoo.in', 'ymail.com', 'outlook.com', 'outlook.in', 'hotmail.com', 'live.com', 'msn.com', 'icloud.com', 'me.com', 'aol.com', 'rediffmail.com', 'protonmail.com', 'proton.me', 'zoho.com', 'zohomail.in', 'gmx.com', 'mail.com', 'yandex.com']);
const SHARED = new Set(['ac.in', 'edu.in', 'co.in', 'org.in', 'net.in', 'gov.in', 'res.in', 'ac.uk', 'co.uk']);
const LABEL = /^(?!-)[a-z0-9-]{1,63}(?<!-)$/;

export function normalizeDomain(v) {
  let d = String(v || '').trim().toLowerCase();
  if (d.includes('@')) d = d.slice(d.lastIndexOf('@') + 1);
  d = d.replace(/^[a-z]+:\/\//, '').split('/')[0].split(':')[0].replace(/^\.+|\.+$/g, '');
  return d.startsWith('www.') ? d.slice(4) : d;
}

/** Why a college can't list this domain, or '' (a first check; the server checks again). */
export function domainProblem(v) {
  const d = normalizeDomain(v);
  const parts = d.split('.');
  if (!d || parts.length < 2 || !parts.every((p) => LABEL.test(p))) return `“${v}” isn’t a domain. Write it like jntua.ac.in.`;
  if (SHARED.has(d)) return `“${d}” is shared by many colleges. Add the college’s own domain.`;
  const reg = parts.slice(-2).join('.');
  if (PUBLIC.has(d) || PUBLIC.has(reg)) return `“${d}” is a public email service, not the college’s own domain.`;
  return '';
}

/** Domains typed one per line or comma separated -> { domains, problem }. */
export function parseDomains(text) {
  const raw = String(text || '').split(/[\s,;]+/).map((x) => x.trim()).filter(Boolean);
  const domains = [];
  for (const r of raw) {
    const p = domainProblem(r);
    if (p) return { domains: [], problem: p };
    const d = normalizeDomain(r);
    if (!domains.includes(d)) domains.push(d);
  }
  return { domains, problem: '' };
}

/** The "add my college" form: what's missing, or ''. */
export function requestProblem(f) {
  if (String(f.name || '').trim().length < 3) return 'Type the college’s full name.';
  if (String(f.city || '').trim().length < 2) return 'Type the city.';
  if (String(f.state || '').trim().length < 2) return 'Pick the state.';
  if (f.domain && domainProblem(f.domain)) return domainProblem(f.domain);
  if (!f.consent) return 'Please tick the box so we can join you once your college is added.';
  return '';
}

export const STATES = [
  'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar', 'Chhattisgarh', 'Goa', 'Gujarat', 'Haryana', 'Himachal Pradesh',
  'Jharkhand', 'Karnataka', 'Kerala', 'Madhya Pradesh', 'Maharashtra', 'Manipur', 'Meghalaya', 'Mizoram', 'Nagaland', 'Odisha',
  'Punjab', 'Rajasthan', 'Sikkim', 'Tamil Nadu', 'Telangana', 'Tripura', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal',
  'Andaman and Nicobar Islands', 'Chandigarh', 'Dadra and Nagar Haveli and Daman and Diu', 'Delhi', 'Jammu and Kashmir', 'Ladakh',
  'Lakshadweep', 'Puducherry',
];

export const REQUEST_STATUS = { pending: 'Waiting for Nm7', approved: 'Added', rejected: 'Not added' };

/** Branch and year as the server takes them ("Other" sends the student's own words). */
export const profileBody = (v) => ({ branch: v.branch || null, branchOther: v.branch === 'Other' ? v.other : null, year: v.year || null });

/** The college invite join page (PR IV): branch and year filled in from the college's student list. */
export const invitePrefill = (j) => ({ ...branchParts(j?.branch || '', j?.branches), year: j?.year || '' });

/** What the invite join sends for branch and year: nothing unless the student changed what was filled in (the server
 * then uses the list's values, never over a branch or year the student already gave). */
export function inviteProfileBody(v, start) {
  if (!v || !start) return {};
  const same = v.branch === start.branch && (v.branch !== 'Other' || v.other === start.other) && (v.year || '') === (start.year || '');
  return same ? {} : profileBody(v);
}

/** POST /api/me/college/join for the college found (picked.method: email | code | list). Consent is never assumed. */
export function joinBody(picked, f, code, resumeId) {
  const method = picked.method === 'email' ? 'domain' : picked.method;
  return {
    method,
    orgId: picked.info.org.id,
    code: method === 'code' ? code : null,
    consent: !!f.consent,
    recruiterOptIn: !!(f.recruit && picked.info.group?.shareWithRecruiters),
    fields: f.fields || {},
    resumeId,
    ...profileBody(f),
  };
}
