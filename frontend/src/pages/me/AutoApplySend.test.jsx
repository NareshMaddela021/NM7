// Auto Apply v2 phase B: Ready to send (system, match %, "All checked" or "N to check"), the review (a source chip on
// every answer, risky and unsure ones to check, the Job Profile name, the resume with Change, the truth tick never
// pre-ticked) and "Send to the helper" locked until everything is checked and ticked; the proof receipt in
// My applications (answers with sources, timeline, screenshot, Mark as interview / rejected).
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { Review, SendList, aaAnswer, checkWords, lockedWhy } from './AutoApplySend';
import { ReceiptView, SOURCES } from './AppReceipt';

vi.mock('../../components/ui', () => ({ useToast: () => () => {} }));

const row = (key, over = {}) => ({ key, label: key, value: '', source: 'resume', must: false, kind: 'text', confirmed: false, ...over });
const REVIEW = {
  id: 'i1', job: { title: 'Junior Data Analyst', company: 'Zeta Retail' }, score: 82, system: 'greenhouse', systemLabel: 'Greenhouse',
  applyUrl: 'https://boards.greenhouse.io/zeta/1', closed: false,
  items: [
    row('name', { label: 'Full name', value: 'Sai V Reddy', source: 'profile' }),
    row('p:email', { label: 'Email', value: 'sai@example.com', source: 'profile' }),
    row('p:college', { label: 'College', value: 'JNTU', source: 'resume' }),
    row('aa:expected_ctc', { label: 'Expected CTC', source: 'unsure', must: true, kind: 'always', field: 'expected_ctc', saved: null }),
    row('aa:notice', { label: 'Notice period', value: '30 days', source: 'profile', must: true, kind: 'always', field: 'notice', saved: '30_days' }),
    row('x:abc', { label: 'Do you need visa sponsorship?', source: 'unsure', must: true, options: ['Yes', 'No'] }),
    row('x:def', { label: 'Why this company?', value: 'I like retail data.', source: 'checked', must: true, confirmed: true }),
  ],
  left: [{ text: 'Gender', why: 'personal' }],
  toCheck: 3, allChecked: false, truthful: false, locked: true, submittedAt: null,
  resume: { id: '', name: 'Sai_V_Reddy_Resume.pdf', tailored: true, options: [{ id: 'r1', name: 'Main' }] },
};
const page = (d) => renderToStaticMarkup(<Review id="i1" first={d} />);
const submitTag = (h) => /<button[^>]*data-testid="snd-submit"[^>]*>/.exec(h)[0];
const truthTag = (h) => /<input[^>]*data-testid="snd-truth"[^>]*>/.exec(h)[0];

describe('Ready to send', () => {
  it('each job with its system, match % and All checked / N to check', () => {
    const items = [
      { id: 'a', job: { title: 'Analyst', company: 'Zeta' }, score: 82, systemLabel: 'Workday', toCheck: 3, allChecked: false, ready: false },
      { id: 'b', job: { title: 'SQL Analyst', company: 'Acme' }, score: 75, systemLabel: 'Lever', toCheck: 0, allChecked: true, ready: false },
    ];
    const h = renderToStaticMarkup(<SendList items={items} onReview={() => {}} />);
    expect(h).toContain('Workday');
    expect(h).toContain('Lever');
    expect(h).toContain('match 82%');
    expect(h).toContain('3 to check');
    expect(h).toContain('All checked');
    expect(checkWords({ allChecked: false, toCheck: 1 })).toBe('1 to check');
    expect(renderToStaticMarkup(<SendList items={[]} onReview={() => {}} />)).toContain('data-testid="snd-empty"');
  });
});

