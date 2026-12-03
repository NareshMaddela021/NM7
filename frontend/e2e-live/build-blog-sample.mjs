// Production build with the sample blog (e2e-live/blog-sample.mjs) pre-rendered, for the layout-shift test
// (playwright.blogcls.config.mjs). The app is built as the live site (VITE_API_BASE set), but no API runs: the older
// articles are simply not found (a warning), and the page must not jump because of that either.
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { answer } from './hygraph-mock.mjs';
import { SAMPLE_POSTS } from './blog-sample.mjs';

const server = createServer((req, res) => {
  let raw = '';
  req.on('data', (c) => { raw += c; });
  req.on('end', () => {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify(answer(JSON.parse(raw || '{}'), { posts: SAMPLE_POSTS })));
  });
});
await new Promise((resolve) => server.listen(5199, resolve));
const env = { ...process.env, VITE_API_BASE: 'http://localhost:8001', VITE_HYGRAPH_ENDPOINT: 'http://localhost:5199/content', HYGRAPH_BUILD_ENDPOINT: 'http://localhost:5199/content' };
delete env.BLOG_API_BASE;
const code = await new Promise((resolve) => spawn('npx', ['vite', 'build', '--logLevel', 'error'], { stdio: 'inherit', env }).on('exit', resolve));
server.close();
process.exit(code ?? 1);
