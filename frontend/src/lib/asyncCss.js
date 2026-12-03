// The app's main stylesheet is linked with media="print" in the built app shell so it doesn't block the first paint
// (vite.config.js withAsyncCss); switch it on here and draw the app once it has arrived (it is preloaded, so it is
// normally there already; never wait more than 3 s). An inline onload="" handler would do the same, but the
// Content-Security-Policy forbids inline handlers.
/** Switches on the stylesheets linked with data-async-css; resolves when all have loaded (or failed, or `wait` ms passed). */
export function stylesReady(doc = document, wait = 3000) {
  const links = [...doc.querySelectorAll('link[data-async-css]')];
  return Promise.all(links.map((link) => {
    const done = !!link.sheet;
    link.media = 'all';
    if (done) return null;
    return new Promise((ok) => {
      link.addEventListener('load', ok, { once: true });
      link.addEventListener('error', ok, { once: true });
      setTimeout(ok, wait);
    });
  }));
}
