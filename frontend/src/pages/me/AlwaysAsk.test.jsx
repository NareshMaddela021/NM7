// Job Profile, "Always ask me" (Auto Apply v2 phase A): the six answers, checked before saving, empty ones cleared
// (never guessed), and the form says they are always shown for confirmation.
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { AlwaysAskForm, toBody, toForm } from './AlwaysAsk';

vi.mock('../../components/ui', () => ({ useToast: () => () => {} }));

const FULL = { experience: { years: 2, months: 6 }, currentCtc: 6.5, expectedCtc: 9, notice: '30_days', relocate: 'yes', workAuth: 'india' };

describe('Always ask me', () => {
  it('round trip: saved answers to the form and back to the API body', () => {
    const { body, problem } = toBody(toForm(FULL));
    expect(problem).toBe('');
    expect(body).toEqual({ answers: FULL, clear: [] });
  });

  it('empty boxes are cleared, never guessed', () => {
    const { body } = toBody(toForm({}));
    expect(body.answers).toEqual({});
    expect(body.clear).toEqual(['experience', 'current_ctc', 'expected_ctc', 'notice', 'relocate', 'work_auth']);
  });

  it('checks the numbers', () => {
    expect(toBody({ ...toForm(FULL), years: '51' }).problem).toMatch(/0 to 50/);
    expect(toBody({ ...toForm(FULL), years: '1.5' }).problem).toMatch(/whole number/);
    expect(toBody({ ...toForm(FULL), months: '12' }).problem).toMatch(/0 to 11/);
    expect(toBody({ ...toForm(FULL), currentCtc: '-1' }).problem).toMatch(/Current CTC/);
    expect(toBody({ ...toForm(FULL), expectedCtc: '0' }).problem).toMatch(/Expected CTC/);
    expect(toBody({ ...toForm(FULL), currentCtc: '0' }).body.answers.currentCtc).toBe(0); // no salary now
  });

  it('the form: every answer, the never-guessed line, private', () => {
    const h = renderToStaticMarkup(<AlwaysAskForm initial={FULL} onSave={vi.fn()} onClear={vi.fn()} />);
    for (const id of ['aa-years', 'aa-months', 'aa-currentCtc', 'aa-expectedCtc', 'aa-notice', 'aa-relocate', 'aa-workAuth', 'aa-save', 'aa-clear']) expect(h).toContain(`data-testid="${id}"`);
    expect(h).toContain('nm7 never guesses them: before a form gets them, you see them and confirm.');
    expect(h).toContain('never shown to an expert');
    expect(h).toContain('Authorised to work in India, no sponsorship needed');
    expect(h).not.toContain('aa-problem');
  });
});

describe('Always ask me on the Job Profile', () => {
  it('stays closed (nothing fetched or shown) until the person opens it', async () => {
    const { default: AlwaysAsk } = await import('./AlwaysAsk');
    const h = renderToStaticMarkup(<AlwaysAsk />);
    expect(h).toContain('data-testid="aa-open"');
    expect(h).not.toContain('data-testid="always-ask"');
  });
});
