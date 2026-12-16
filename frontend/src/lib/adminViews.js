// Admin views (backend app/auth/views.py): "Switch to" a job seeker / student / expert / company / college view, a
// read-only "View as this user" for support, and "Back to Admin". The admin stays signed in the whole time: a view
// is a second, short-lived cookie on top of the admin session, and Back to Admin just drops it. Each step reloads the
// page so every screen starts fresh as the new person.
import { http } from '../services/http';
import { keepAccount } from './recruiterPortal';

export const VIEW_LABELS = { jobseeker: 'Job seeker', student: 'Student', expert: 'Expert', company: 'Company', college: 'College' };

/** The words on the banner: "You are viewing as Student (admin preview)". */
export function bannerText(view) {
  if (!view) return '';
  if (view.mode === 'demo') {
    const how = view.readOnly ? 'read-only' : 'admin preview';
    return view.role === 'college' ? `Demo data: you are viewing Demo College as its coordinator (${how})` : `Demo data: you are viewing ${view.label}, a made-up student of Demo College (${how})`;
  }
  if (view.readOnly) return `You are viewing ${view.label}’s screens (read-only)`;
  return `You are viewing as ${VIEW_LABELS[view.role] || view.label} (admin preview)`;
}

const go = (path) => window.location.assign(path);

/** D3: the demo college (backend app/orgs/demo.py ORG_ID) and its pages. */
export const DEMO_ORG_ID = 'demo-engineering-college';
export const isDemoPath = (pathname) => pathname === `/org/${DEMO_ORG_ID}` || (pathname || '').startsWith(`/org/${DEMO_ORG_ID}/`);

/** role: jobseeker | student | expert | company | college */
export async function switchTo(role) {
  const r = await http('/api/admin/views/switch', { method: 'POST', body: { role } });
  if (r.session) keepAccount(r.session); // the demo company signs in the way a company does
  go(r.path);
  return r;
}

export async function viewAsUser(userId, reason) {
  const r = await http('/api/admin/views/user', { method: 'POST', body: { userId, reason } });
  go(r.path);
  return r;
}

/** D3, Admin -> Demo college: open the demo college read-only. view: college | student (userId: a demo student;
 *  none = the featured one); `to`: the page to land on (the demo script's steps). The server opens only the demo
 *  college's made-up people. */
export async function openDemo(view, userId, to) {
  const r = await http('/api/admin/views/demo', { method: 'POST', body: userId ? { view, userId } : { view } });
  go(to || r.path);
  return r;
}

export async function backToAdmin(view) {
  await http('/api/admin/views/stop', { method: 'POST' });
  if (view?.role === 'company') keepAccount(null);
  go('/admin');
}