describe('the review before sending', () => {
  it('every answer has a source chip; unsure and risky ones are to check; the name is the Job Profile name', () => {
    const h = page(REVIEW);
    expect((h.match(/data-testid="src-chip"/g) || []).length).toBe(REVIEW.items.length);
    for (const [words] of Object.values(SOURCES)) expect(h).toContain(words);
    expect((h.match(/data-testid="snd-must"/g) || []).length).toBe(3);
    expect(h).toContain('Sai V Reddy');
    expect(h).toContain('Full name (from your Job Profile)');
    expect(h).toContain('Empty: nm7 never guesses this');
    expect(h).toContain('Keep “30 days”'); // a remembered answer, still shown for confirmation
    expect(h).toContain('data-testid="snd-left"');
  });

  it('the resume is shown with Change', () => {
    const h = page(REVIEW);
    expect(h).toContain('Sai_V_Reddy_Resume.pdf');
    expect(h).toContain('Tailored for this job by nm7');
    expect(h).toContain('data-testid="snd-resume-change"');
  });

  it('Send to the helper is locked until every answer is checked and the box is ticked; the box is never pre-ticked', () => {
    let h = page(REVIEW);
    expect(truthTag(h)).not.toMatch(/checked/);
    expect(submitTag(h)).toMatch(/disabled/);
    expect(h).toContain('Locked: 3 answers still to check, and tick “Everything above is true about me”.');
    h = page({ ...REVIEW, toCheck: 0, allChecked: true, items: REVIEW.items.map((r) => ({ ...r, confirmed: true, source: 'checked' })) });
    expect(submitTag(h)).toMatch(/disabled/); // all checked, not ticked
    expect(h).toContain('Locked: Tick “Everything above is true about me”.');
    h = page({ ...REVIEW, toCheck: 1, truthful: true });
    expect(submitTag(h)).toMatch(/disabled/); // ticked, one left
    h = page({ ...REVIEW, toCheck: 0, allChecked: true, truthful: true, locked: false });
    expect(submitTag(h)).not.toMatch(/disabled=""/);
    expect(truthTag(h)).toMatch(/checked/);
    expect(h).not.toContain('data-testid="snd-why"');
    expect(lockedWhy({ toCheck: 0, truthful: true })).toBe('');
  });

  it('once locked in: the helper fills these answers and the student presses Submit on the company site', () => {
    const h = page({ ...REVIEW, toCheck: 0, allChecked: true, truthful: true, locked: false, submittedAt: Date.now() });
    expect(h).toContain('data-testid="snd-done"');
    expect(h).toContain('press Submit there yourself');
    expect(h).not.toContain('data-testid="snd-submit"');
  });

  it('Always ask me answers are checked before they go (never guessed)', () => {
    expect(aaAnswer('experience', { years: '', months: '' }).problem).toMatch(/0 to 50/);
    expect(aaAnswer('experience', { years: '0', months: '' }).answer).toEqual({ experience: { years: 0, months: 0 } });
    expect(aaAnswer('current_ctc', { value: '0' }).answer).toEqual({ currentCtc: 0 });
    expect(aaAnswer('expected_ctc', { value: '0' }).problem).toMatch(/more than 0/);
    expect(aaAnswer('expected_ctc', { value: '6.5' }).answer).toEqual({ expectedCtc: 6.5 });
    expect(aaAnswer('work_auth', { value: '' }).problem).toBe('Pick one.');
    expect(aaAnswer('work_auth', { value: 'india' }).answer).toEqual({ workAuth: 'india' });
  });
});

describe('the proof receipt', () => {
  const R = {
    key: 'k1', company: 'Zeta Retail', role: 'Analyst', status: 'applied', system: 'Greenhouse', resumeName: 'Main',
    answers: [{ label: 'Full name', value: 'Sai V Reddy', source: 'profile' }, { label: 'Notice period', value: '30 days', source: 'checked' }],
    coverNote: '', timeline: [{ step: 'prepared', label: 'Prepared by nm7', at: 1 }, { step: 'applied', label: 'You pressed Submit on the company’s site', at: 2 }],
    screenshot: { at: Date.now(), size: 1200 }, screenshotDays: 180, canMark: true,
  };
  const view = (r) => renderToStaticMarkup(<ReceiptView r={r} onShowShot={() => {}} onDeleteShot={() => {}} onMark={() => {}} />);

  it('answers with sources, timeline, the screenshot and Mark as interview / rejected', () => {
    const h = view(R);
    expect((h.match(/data-testid="receipt-answer"/g) || []).length).toBe(2);
    expect(h).toContain('Checked by you');
    expect(h).toContain('Prepared by nm7');
    expect(h).toContain('Kept 180 days, only for you.');
    expect(h).toContain('data-testid="receipt-show-shot"');
    expect(h).toContain('data-testid="receipt-delete-shot"');
    expect(h).toContain('Mark as interview');
    expect(h).toContain('Mark as rejected');
  });

  it('no screenshot, and an application updated by the company cannot be marked', () => {
    const h = view({ ...R, screenshot: null, canMark: false });
    expect(h).toContain('data-testid="receipt-no-shot"');
    expect(h).not.toContain('Mark as interview');
  });
});
