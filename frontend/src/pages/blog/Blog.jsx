// The blog: /blog (newest first, 12 at a time, /blog/page/:page), /blog/category/:slug(/page/:page), search (?q=)
// and /blog/:slug, plus the home page strip.
// The build pre-renders these pages as static HTML for search engines (scripts/prerender-blog.mjs); here the app
// takes over with the same markup.
import { PageArt } from '../../components/PageHero';
import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, Navigate, useLocation, useParams, useSearchParams } from 'react-router-dom';
import Header from '../../components/Header';
import SiteFooter from '../../components/SiteFooter';
import { usePageMeta } from '../../lib/meta';
import { builtIndexNow, builtPostNow, freshIndex, getIndex, getPost, liveIndex, mergeIndex, needsLive } from '../../lib/blog/data';
import { prerendered } from '../../lib/blog/prerendered';
import { PER_PAGE, fmtDate, relatedPosts } from '../../lib/blog/hygraph';
import { faqToHtml, headingCount, richTextToHtml } from '../../lib/blog/richtext';
import { bylineHtml } from '../../lib/blog/byline';
import { faqHtmlFor } from '../../lib/blog/faq';
import { BLOG_DESC, BLOG_TITLE, categoryMeta, pagePath, postMeta } from '../../lib/blog/seo';

/** `ready`: the answer when the page already carries it (then nothing is fetched and there is no loading frame). */
function useAsync(fn, deps, ready = null) {
  const [st, setSt] = useState(ready || { loading: true });
  useEffect(() => {
    if (ready) { setSt(ready); return undefined; }
    let off = false;
    setSt({ loading: true });
    fn().then((data) => !off && setSt({ data }), (error) => !off && setSt({ error }));
    return () => { off = true; };
  }, deps); // eslint-disable-line react-hooks/exhaustive-deps
  return st;
}

/** The post list: what the build saw at once; when that is empty or old, topped up (merged by slug) from Hygraph.
 * A live answer never removes built posts, so a stale or empty CDN answer can't turn the page into "coming soon". */
function useBlogIndex() {
  // the list the page carries is used in the very first frame, so the app draws exactly the pre-rendered page
  const [st, setSt] = useState(() => { const built = builtIndexNow(); return built ? { data: built } : { loading: true }; });
  useEffect(() => {
    let off = false;
    const now = builtIndexNow();
    if (now) {
      if (needsLive(now)) liveIndex().then((fresh) => !off && setSt({ data: mergeIndex(now, fresh) }), () => {});
      return () => { off = true; };
    }
    getIndex().then((built) => {
      if (off) return;
      setSt({ data: built });
      if (needsLive(built)) liveIndex().then((fresh) => !off && setSt({ data: mergeIndex(built, fresh) }), () => {});
    }, () => liveIndex().then((data) => !off && setSt({ data }), (error) => !off && setSt({ error })));
    return () => { off = true; };
  }, []);
  return st;
}

const Meta = ({ p }) => <span className="blog-meta">{fmtDate(p.publishedAt)} · {p.minutes} min read</span>;
const Chip = ({ c }) => (c ? <span className="badge b-neutral blog-chip">{c.name}</span> : null);
const Cover = ({ p, className, eager }) => (p.cover ? <img className={className} src={p.cover.url} alt="" loading={eager ? undefined : 'lazy'} decoding="async" width={p.cover.width || undefined} height={p.cover.height || undefined} /> : null);

export function PostCard({ p, as: H = 'h2' }) {
  return (
    <article className="blog-card">
      <Link to={`/blog/${p.slug}`}>
        <Cover p={p} className="blog-card-img" />
        <span className="blog-card-body"><Chip c={p.category} /><H className="blog-card-title">{p.title}</H><p className="blog-card-excerpt">{p.excerpt}</p><Meta p={p} /></span>
      </Link>
    </article>
  );
}

function Frame({ children }) {
  return (<><Header /><main id="main" className="container blog">{children}</main><SiteFooter /></>);
}

const slugify = (s) => s.toLowerCase().replace(/[^\p{L}\p{M}\p{N}]+/gu, '-').replace(/^-|-$/g, '').slice(0, 60) || 'section';
/** Round W: "On this page" beside a post on a wide screen (1200 px and up), from the article's own headings (each gets an
 *  id to link to), shown when the post has at least two; under it "More to read" (the related posts). */
