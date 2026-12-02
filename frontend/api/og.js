// Vercel Edge Function: the share image (1200 × 630 PNG) of one job (/og/job/<slug>.png) or one blog post
// (/og/blog/<slug>.png), drawn on demand and kept by Vercel's CDN for a day. A missing or closed job answers the
// default image. src/lib/seo/ogImage.js says how; the design is src/lib/seo/ogCard.js.
import { handleOg } from '../src/lib/seo/ogImage.js';

export const config = { runtime: 'edge' };

export default function og(request) {
  return handleOg(request, { env: process.env });
}
