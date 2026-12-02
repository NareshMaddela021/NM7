// P2e: the weekly report email switch: off shows the consent text and Turn on only after the tick; on shows Turn off;
// Telugu and Hindi strings exist for every English one.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import WEEKLY from '../../i18n/weekly.json';
import { WeeklyReportView, tFor } from './WeeklyReport';

const draw = (d, extra = {}, lang = 'en') => renderToStaticMarkup(
  <WeeklyReportView d={{ minutesPerApplication: 6, ...d }} t={tFor(lang)} agree={false} busy={false} err={false} onAgree={() => {}} onOn={() => {}} onOff={() => {}} {...extra} />,
);

describe('Weekly report email switch', () => {
  it('off: the consent text, and Turn on waits for the tick', () => {
    const out = draw({ on: false });
    expect(out).toContain('Weekly report email');
    expect(out).toContain('I agree: once a week Nm7 emails me');
    expect(out).toMatch(/<button[^>]*disabled=""[^>]*data-testid="weekly-report-turn-on"/);
    expect(out).toContain('about 6 minutes for each application');
    expect(draw({ on: false }, { agree: true })).not.toMatch(/<button[^>]*disabled=""[^>]*data-testid="weekly-report-turn-on"/);
  });
  it('on: says so, with Turn off', () => {
    const out = draw({ on: true });
    expect(out).toContain('data-testid="weekly-report-on"');
    expect(out).toContain('data-testid="weekly-report-off"');
    expect(out).not.toContain('weekly-report-agree');
  });
  it('shows an error and draws in Telugu', () => {
    expect(draw({ on: false }, { err: true })).toContain('role="alert"');
    expect(draw({ on: false }, {}, 'te')).toContain(WEEKLY.te['weekly.title']);
  });
  it('has Telugu and Hindi for every English string', () => {
    for (const l of ['te', 'hi']) expect(Object.keys(WEEKLY[l]).sort()).toEqual(Object.keys(WEEKLY.en).sort());
  });
});