function useToc(ref, html) {
  const [items, setItems] = useState([]);
  useEffect(() => {
    const box = ref.current;
    if (!box) { setItems([]); return; }
    const used = new Set();
    setItems([...box.querySelectorAll('h2, h3')].map((h) => {
      if (!h.id) { let id = slugify(h.textContent || ''); let n = 2; while (used.has(id) || document.getElementById(id)) id = `${id.replace(/-\d+$/, '')}-${n++}`; h.id = id; }
      used.add(h.id);
      return { id: h.id, text: h.textContent || '', sub: h.tagName === 'H3' };
    }));
  }, [ref, html]);
  return items;
}
/* While the blog loads: the pre-rendered page itself when this is the address it was built for (same HTML, so nothing
   moves), else grey placeholders the size of the real content (no "Loading" line that the content then pushes down). */
const Static = ({ html }) => <div className="blog-static" dangerouslySetInnerHTML={{ __html: html }} />; // safe: the page's own pre-rendered HTML
const Bar = ({ w, h = 16 }) => <span className="blog-skel" style={{ width: w, height: h }} />;
const CardSkeleton = () => (
  <div className="blog-card-skel"><span className="blog-card-img" /><span className="blog-card-body"><Bar w={72} h={24} /><Bar w="90%" h={26} /><Bar w="70%" h={26} /><Bar w="100%" /><Bar w="85%" /><Bar w={140} h={14} /></span></div>
);
const FiltersLoading = () => <div className="blog-filters" aria-hidden="true">{[48, 64, 88, 96].map((w) => <Bar key={w} w={w} h={44} />)}</div>;
const ListLoading = () => <div className="blog-grid" role="status" aria-label="Loading articles">{Array.from({ length: 6 }, (_, i) => <CardSkeleton key={i} />)}</div>;
function PostLoading() {
  return (
    <div className="blog-article blog-loading" role="status" aria-label="Loading the article">
      <Bar w={120} /><Bar w="90%" h={40} /><Bar w="60%" h={40} /><Bar w={220} /><span className="blog-skel blog-cover-skel" />
      {[100, 95, 98, 80, 100, 92].map((w, i) => <Bar key={i} w={`${w}%`} />)}
    </div>
  );
}
const Failed = () => <div className="card stack g8" role="alert"><strong>We couldn’t load the blog.</strong><span className="muted">Check your internet and try again.</span></div>;

export function BlogNotFound() {
  usePageMeta({ title: 'Page not found', description: 'This page doesn’t exist.', noindex: true });
  return (
    <Frame>
      <div className="stack g16" style={{ padding: '72px 0' }}>
        <h1 className="display h2">This page doesn’t exist.</h1>
        <p className="lead">The article may have moved. See the latest posts instead.</p>
        <Link to="/blog" className="btn btn-ink btn-lg" style={{ alignSelf: 'flex-start' }}>Go to the blog</Link>
      </div>
    </Frame>
  );
}

/** Does a post match every word of a search? (title, excerpt and category) */
export function matches(p, q) {
  const hay = `${p.title} ${p.excerpt} ${p.category?.name || ''}`.toLowerCase();
  return q.toLowerCase().split(/\s+/).filter(Boolean).every((w) => hay.includes(w));
}

function Pager({ base, page, pages }) {
  if (pages <= 1) return null;
  return (
    <nav className="blog-pager" aria-label="Pages">
      {page > 1 && <Link to={pagePath(base, page - 1)} rel="prev">Newer articles</Link>}
      <span>Page {page} of {pages}</span>
      {page < pages && <Link to={pagePath(base, page + 1)} rel="next">Older articles</Link>}
    </nav>
  );
}

