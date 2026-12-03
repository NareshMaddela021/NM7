// The pre-rendered blog page (scripts/prerender-blog.mjs) as it came from the server, read once when the app starts,
// before React draws over it. While the blog's code and data are still on their way, the app shows this same HTML
// instead of a "Loading" line, so the page doesn't blank out and nothing moves (layout shift, CLS). Only for the
// address the page was built for; after the visitor moves to another page it is not used.
const norm = (p) => String(p || '').replace(/\/+$/, '') || '/';

export function readPrerendered(doc, path) {
  const root = doc?.getElementById?.('root');
  const main = root?.querySelector?.('main.blog');
  if (!main?.innerHTML.trim() || !norm(path).startsWith('/blog')) return null; // an empty shell (build had no posts): nothing to keep
  return { path: norm(path), page: root.innerHTML, main: main.innerHTML };
}

const saved = typeof document === 'undefined' ? null : readPrerendered(document, window.location.pathname);

/** { page: the whole pre-rendered #root HTML, main: what was inside <main> } for this address, else null. */
export const prerendered = (path) => (saved && saved.path === norm(path) ? saved : null);
