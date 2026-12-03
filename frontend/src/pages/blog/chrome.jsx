// Build time only (vite.config.js loads this with Vite's SSR loader): the page chrome the app draws around the blog
// as static HTML for the pre-rendered blog pages (scripts/prerender-blog.mjs): the header a signed-out visitor sees,
// and the box of the picture beside the list heading (an empty drawing: the app draws the picture into the same box). The static
// page then has the same layout as the app, so nothing on the screen moves when the app takes over (layout shift).
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import Header from '../../components/Header';
import { PageArt } from '../../components/PageHero';

const quiet = (fn) => {
  const err = console.error; // React warns that useLayoutEffect does nothing on the server: expected here
  console.error = () => {};
  try { return fn(); } finally { console.error = err; }
};

export function blogChrome() {
  return quiet(() => ({
    header: renderToStaticMarkup(<MemoryRouter initialEntries={['/blog']}><Header /></MemoryRouter>).replace(/ data-discover="true"/g, ''),
    art: renderToStaticMarkup(<PageArt shape="magnifier" />).replace(/(<svg[^>]*>)[\s\S]*<\/svg>/, '$1</svg>').replace(/ data-testid="ph-art"/, ''),
  }));
}