/** /blog, /blog/page/:page, /blog/category/:slug and /blog/category/:slug/page/:page; ?q= searches every article */
export function BlogList() {
  const { slug, page: pageParam } = useParams();
  const [params, setParams] = useSearchParams();
  const q = (params.get('q') || '').trim();
  const page = pageParam ? Number(pageParam) : 1;
  const st = useBlogIndex();
  const pre = prerendered(useLocation().pathname);
  const [shown, setShown] = useState(PER_PAGE);
  useEffect(() => setShown(PER_PAGE), [slug, page, q]);
  const cat = slug && st.data?.categories.find((c) => c.slug === slug);
  const inCat = useMemo(() => (st.data ? st.data.posts.filter((p) => !slug || p.category?.slug === slug) : []), [st.data, slug]);
  const posts = useMemo(() => (q ? inCat.filter((p) => matches(p, q)) : inCat), [inCat, q]);
  const pages = Math.max(1, Math.ceil(inCat.length / PER_PAGE));
  const start = q ? 0 : (page - 1) * PER_PAGE;
  const base = slug ? `/blog/category/${slug}` : '/blog';
  const m = cat ? categoryMeta(cat, inCat.length, page) : null;
  usePageMeta(cat ? { title: m.title.replace(/ · Nm7$/, ''), description: m.description, noindex: m.noindex } : { title: page > 1 ? `${BLOG_TITLE} · Page ${page}` : BLOG_TITLE, description: BLOG_DESC });
  if (slug && st.data && !cat) return <BlogNotFound />;
  if (pageParam && (!Number.isInteger(page) || page < 2 || (st.data && page > pages))) return <BlogNotFound />;
  const search = (e) => {
    e.preventDefault();
    const v = new FormData(e.currentTarget).get('q')?.toString().trim() || '';
    setParams(v ? { q: v } : {});
  };
  if (st.loading && pre) return <Frame><Static html={pre.main} /></Frame>;
  return (
    <Frame>
      <div className="stack g16">
        <div className="ph-row"><div className="stack g12"><h1 className="display h2">{cat ? cat.name : BLOG_TITLE}</h1>
        <p className="lead">{cat ? `Articles on ${cat.name.toLowerCase()}.` : BLOG_DESC}</p></div><PageArt shape="magnifier" /></div>
        {st.loading && <FiltersLoading />}
        {st.data && (
          <nav className="blog-filters" aria-label="Categories">
            <Link to="/blog" aria-current={!slug ? 'page' : undefined}>All</Link>
            {st.data.categories.map((c) => <Link key={c.slug} to={`/blog/category/${c.slug}`} aria-current={slug === c.slug ? 'page' : undefined}>{c.name}</Link>)}
          </nav>
        )}
        {st.data && inCat.length > PER_PAGE && (
          <form className="blog-search" role="search" onSubmit={search}>
            <input key={q} type="search" name="q" defaultValue={q} aria-label="Search articles" placeholder="Search articles" />
            <button type="submit" className="btn btn-outline">Search</button>
            {q && <Link to={base}>Clear</Link>}
          </form>
        )}
        {q && st.data && <p className="blog-found" role="status">{posts.length === 1 ? '1 article found' : `${posts.length} articles found`} for “{q}”</p>}
      </div>
      {st.loading && <ListLoading />}
      {st.error && <Failed />}
      {st.data && (posts.length === 0
        ? <p className="blog-empty">{q ? 'No articles match your search. Try other words.' : cat ? `No articles on ${cat.name.toLowerCase()} yet — first articles coming soon.` : 'First articles coming soon.'}</p>
        : (
          <>
            <div className="blog-grid">{posts.slice(start, start + shown).map((p) => <PostCard key={p.slug} p={p} />)}</div>
            {posts.length > start + shown && <button type="button" className="btn btn-outline btn-lg" style={{ alignSelf: 'center' }} onClick={() => setShown(shown + PER_PAGE)}>Load more articles</button>}
            {!q && shown === PER_PAGE && <Pager base={base} page={page} pages={pages} />}
          </>
        ))}
    </Frame>
  );
}

