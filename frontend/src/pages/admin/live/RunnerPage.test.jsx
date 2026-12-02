// Admin -> Code runner: the numbers card shows the queue, runs per language, errors and the cost in plain words.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { RunnerNumbers } from './RunnerPage';

const n = {
  days: 30, total: 3, last24h: 2, avgMs: 200, programErrors: 1, runnerErrors: 1,
  queue: { running: 1, waiting: 2, concurrent: 2, maxWaiting: 8, rejected: 4 },
  languages: [{ key: 'c', label: 'C', runs: 2, avgMs: 200 }, { key: 'go', label: 'Go', runs: 0, avgMs: null }],
  errors: [{ status: 'done', kind: 'compile_error', count: 1 }, { status: 'failed', kind: 'timeout', count: 1 }],
  cost: { set: true, monthly: 4.5, currency: 'EUR', perRun: 1.5 },
};

describe('code runner numbers', () => {
  it('shows the queue, runs per language, errors and cost', () => {
    const html = renderToStaticMarkup(<RunnerNumbers n={n} />);
    expect(html).toContain('Queue now: 1 running, 2 waiting');
    expect(html).toContain('4 turned away as busy');
    expect(html).toContain('<td>C</td><td>2</td><td>200 ms</td>');
    expect(html).toContain('Didn’t compile: 1');
    expect(html).toContain('Runner timed out (runner): 1');
    expect(html).toContain('EUR 4.50 a month');
  });
  it('says when there are no errors and the cost is not set', () => {
    const html = renderToStaticMarkup(<RunnerNumbers n={{ ...n, errors: [], cost: { set: false } }} />);
    expect(html).toContain('No errors.');
    expect(html).toContain('RUNNER_MONTHLY_COST');
  });
});
