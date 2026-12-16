// The college area's side menu (Plan DEMO-READY, D2), worked out from the organization's answer (GET /api/org/<id>):
// five groups (Overview, Practice & tests, Placements, Reports, More) and, under them, the code playground's
// practice sets. Each entry: [path under /org/<id>, string key, icon name]; the page's one line "what this page is
// for" is om.a.<key>. The same plan, role and department rules as before decide what a person sees (the server
// checks every page again): a page they can't use is not in the menu. Pure, for tests.
import { allowedPage } from './CoordinatorAccess';
import { showsPractice } from './StudentPractice';

const isCollege = (home) => ['college', 'institute'].includes(home?.type);
/** The college readiness parts (Dashboard, Reports, Company prep packs): colleges and institutes, readiness allowed. */
export const hasReadiness = (home) => isCollege(home) && home?.perms?.readiness !== false;

/** [{ key, items: [[to, key, icon]] }] with the empty groups left out. */
export function orgMenu(home) {
  const f = home?.features || {};
  const owner = !!home?.isOwner;
  const when = (on, item) => (on ? [item] : []);
  const groups = [
    { key: 'overview', items: [['/dashboard', 'dashboard', 'grid'], ['/students', 'students', 'users']] },
    { key: 'practice', items: [
      ...when(showsPractice(home), ['/student-practice', 'studentPractice', 'chart']),
      ...when(isCollege(home), ['/test-hall', 'testHall', 'target']),
      ...when(hasReadiness(home), ['/prep-packs', 'prepPacks', 'cap']),
    ] },
    { key: 'placements', items: [
      ...when(f.drives, ['/drives', 'drives', 'calendar']),
      ...when(f.offers, ['/offers', 'offers', 'mail']),
      ['/resumes', 'resumes', 'file'],
      ...when(f.recruiterLinks, ['/recruiters', 'recruiters', 'link']),
    ] },
    { key: 'reports', items: [...when(hasReadiness(home), ['/reports', 'reports', 'download']), ['/activity', 'activity', 'clock']] },
    { key: 'more', items: [
      ...when(owner, ['/team', 'team', 'user']),
      ...when(f.branding, ['/branding', 'branding', 'globe']),
      ['/billing', owner ? 'billing' : 'planSeats', 'wallet'],
      ...when(f.kiosk, ['/kiosks', 'kiosks', 'phone']),
      ...when(f.alumni, ['/alumni', 'alumni', 'cap']),
      ...when(f.facultyReview, ['/reviewers', 'reviewers', 'edit']),
    ] },
  ];
  return groups.map((g) => ({ ...g, items: g.items.filter(([to]) => allowedPage(home, to)) })).filter((g) => g.items.length);
}

/** Where "Code playground: practice sets" goes: the college's own page (/org/<id>/practice) when this person can
 * run practice sets there, else the code playground itself (a department coordinator, or not a college). */
export function playgroundPath(home, orgId) {
  return allowedPage(home, '/practice') && (home?.features?.drives || isCollege(home)) ? `/org/${orgId}/practice` : '/playground';
}

/** The menu entry a page address belongs to ('' for /org/<id>). Pages without their own entry belong to one:
 * a group's page and Invite students to Students & groups, the code playground's sets to the playground entry. */
export function currentEntry(menu, sub) {
  if (sub.startsWith('/groups/') || sub === '/invite-students') return ['/students', 'students', 'users'];
  if (sub === '/practice') return ['/practice', 'playground', 'play'];
  return menu.flatMap((g) => g.items).find(([to]) => sub === to || sub.startsWith(`${to}/`)) || ['/dashboard', 'dashboard', 'grid'];
}

/** The one line under the page title (a key of orgMenuStrings). */
export function aboutKey(sub, entry) {
  if (sub.startsWith('/groups/')) return 'om.a.group';
  if (sub === '/invite-students') return 'om.a.invite';
  return `om.a.${entry[1]}`;
}

/** Old addresses of /org/<id> itself: it opened My groups; now it opens Dashboard. A link to a part of the groups
 * page (#og-new, #og-groups, from setup emails and checklists) still opens Students & groups at that part. */
export function indexTarget(orgId, hash = '') {
  return /^#og-/.test(hash) ? `/org/${orgId}/students${hash}` : `/org/${orgId}/dashboard`;
}
