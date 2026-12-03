// AI referral counter: only AI assistants' host names leave the browser, never the full link, never when signed in.
import { describe, expect, it } from 'vitest';
import { aiHost, aiUtm, aiVisitBody } from './aiVisit';

describe('aiHost', () => {
  it.each([
    ['https://chatgpt.com/', 'chatgpt.com'],
    ['https://chat.openai.com/c/123?x=1', 'chat.openai.com'],
    ['https://www.perplexity.ai/search/abc', 'www.perplexity.ai'],
    ['https://claude.ai/chat/xyz', 'claude.ai'],
    ['https://gemini.google.com/app', 'gemini.google.com'],
    ['https://copilot.microsoft.com/', 'copilot.microsoft.com'],
    ['perplexity.ai', 'perplexity.ai'],
    ['https://www.google.com/', ''],
    ['https://chatgpt.com.evil.example/', ''],
    ['https://notchatgpt.com/', ''],
    ['', ''],
    [undefined, ''],
  ])('%s -> %s', (ref, want) => { expect(aiHost(ref)).toBe(want); });
});

describe('aiVisitBody', () => {
  it('sends the host only, not the full referrer link', () => {
    const b = aiVisitBody({ referrer: 'https://chatgpt.com/c/secret-chat-id?q=me', search: '', path: '/jobs/python-developer' });
    expect(b).toEqual({ ref: 'chatgpt.com', utm: '', path: '/jobs/python-developer' });
    expect(JSON.stringify(b)).not.toContain('secret-chat-id');
  });
  it('counts utm_source=chatgpt.com when the referrer is missing', () => {
    expect(aiUtm('?utm_source=chatgpt.com')).toBe('chatgpt.com');
    expect(aiVisitBody({ referrer: '', search: '?utm_source=chatgpt.com', path: '/' })).toEqual({ ref: '', utm: 'chatgpt.com', path: '/' });
  });
  it('sends nothing for other referrers or a signed-in browser', () => {
    expect(aiVisitBody({ referrer: 'https://www.google.com/', search: '?utm_source=newsletter', path: '/' })).toBeNull();
    expect(aiVisitBody({ referrer: 'https://chatgpt.com/', search: '', path: '/', signedIn: true })).toBeNull();
  });
});