/** /blog/:slug */
export function BlogPost() {
  const { slug } = useParams();
  const pre = prerendered(useLocation().pathname);
  const built = builtPostNow(slug); // the post (and its related posts) this page was built for: no loading frame
  const st = useAsync(async () => {
    const idx0 = await getIndex().catch(() => null);
    const moved = idx0?.aliases?.[slug];
    if (moved) return { moved, post: null, related: [] }; // an old slug: the article it moved to
    const [post, idx] = await Promise.all([getPost(slug), freshIndex().catch(() => null)]);
    return { post, related: post && idx ? relatedPosts(post, idx.posts) : [] };
  }, [slug], built?.related ? { data: built } : null);
  const p = st.data?.post;
  const m = p ? postMeta(p) : null;
  usePageMeta(p ? { title: m.title.replace(/ · Nm7$/, ''), description: m.description } : { title: 'Blog', description: BLOG_DESC });
  const html = useMemo(() => (p ? richTextToHtml(p.content) + faqHtmlFor(p, faqToHtml) : ''), [p]);
  const body = useRef(null);
  const toc = useToc(body, html);
  // decided from the article itself (not after it is on screen), so the wide-screen column is there from the first frame
  const hasToc = headingCount(html) > 1 || (st.data?.related.length ?? 0) > 0;
  if (st.data?.moved) return <Navigate to={`/blog/${st.data.moved}`} replace />;
  if (st.data && !p) return <BlogNotFound />;
  if (st.loading && pre) return <Frame><Static html={pre.main} /></Frame>;
  return (
    <Frame>
      {st.loading && <PostLoading />}
      {st.error && <Failed />}
      {p && (
        <>
          <div className={`blog-layout${hasToc ? ' has-toc' : ''}`}>
            {hasToc && (
              <div className="blog-toc">
                {toc.length > 1 && (
                  <nav className="blog-toc-list" aria-label="On this page">
                    <strong className="blog-toc-h">On this page</strong>
                    {toc.map((h) => <a key={h.id} href={`#${h.id}`} data-sub={h.sub || undefined}>{h.text}</a>)}
                  </nav>
                )}
                {st.data.related.length > 0 && (
                  <nav className="blog-toc-list" aria-label="More to read">
                    <strong className="blog-toc-h">More to read</strong>
                    {st.data.related.map((r) => <Link key={r.slug} to={`/blog/${r.slug}`}>{r.title}</Link>)}
                  </nav>
                )}
              </div>
            )}
            <article className="blog-article">
              <nav className="blog-crumbs" aria-label="Breadcrumb"><Link to="/blog">Blog</Link>{p.category && <> / <Link to={`/blog/category/${p.category.slug}`}>{p.category.name}</Link></>}</nav>
              <h1 className="display h2">{p.title}</h1>
              {/* safe: bylineHtml escapes every text (lib/blog/byline.js); the same markup as the pre-render */}
              <p className="blog-byline" dangerouslySetInnerHTML={{ __html: bylineHtml(p) }} />
              <Cover p={p} className="blog-cover" eager />
              {/* safe: richTextToHtml escapes every text and only emits known tags (see lib/blog/richtext.js) */}
              <div ref={body} className="blog-content" dangerouslySetInnerHTML={{ __html: html }} />
            </article>
            <aside className="blog-cta" aria-label="Free resume scan">
              <strong>Is your resume ATS-ready?</strong>
              <span>See your score and every issue in seconds.</span>
              <Link className="btn btn-ink" to="/pricing#scan">Scan your resume free</Link>
            </aside>
          </div>
          {st.data.related.length > 0 && (
            <section className="blog-related" aria-labelledby="blog-related-h">
              <h2 id="blog-related-h">Related articles</h2>
              <div className="blog-grid">{st.data.related.map((r) => <PostCard key={r.slug} p={r} as="h3" />)}</div>
            </section>
          )}
        </>
      )}
    </Frame>
  );
}

/** Home page: the latest 3 posts, only when there are any. */
export function BlogStrip() {
  const posts = useBlogIndex().data?.posts.slice(0, 3) || [];
  if (!posts.length) return null;
  return (
    <section className="h-pad" aria-labelledby="blog-strip-t">
      <div className="h-wrap stack g24">
        <div className="row between g12" style={{ alignItems: 'flex-end' }}>
          <h2 id="blog-strip-t" className="h-sec-title">From the blog</h2>
          <Link to="/blog">All articles</Link>
        </div>
        <div className="blog-grid">{posts.map((p) => <PostCard key={p.slug} p={p} as="h3" />)}</div>
      </div>
    </section>
  );
}
