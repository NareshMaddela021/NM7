// The mock test report's weak topics and skipped counts: only answered questions make a topic weak (the server marks
// them; at most 5 are shown, weakest first), a note above them when over half the test was skipped, only that note
// when nothing was answered, and the questions skipped per section in the section table.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { Report } from './MockReport';

const NOTE = /You skipped (\d+) of (\d+) questions\. There are no minus marks, so answer every question next time\./;
const mcq = (id, n, answered) => ({
  id, name: id, kind: 'aptitude', seconds: 600, score: 0, max: n, accuracy: 0, usedSeconds: 60, avgSeconds: 3,
  count: n, answered, skipped: n - answered,
  items: Array.from({ length: n }, (_, k) => ({ qid: `apt-percentages-e${k + 1}`, topic: 'percentages', level: 'easy', choice: k < answered ? 0 : null, answer: 1, right: false, seconds: 3 })),
});
const coding = (submitted) => ({
  id: 'coding', name: 'Coding', kind: 'coding', seconds: 1800, score: 0, max: 20, accuracy: 0, usedSeconds: 0, avgSeconds: 0,
  count: 2, answered: submitted, skipped: 2 - submitted,
  problems: [0, 1].map((k) => ({ pid: `basics-e${k + 1}`, topic: 'basics', level: 'easy', type: 'code', code: '', result: k < submitted ? { passed: 0, total: 3, verdict: 'wrong', cases: [] } : null, marks: 0, max: 10 })),
});
const topic = (t, pct, answered, weak = true) => ({ kind: 'aptitude', topic: t, right: Math.round((pct * answered) / 100), answered, skipped: 0, total: answered, pct, level: 'easy', weak });
const report = (sections, topics = []) => ({ id: 'r1', name: 'General campus test', startedAt: 1, summary: { score: 0, max: 80, pct: 0 }, honesty: {}, blocks: {}, sections, topics });
const draw = (r) => renderToStaticMarkup(<MemoryRouter><Report report={r} /></MemoryRouter>);
// the Practise links only (a weak aptitude topic also has its lesson links, mk-weak-lessons-<topic>)
const weakIds = (html) => [...html.matchAll(/data-testid="mk-weak-([a-z]+-[a-z-]+)"/g)].map((m) => m[1]).filter((id) => !id.startsWith('lessons-'));

describe('mock report: weak topics and skipped questions', () => {
  it('the section table shows the questions skipped in each section', () => {
    const out = draw(report([mcq('numerical', 20, 2), mcq('reasoning', 20, 20), coding(1)]));
    expect(out).toContain('<th scope="col">Skipped</th>');
    expect(out).toMatch(/data-testid="mk-skipped-numerical">18<span class="xs muted"> of 20/);
    expect(out).toMatch(/data-testid="mk-skipped-reasoning">0<span class="xs muted"> of 20/);
    expect(out).toMatch(/data-testid="mk-skipped-coding">1<span class="xs muted"> of 2/);
  });

  it('over half skipped: the note with the right counts above the weak topics', () => {
    const sections = [mcq('numerical', 20, 2), mcq('reasoning', 20, 1), mcq('verbal', 18, 1), coding(0)];
    const out = draw(report(sections, [topic('percentages', 0, 2), topic('seating', 0, 1, false)]));
    const m = out.match(NOTE);
    expect(m && [m[1], m[2]]).toEqual(['56', '60']); // the General campus case: 56 of 60 skipped
    expect(out.indexOf('mk-skipped-note')).toBeLessThan(out.indexOf('mk-weak-aptitude-percentages'));
    expect(weakIds(out)).toEqual(['aptitude-percentages']);
    expect(out).toContain('0 of 2 answered right (0%)');
  });

  it('half or fewer skipped: no note', () => {
    const out = draw(report([mcq('numerical', 20, 10), coding(2)], [topic('percentages', 20, 10)]));
    expect(out).not.toMatch(NOTE);
    expect(weakIds(out)).toEqual(['aptitude-percentages']);
  });

  it('nothing answered: only the note, no weak topic list and no "no weak topics" line', () => {
    const out = draw(report([mcq('numerical', 20, 0), mcq('verbal', 20, 0), coding(0)], [topic('percentages', 0, 0, false)]));
    expect(out.match(NOTE).slice(1, 3)).toEqual(['42', '42']);
    expect(weakIds(out)).toEqual([]);
    expect(out).not.toContain('No weak topics');
    expect(out).not.toContain('pp-similar');
  });

  it('at most 5 weak topics, lowest share right first, then the most answered; links open practice pages', () => {
    const topics = [
      topic('seating', 50, 2), topic('percentages', 0, 2), topic('averages-ages', 0, 6), topic('time-work', 20, 5),
      topic('profit-loss', 0, 3), topic('blood-relations', 25, 4), topic('series', 40, 5),
    ];
    const out = draw(report([mcq('numerical', 40, 30)], topics));
    expect(weakIds(out)).toEqual(['aptitude-averages-ages', 'aptitude-profit-loss', 'aptitude-percentages', 'aptitude-time-work', 'aptitude-blood-relations']);
    for (const m of out.matchAll(/data-testid="mk-weak-aptitude-([a-z-]+)" href="([^"]+)"/g)) expect(m[2]).toBe(`/me/practice/aptitude/${m[1]}?level=easy`);
  });
});
