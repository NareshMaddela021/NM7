// Admin roles — the same table as backend/app/admin/roles.py (backend/tests/test_admin_team_rules.py checks that the
// two agree). The screens only hide sections; the server checks. One role per line, kept that way for that test.
export const ROLES = {
  owner: { label: 'Owner', can: ['dashboard', 'orders', 'experts', 'refunds', 'payments', 'customers', 'quality', 'reports', 'settings', 'automation', 'team', 'organizations', 'jobs', 'companies', 'seo'] },
  ops: { label: 'Operations', can: ['dashboard', 'orders', 'experts', 'quality', 'automation', 'jobs', 'companies'] },
  finance: { label: 'Finance', can: ['dashboard', 'payments', 'refunds', 'reports'] },
  support: { label: 'Support', can: ['orders', 'customers', 'refunds'] },
  quality: { label: 'Quality reviewer', can: ['orders', 'quality'] },
  jobs_companies: { label: 'Jobs and companies', can: ['dashboard', 'jobs', 'companies'] },
  colleges: { label: 'Colleges', can: ['dashboard', 'organizations'] },
  content: { label: 'Content', can: ['dashboard', 'seo'] },
  practice: { label: 'Practice', can: ['dashboard', 'jobs'] },
  custom: { label: 'Custom', can: [] },
};

// Custom (PR U2): per person, any of these sections may be ticked. Never Team and access (Owners only).
export const CUSTOM_SECTIONS = ['automation', 'companies', 'customers', 'dashboard', 'experts', 'jobs', 'orders', 'organizations', 'payments', 'quality', 'refunds', 'reports', 'seo', 'settings'];
export const SECTION_LABELS = {
  automation: 'Automation', companies: 'Companies', customers: 'Users and stories', dashboard: 'Dashboard and daily report', experts: 'Experts', jobs: 'Jobs, Auto Apply, skill checks, practice and coding tests',
  orders: 'Orders', organizations: 'Colleges and organizations', payments: 'Payments and invoices', quality: 'Quality', refunds: 'Refunds and disputes', reports: 'Reports', seo: 'SEO and content', settings: 'Settings, prices, codes, courses and learning paths', team: 'Team and access',
};

/** The sections a role opens; Custom: only its ticks (the user's adminSections). */
export const sectionsOf = (role, sections = []) => (role === 'custom' ? (sections || []).filter((s) => CUSTOM_SECTIONS.includes(s)) : ROLES[role]?.can || []);
/** The sections the signed-in admin opens (the menu shows only these). */
export const adminCan = (user) => sectionsOf(user?.adminRole, user?.adminSections);
/** "Custom (jobs, seo)" or the role's label. */
export const roleText = (role, sections = []) => (role === 'custom' && sections?.length ? `Custom (${sections.map((s) => SECTION_LABELS[s]?.split(',')[0] || s).join(', ')})` : ROLES[role]?.label || role);

// Admin > Users, the user page (PR U1): the tabs and actions per role, the same table as USER_TABS / USER_ACTIONS in
// backend/app/admin/roles.py (the server refuses the rest). The PR U2 roles have no Users section, so no row; Custom
// with the Users section ticked gets Support's row.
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
export const userTabs = (role, sections) => (sectionsOf(role, sections).includes('customers') ? USER_TABS[role === 'custom' ? 'support' : role] || [] : []);
