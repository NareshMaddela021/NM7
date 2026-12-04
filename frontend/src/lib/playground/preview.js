// The web and React preview: the visitor's page runs in /engines/preview/frame.html inside an iframe with
// sandbox="allow-scripts" only. Without allow-same-origin the frame has an opaque origin ("null"): it can't read
// nm7.si's cookies, localStorage or the page around it, and its own Content-Security-Policy (vercel.json) blocks
// every connection. The page talks to it only with postMessage:
//   frame -> page   { type: 'nm7-ready' }   then   'nm7-console' { level, text } · 'nm7-error' { text } · 'nm7-done'
//   page -> frame   { type: 'nm7-run', id, origin, html, css, js, libs }   (libs: React's own code, for React)
// A new frame is made for every run, so nothing is left over from the last one.

export const FRAME_SRC = '/engines/preview/frame.html';
export const SANDBOX = 'allow-scripts';
const TYPES = new Set(['nm7-ready', 'nm7-console', 'nm7-error', 'nm7-done']);

/** Is this message really from our preview frame? It must come from that frame's window, from an opaque origin
 * (the sandbox), and be one of our message types. Anything else (another site, another frame, the visitor's code
 * pretending) is ignored. */
export function fromFrame(ev, frameWindow) {
  if (!ev || !frameWindow || ev.source !== frameWindow || ev.origin !== 'null') return null;
  const d = ev.data;
  if (!d || typeof d !== 'object' || !TYPES.has(d.type)) return null;
  return { type: d.type, level: ['warn', 'error'].includes(d.level) ? d.level : 'log', text: String(d.text ?? '').slice(0, 20_000) };
}

/** The run message for a web page (index.html, style.css, script.js). */
export const webJob = (files, id) => ({
  type: 'nm7-run', id, html: files['index.html'] || '', css: files['style.css'] || '', js: files['script.js'] || '', libs: [],
});

const REQUIRE_SHIM = "var exports={},module={exports:exports};function require(n){if(n==='react')return React;if(n==='react-dom'||n==='react-dom/client')return ReactDOM;throw new Error('Only react and react-dom can be imported here.');}";

/** The run message for React: React and ReactDOM (served from nm7.si) first, then the compiled App. */
export const reactJob = (compiled, libs, css, id) => ({
  type: 'nm7-run', id, html: '<div id="root"></div>', css: css || '', js: compiled, libs: [...libs, REQUIRE_SHIM],
});

let reactCode;
/** React 18's browser builds, from nm7.si (the files are part of the build; nothing comes from another site). */
export function reactLibs() {
  reactCode ||= Promise.all([
    import('nm7-umd/react/umd/react.production.min.js?url'),
    import('nm7-umd/react-dom/umd/react-dom.production.min.js?url'),
  ]).then((urls) => Promise.all(urls.map(({ default: u }) => fetch(u).then((r) => { if (!r.ok) throw new Error('React could not load.'); return r.text(); }))))
    .catch((e) => { reactCode = undefined; throw e; });
  return reactCode;
}
