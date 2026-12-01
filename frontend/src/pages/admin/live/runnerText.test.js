import { describe, expect, it } from 'vitest';
import { STATE_TEXT, costText, errorLabel, msText } from './runnerText';

describe('code runner admin text', () => {
  it('says plainly when the runner is not set up', () => {
    expect(STATE_TEXT.not_set_up).toMatch(/RUNNER_URL and RUNNER_SECRET/);
  });
  it('shows the cost only when it is set', () => {
    expect(costText({ set: false })).toMatch(/RUNNER_MONTHLY_COST/);
    expect(costText({ set: true, monthly: 4.5, currency: 'EUR', perRun: 0.003 })).toBe('EUR 4.50 a month (fixed server price) · about EUR 0.0030 a run at this month’s pace');
    expect(costText({ set: true, monthly: 4.5, currency: 'EUR', perRun: null })).toBe('EUR 4.50 a month (fixed server price)');
  });
  it('tells program errors from runner errors', () => {
    expect(errorLabel({ status: 'done', kind: 'compile_error' })).toBe('Didn’t compile');
    expect(errorLabel({ status: 'failed', kind: 'timeout' })).toBe('Runner timed out (runner)');
    expect(errorLabel({ status: 'failed', kind: 'status_502' })).toBe('status 502 (runner)');
  });
  it('formats times', () => {
    expect(msText(null)).toBe('—');
    expect(msText(250)).toBe('250 ms');
    expect(msText(2500)).toBe('2.5 s');
  });
});
