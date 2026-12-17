// @vitest-environment happy-dom
// Prompt challenges in the preview build (no server): the roles page (all 15 roles live, none Coming later), a
// role's list (50 challenges, the level filter), and the challenge page: scenario, output shape, 2 samples and the
// hidden-inputs note on the left; the prompt box with its exact token count, the personal-data warning, Check my
// prompt, Run on AI disabled (Coming later) on the right; the score card (75 + 25) with met and missed must-haves and
// hints; the reference prompt only after 90. Also the AI course's Prompting chapter link. Fake data only.
import { afterEach, describe, expect, it } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import PromptChallenges, { PromptRole } from './PromptChallenges';
import PromptChallenge, { WARNING } from './PromptChallenge';
import InCoursePractise from '../courses/practise/InCoursePractise';
import { practiseLink } from '../../../lib/promptChallenges/links';
import { loadRole } from '../../../lib/promptChallenges';
import { loadTokenizer } from '../../../lib/promptChallenges/tokenizer';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let root; let host;
const flush = async (n = 6) => { for (let i = 0; i < n; i += 1) await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); };
async function mount(path) {
  host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
  await act(async () => root.render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/me/practice/prompt-challenges" element={<PromptChallenges />} />
        <Route path="/me/practice/prompt-challenges/:role" element={<PromptRole />} />
        <Route path="/me/practice/prompt-challenges/:role/:id" element={<PromptChallenge />} />
      </Routes>
    </MemoryRouter>,
  ));
  await flush();
  if (/ai-e01$/.test(path)) await until(() => host.querySelector('[data-testid="pc-page"]'));
}
async function until(ok) { for (let i = 0; i < 100 && !ok(); i += 1) await flush(1); }
const $ = (id) => host.querySelector(`[data-testid="${id}"]`);
const type = async (text) => {
  const ta = $('pc-prompt');
  const set = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  await act(async () => { set.call(ta, text); ta.dispatchEvent(new Event('input', { bubbles: true })); });
  await flush(2);
};
const click = async (el) => { await act(async () => { el.click(); }); await flush(); };
afterEach(() => { act(() => root.unmount()); host.remove(); try { localStorage.clear(); } catch { /* none */ } });

describe('Prompt challenges, roles and lists', () => {
  it('shows 15 roles: Data Analyst, Business Analyst, BI Analyst, Data Scientist, Data Engineer, ML Engineer, AI/GenAI Engineer, Product Analyst, Financial Analyst, Data Quality / Annotation, Customer support, HR / Recruiter, Developer, Marketing and Sales, all open', async () => {
    await mount('/me/practice/prompt-challenges');
    expect(host.querySelectorAll('.pc-roles > li')).toHaveLength(15);
    expect($('pc-role-data-analyst').tagName).toBe('A');
    expect($('pc-role-ai-genai-engineer').getAttribute('href')).toBe('/me/practice/prompt-challenges/ai-genai-engineer');
    expect($('pc-role-business-analyst').getAttribute('href')).toBe('/me/practice/prompt-challenges/business-analyst');
    expect($('pc-role-bi-analyst').tagName).toBe('A');
    expect($('pc-role-data-scientist').getAttribute('href')).toBe('/me/practice/prompt-challenges/data-scientist');
    expect($('pc-role-data-engineer').tagName).toBe('A');
    expect($('pc-role-ml-engineer').getAttribute('href')).toBe('/me/practice/prompt-challenges/ml-engineer');
    expect($('pc-role-product-analyst').tagName).toBe('A');
    expect($('pc-role-financial-analyst').getAttribute('href')).toBe('/me/practice/prompt-challenges/financial-analyst');
    expect($('pc-role-data-quality-annotation').tagName).toBe('A');
    expect($('pc-role-customer-support').getAttribute('href')).toBe('/me/practice/prompt-challenges/customer-support');
    expect($('pc-role-hr-recruiter').tagName).toBe('A');
    expect($('pc-role-developer').getAttribute('href')).toBe('/me/practice/prompt-challenges/developer');
    expect($('pc-role-marketing').tagName).toBe('A');
    expect($('pc-role-sales').getAttribute('href')).toBe('/me/practice/prompt-challenges/sales');
    expect(host.querySelectorAll('.pc-roles > li > a.pc-role')).toHaveLength(15);
    expect(host.querySelectorAll('[data-later]')).toHaveLength(0);
    expect(host.textContent).not.toContain('Coming later');
    await until(() => $('pc-progress-data-analyst').textContent.includes(' of '));
    expect($('pc-progress-data-analyst').textContent).toBe('0 of 50 at 90 or more');
  });

  it('lists a role\'s 50 challenges and filters by level', async () => {
    await mount('/me/practice/prompt-challenges/ai-genai-engineer');
    await until(() => $('pc-list'));
    expect($('pc-list').children).toHaveLength(50);
    expect($('pc-row-ai-e01').textContent).toContain('Sort support emails in one line');
    await click($('pc-level-hard'));
    expect($('pc-list').children).toHaveLength(10);
  });

  it('lists Sales, the last role to open, with its 50 challenges', async () => {
    await mount('/me/practice/prompt-challenges/sales');
    await until(() => $('pc-list'));
    expect($('pc-list').children).toHaveLength(50);
    await click($('pc-level-hard'));
    expect($('pc-list').children).toHaveLength(10);
  });

  it('says a role that does not exist is not here', async () => {
    await mount('/me/practice/prompt-challenges/no-such-role');
    await until(() => host.querySelector('[role="alert"]'));
    expect(host.textContent).toContain('This role isn\'t here.');
  });
});

