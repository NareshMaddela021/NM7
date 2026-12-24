// Social profile links shown in the site footer, and the sister site. Kept in a module with no imports so the build
// (vite.config.js) can read it for the sitewide Organization JSON-LD: sameAs lists only the links filled in here.
// Leave a link empty to hide that icon (and keep it out of sameAs).
export const SOCIAL = { linkedin: 'https://www.linkedin.com/company/nm7hiring/', instagram: '', youtube: '', x: '' };
export const SISTER_SITE = { name: 'asuraa.ai', url: 'https://asuraa.ai', blurb: 'Learn from creators and mentors' };
