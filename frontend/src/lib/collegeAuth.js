// College sign in and new college account (PR CL): the rules shared by /college/login and /college/signup, kept
// apart from the pages so they are tested on their own.
//  - Sign-up step 1 checks (full name, work email, role, mobile +91 with 10 digits starting 6-9, password, retype).
//    The mobile is saved with the college, never verified (no SMS is sent).
//  - Where a college sign-in goes: one college -> its dashboard; several -> a picker once, then the remembered one;
//    none -> "This account is not part of a college yet".
import { EMAIL_RE, passwordIssue } from './auth';

/** Step 1 "Your role" (stored on the Owner's staff row; the server accepts only these keys). */
export const ROLE_TITLES = [
  ['tpo', 'Training and placement officer'],
  ['principal', 'Principal / director'],
  ['hod', 'Department head'],
  ['faculty', 'Faculty coordinator'],
  ['other', 'Other'],
];
/** Step 3 "Final-year students" (a band, not a count). */
export const BANDS = [['up_to_50', 'Up to 50'], ['50_500', '50-500'], ['500_3000', '500-3,000'], ['3000_plus', '3,000+']];
/** Step 3 "Type": the organization types of the existing Start free API that fit a placement office. */
export const COLLEGE_TYPES = [['college', 'College or university'], ['institute', 'Institute or training centre'], ['skill_centre', 'Skill centre'], ['other', 'Other']];
/** The staff roles that run a college on /org/<id> (a reviewer only comments, on /review/<id>). */
export const STAFF_ROLES = { owner: 'Owner', coordinator: 'Coordinator', viewer: 'Viewer', reviewer: 'Reviewer' };

/** 10 digits starting 6, 7, 8 or 9 (after +91). Spaces and dashes are ignored. */
export const MOBILE_RE = /^[6-9]\d{9}$/;
export const mobileDigits = (v) => String(v || '').replace(/\D/g, '').slice(0, 10);
export function mobileIssue(v) {
  const d = mobileDigits(v);
  if (!d) return 'Enter your mobile number';
  return MOBILE_RE.test(d) ? '' : 'Enter a 10-digit mobile number starting with 6, 7, 8 or 9';
}

/** Step 1's problems by field ('' when fine). */
export function accountIssues(f) {
  return {
    name: (f.name || '').trim().length < 2 ? 'Enter your full name' : '',
    email: !EMAIL_RE.test((f.email || '').trim()) ? 'Enter a valid work email address' : '',
    roleTitle: !ROLE_TITLES.some(([k]) => k === f.roleTitle) ? 'Choose your role' : '',
    mobile: mobileIssue(f.mobile),
    password: passwordIssue(f.password || ''),
    confirm: !f.confirm ? 'Type your password again' : f.confirm !== f.password ? 'Passwords don’t match' : '',
    agree: f.agree ? '' : 'Please tick the box to continue',
  };
}
/** Step 3's problems by field. The terms box is required and never ticked for the person. */
export function collegeIssues(c) {
  return {
    name: (c.name || '').trim().length < 2 ? 'Enter your college’s name' : '',
    type: !COLLEGE_TYPES.some(([k]) => k === c.type) ? 'Choose a type' : '',
    city: (c.city || '').trim().length < 2 ? 'Enter the city' : '',
    band: !BANDS.some(([k]) => k === c.band) ? 'Choose how many final-year students' : '',
    terms: c.terms ? '' : 'Please agree to the Terms for companies and colleges',
  };
}
export const groupIssue = (name) => ((name || '').trim().length < 2 ? 'Enter a name for your first group' : '');
export const hasIssues = (o) => Object.values(o).some(Boolean);

/** .ac.in and .edu.in addresses go down the Verified college badge path (the server records the domain). */
export const isAcademicEmail = (email) => /@([a-z0-9-]+\.)+(ac|edu)\.in$/i.test(String(email || '').trim());

/* ---------- where a college sign-in goes ---------- */
const PICK_KEY = 'nm7-college-pick'; // nm7-: cleared on sign-out with the other personal keys (lib/auth.js)
export const orgPath = (o) => (o.role === 'reviewer' ? `/review/${o.orgId}` : `/org/${o.orgId}/dashboard`);
/** The organizations this person helps run (from GET /api/me/orgs). */
export const collegeOrgs = (rows) => (Array.isArray(rows) ? rows.filter((o) => o && o.orgId && STAFF_ROLES[o.role]) : []);

export function rememberedOrg(userId) {
  try { const v = JSON.parse(localStorage.getItem(PICK_KEY) || 'null'); return v && v.user === userId ? v.org : ''; } catch { return ''; }
}
export function rememberOrg(userId, orgId) {
  try { localStorage.setItem(PICK_KEY, JSON.stringify({ user: userId, org: orgId })); } catch { /* blocked storage: the picker shows again */ }
}
/** { go: '/org/<id>/dashboard' } | { pick: [orgs] } | { none: true }. A remembered college that no longer applies
 * (left the team, archived) falls back to the picker. */
export function collegeDestination(rows, userId) {
  const orgs = collegeOrgs(rows);
  if (!orgs.length) return { none: true };
  if (orgs.length === 1) return { go: orgPath(orgs[0]) };
  const saved = rememberedOrg(userId);
  const hit = saved && orgs.find((o) => o.orgId === saved);
  return hit ? { go: orgPath(hit) } : { pick: orgs };
}