describe('Prompt challenges, the challenge page', () => {
  it('shows the task on the left and the prompt box, warning and buttons on the right', async () => {
    await loadTokenizer();
    await mount('/me/practice/prompt-challenges/ai-genai-engineer/ai-e01');
    expect(host.querySelector('h1').textContent).toBe('Sort support emails in one line');
    expect(host.querySelector('.pc-brief [data-testid="pc-scenario"]')).not.toBeNull();
    expect($('pc-output').textContent).toContain('Billing, Technical, Account, Other');
    expect($('pc-sample-0')).not.toBeNull();
    expect($('pc-sample-1')).not.toBeNull();
    expect($('pc-sample-2')).toBeNull();
    expect($('pc-hidden').textContent).toBe('6 more inputs like these are used when Run on AI arrives.');
    expect(host.querySelector('.pc-work [data-testid="pc-prompt"]')).not.toBeNull();
    expect($('pc-warning').textContent).toBe(WARNING);
    expect($('pc-warning').textContent).toMatch(/Never paste personal or customer data/);
    expect($('pc-run').disabled).toBe(true);
    expect(host.querySelector('#pc-later').textContent).toBe('Coming later');
    expect($('pc-check').disabled).toBe(true); // nothing typed yet
    expect($('pc-reference')).toBeNull();
  });

  it('counts tokens live with the real tokenizer', async () => {
    const count = await loadTokenizer();
    await mount('/me/practice/prompt-challenges/ai-genai-engineer/ai-e01');
    await type('Classify the email.');
    expect($('pc-tokens').textContent).toBe(`${count('Classify the email.')} tokens`);
  });

  it('scores a partial prompt: checklist and token parts, met and missed must-haves with hints, no reference yet', async () => {
    await loadTokenizer();
    await mount('/me/practice/prompt-challenges/ai-genai-engineer/ai-e01');
    await type('Classify the email as Billing, Technical, Account or Other.');
    await click($('pc-check'));
    expect($('pc-part-checklist').textContent).toContain('30 / 75');
    expect($('pc-part-tokens').textContent).toContain('/ 25');
    expect($('pc-must-task').hasAttribute('data-ok')).toBe(true);
    expect($('pc-must-labels').hasAttribute('data-ok')).toBe(true);
    expect($('pc-must-one-line').hasAttribute('data-ok')).toBe(false);
    expect($('pc-hint-one-line').textContent).toBe('Say the answer must fit on one line.');
    expect($('pc-hint-task')).toBeNull();
    expect(host.querySelectorAll('.pc-must svg')).toHaveLength(5); // marks are icons, never characters
    expect($('pc-reference')).toBeNull();
  });

  it('shows the top reference prompt after reaching 90, and keeps the best prompt for next time', async () => {
    await loadTokenizer();
    const file = await loadRole('ai-genai-engineer');
    const c = file.challenges.find((x) => x.id === 'ai-e01');
    await mount('/me/practice/prompt-challenges/ai-genai-engineer/ai-e01');
    await type(c.reference);
    await click($('pc-check'));
    expect($('pc-total').textContent).toBe('100 / 100');
    expect($('pc-reference').textContent).toContain(c.reference);
    act(() => root.unmount()); host.remove();
    await mount('/me/practice/prompt-challenges/ai-genai-engineer/ai-e01');
    expect($('pc-prompt').value).toBe(c.reference); // the best attempt comes back
    expect($('pc-passed')).not.toBeNull();
    expect($('pc-reference')).not.toBeNull();
  });
});

describe('the AI course link', () => {
  it('the Prompting chapter\'s Coding practice part names Prompt challenges, with no link out of the course (PR L7)', async () => {
    expect(practiseLink({ id: 'ai-3-1', course: 'ai', chapter: 3 }).to).toBe('/me/practice/prompts?tab=challenges');
    host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
    await act(async () => root.render(<MemoryRouter><InCoursePractise lesson={{ id: 'ai-3-1', course: 'ai', chapter: 3, practice: [] }} t={(k) => k} solved={[]} /></MemoryRouter>));
    expect($('cx-prompt-challenges').textContent).toContain('Try Prompt challenges');
    expect(host.querySelector('a')).toBeNull();
  });
});
