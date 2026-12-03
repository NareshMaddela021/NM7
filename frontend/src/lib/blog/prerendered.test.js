import { describe, expect, it } from 'vitest';
import { prerendered, readPrerendered } from './prerendered';

const doc = (inner) => ({
  getElementById: (id) => (id === 'root' ? { innerHTML: `<header>H</header><main id="main" class="container blog">${inner}</main>`, querySelector: (s) => (s === 'main.blog' && inner !== null ? { innerHTML: inner } : null) } : null),
});

describe('the pre-rendered blog page, kept while the app loads', () => {
  it('keeps the whole page and the inside of <main> for a blog address', () => {
    expect(readPrerendered(doc('<h1>Blog</h1>'), '/blog/')).toEqual({ path: '/blog', page: '<header>H</header><main id="main" class="container blog"><h1>Blog</h1></main>', main: '<h1>Blog</h1>' });
  });
  it('nothing for other pages or an app shell without a pre-rendered blog', () => {
    expect(readPrerendered(doc('<h1>x</h1>'), '/jobs')).toBeNull();
    expect(readPrerendered(doc(null), '/blog')).toBeNull();
    expect(readPrerendered(doc(' '), '/blog')).toBeNull(); // the build had no posts: an empty <main>
    expect(readPrerendered(null, '/blog')).toBeNull();
  });
  it('outside a browser (tests, build) there is nothing saved', () => {
    expect(prerendered('/blog')).toBeNull();
  });
});
