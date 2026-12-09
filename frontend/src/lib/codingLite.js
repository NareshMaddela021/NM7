// The small parts of lib/coding.js that pages without the coding problems need (the lesson page, the coding store).
// lib/coding.js holds every coding problem (several MB), so importing it from here would make those pages load it all.
export const LEVEL_NAME = { easy: 'Easy', medium: 'Medium', hard: 'Hard' };

/** The IST calendar day (YYYY-MM-DD) in this browser, for the preview build (the server sends its own). */
export const istToday = (at = Date.now()) => new Date(at + 330 * 60000).toISOString().slice(0, 10);
