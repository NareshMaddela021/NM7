// Vercel Edge Function: the first HTML of job, company and salary pages, with their real title, description,
// canonical, words and Google JobPosting data in it (src/lib/seo/botReady.js says how). vercel.json rewrites
// /jobs/<slug>, /companies/<slug>, /salaries and /salaries/<role> here for every visitor, people and robots alike.
// Vercel's CDN keeps each answer for a few minutes (s-maxage) and serves a stale copy while it refreshes.
import { handle } from '../src/lib/seo/botReady.js';

export const config = { runtime: 'edge' };

export default function page(request) {
  return handle(request, { env: process.env });
}
