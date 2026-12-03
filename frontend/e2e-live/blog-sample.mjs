// Sample blog for the layout-shift test (blog-cls.spec.mjs): the three test posts plus 67 more, so the list has
// several pages and is too long to be carried inside the page (the app reads /blog/data.json, the slower path).
// Some covers have no size (older posts), like on the live blog.
import { CATEGORIES, POSTS } from '../src/lib/blog/fixtures/hygraph.js';

const more = Array.from({ length: 67 }, (_, i) => ({
  ...POSTS[2],
  id: `sample-${i}`,
  slug: `sample-post-${i}`,
  title: i % 3 ? `Resume tip number ${i} for freshers in India` : `A longer guide, number ${i}: how to write a resume that recruiters and an ATS both read to the end`,
  excerpt: i % 2 ? 'Short and useful.' : 'What to put first, what to leave out, and how to show projects when you have no work experience yet.',
  publishedAt: new Date(Date.UTC(2026, 8, 30) - i * 86400000).toISOString(),
  category: CATEGORIES[i % 2],
  coverImage: i % 4 === 3 ? null : { url: `https://ap-south-1.graphassets.com/abc/sample-${i}.jpg`, width: i % 5 === 4 ? null : 1200, height: i % 5 === 4 ? null : 630 },
}));
export const SAMPLE_POSTS = [...POSTS, ...more];
export { CATEGORIES };
