// The phone bottom bar of the job seeker / student dashboard (/me). Auto Apply takes the second slot while Admin's
// Auto Apply switch is on (site flags -> autoApply); My orders then lives in the More sheet. With the switch off the
// bar is as before (My orders in the second slot, Auto Apply in More). Desktop's side menu is unchanged.
// PR D1: the menu calls the job search Jobs, so the bar does too; My applications is Applications.
export const phoneTabs = (autoApplyOn) => ['home', autoApplyOn ? 'auto' : 'orders', 'resumes', 'jobs'];
export const TAB_LABELS = {
  home: 'Home', orders: 'Orders', auto: 'Auto Apply', resumes: 'Resumes', templates: 'Templates', findjobs: 'Jobs', jobs: 'Applications', messages: 'Messages', profile: 'Profile',
  roles: 'Roles', learn: 'Learning', practice: 'Practice', prep: 'Prep', playground: 'Code', offercheck: 'Offers', feedback: 'Feedback',
  programs: 'Projects', guidance: 'Guidance', progress: 'Progress', ats: 'ATS', covers: 'Covers', certificates: 'Certificates',
  integrations: 'Connect', hire: 'Join', skills: 'Skills', share: 'Share', groups: 'Groups', launch: 'Launch',
  payments: 'Payments', upgrade: 'Upgrade', settings: 'Settings', help: 'Help',
  contests: 'Contests', promptchallenges: 'Prompts', // PR MS
  matches: 'For you', savedjobs: 'Saved', autoresults: 'Results', alerts: 'Alerts', // PR J
};
/** A short label for the bottom bar (people may put any item there with Edit menu). */
export const tabLabel = (k, fallback = k) => TAB_LABELS[k] || fallback;
