// Admin roles — the same table as backend/app/admin/roles.py. The screens only hide sections; the server checks.
export const ROLES = {
  owner: { label: 'Owner', can: ['dashboard', 'orders', 'experts', 'refunds', 'payments', 'customers', 'quality', 'reports', 'settings', 'automation', 'team', 'organizations', 'jobs', 'companies', 'seo'] },
  ops: { label: 'Operations', can: ['dashboard', 'orders', 'experts', 'quality', 'automation', 'jobs', 'companies'] },
  finance: { label: 'Finance', can: ['dashboard', 'payments', 'refunds', 'reports'] },
  support: { label: 'Support', can: ['orders', 'customers', 'refunds'] },
  quality: { label: 'Quality reviewer', can: ['orders', 'quality'] },
};

// Admin > Users, the user page (PR U1): the tabs and actions per role, the same table as USER_TABS / USER_ACTIONS in
// backend/app/admin/roles.py (the server refuses the rest). PR U2 adds its new roles to both.
export const USER_TAB_LABELS = [['overview', 'Overview'], ['profile', 'Profile'], ['resumes', 'Resumes'], ['practice', 'Practice'], ['jobs', 'Jobs'], ['money', 'Orders and money'], ['learning', 'Learning'], ['support', 'Support'], ['activity', 'Activity']];
export const USER_TABS = {
  owner: USER_TAB_LABELS.map(([k]) => k),
  support: ['overview', 'money', 'support'],
};
export const USER_ACTIONS = {
  owner: ['resend_verification', 'pause', 'unpause', 'sign_out', 'open_ticket', 'export', 'delete'],
  support: ['resend_verification', 'pause', 'unpause', 'sign_out', 'open_ticket', 'export'],
};
/** The tabs a role sees (none without the customers section). */
export const userTabs = (role) => (ROLES[role]?.can.includes('customers') ? USER_TABS[role] || [] : []);
