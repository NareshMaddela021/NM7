// Mock company tests, the company pattern-style pieces: the not-affiliated note and the "Not included yet" line, a
// shared block's rows and section indexes, a section's size with SQL, the history's best and trend per test, the SQL
// Submit result kept for the server, SQL report links, and the server's catalog (backend/app/seek/mock/catalog.json)
// pointing only at aptitude groups, topics and SQL topics that exist in this app (or at Pseudocode, which may wait).
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import APT from '../../content/aptitude/topics.json';
import { SQL_TOPICS, judgeRuns } from '../sql';
import { affiliationNote, blockOf, historyByTest, notIncludedLine, practiceLink, sectionRows, sectionSize, sqlSubmission, testKinds, topicName, trendWord } from './index';

const CATALOG = JSON.parse(readFileSync(new URL('../../../../backend/app/seek/mock/catalog.json', import.meta.url), 'utf8'));
const WAITING = 'pseudocode'; // the aptitude topic the Pseudocode PR adds

describe('company card text', () => {
  it('the not-affiliated note and the Not included line', () => {
    expect(affiliationNote('Wipro')).toBe('Pattern-style practice test, not affiliated with Wipro. Based on reported 2026 patterns; real tests may differ.');
    expect(affiliationNote(null)).toBe('');
    expect(notIncludedLine(['Essay'])).toBe('Not included yet: Essay.');
    expect(notIncludedLine(['MS Office', 'Networking and Cloud MCQs'])).toBe('Not included yet: MS Office, Networking and Cloud MCQs.');
    expect(notIncludedLine([])).toBe('');
  });
  it('section sizes and kinds, SQL included', () => {
    expect(sectionSize({ kind: 'aptitude', count: 36 })).toBe('36');
    expect(sectionSize({ kind: 'coding', count: 3, sql: 0 })).toBe('3 problems');
    expect(sectionSize({ kind: 'coding', count: 2, sql: 1 })).toBe('1 problem, 1 SQL query');
    expect(testKinds([{ kind: 'aptitude' }, { kind: 'verbal' }, { kind: 'coding', count: 2, sql: 1 }])).toEqual(['Aptitude', 'Verbal', 'Coding', 'SQL']);
  });
});

describe('shared blocks', () => {
  const secs = [{ block: 'b' }, { block: 'b' }, { block: 'b' }, { block: null }];
  it('the indexes that share a timer', () => {
    expect(blockOf(secs, 1)).toEqual([0, 1, 2]);
    expect(blockOf(secs, 3)).toEqual([3]);
    expect(blockOf([{}], 0)).toEqual([0]);
  });
  it('the card rows: the block time once, spanning its sections', () => {
    const rows = sectionRows({ blocks: [{ id: 'b', name: 'Cognitive', seconds: 5400 }], sections: secs.map((s, k) => ({ ...s, id: `s${k}` })) });
    expect(rows.map((r) => [r.first, r.span, r.blockName])).toEqual([[true, 3, 'Cognitive'], [false, 3, 'Cognitive'], [false, 3, 'Cognitive'], [true, 1, '']]);
  });
});

describe('history per test', () => {
  const A = (id, testId, pct, status = 'finished') => ({ id, testId, name: testId, status, score: pct, max: status === 'finished' ? 100 : null, pct: status === 'finished' ? pct : null });
  it('best score, count and the last five (oldest first); running attempts left out', () => {
    const list = [A('r', 'x', 0, 'running'), A('a7', 'x', 60), A('b1', 'y', 30), A('a6', 'x', 55), A('a5', 'x', 80), A('a4', 'x', 10), A('a3', 'x', 20), A('a2', 'x', 30)];
    const [x, y] = historyByTest(list);
    expect(x).toMatchObject({ testId: 'x', count: 6, best: { id: 'a5', pct: 80 }, trend: [20, 10, 80, 55, 60] });
    expect(y).toMatchObject({ testId: 'y', count: 1, best: { id: 'b1' }, trend: [30] });
    expect(historyByTest([A('r', 'x', 0, 'running')])).toEqual([]);
  });
  it('a tie keeps the newer attempt; the trend word', () => {
    expect(historyByTest([A('new', 'x', 50), A('old', 'x', 50)])[0].best.id).toBe('new');
    expect(trendWord([40, 70, 50])).toBe('up');
    expect(trendWord([70, 40])).toBe('down');
    expect(trendWord([40, 40])).toBe('flat');
    expect(trendWord([40])).toBe('');
  });
});

describe('SQL results', () => {
  const run = (got, expected) => ({ got, expected });
  const t = (rows) => ({ columns: ['a'], rows });
  it('keeps one short case per dataset with the row counts, judged by the SQL practice judge', () => {
    const j = judgeRuns([run(t([[1]]), t([[1]])), run(t([[1], [2]]), t([[2], [1]])), run(t([[3]]), t([[4]]))], false);
    const r = sqlSubmission(j, (k, n) => (k ? `Hidden test ${k}/${n}` : 'Sample rows'));
    expect(r).toMatchObject({ passed: 2, total: 3, verdict: 'wrong' });
    expect(r.cases).toEqual([
      { ok: true, input: 'Sample rows', expected: '1 rows, 1 columns', got: '1 rows, 1 columns', error: '' },
      { ok: true, input: 'Hidden test 1/2', expected: '2 rows, 1 columns', got: '2 rows, 1 columns', error: '' },
      { ok: false, input: 'Hidden test 2/2', expected: '1 rows, 1 columns', got: '1 rows, 1 columns', error: '' },
    ]);
  });
  it('an error is kept short and is not accepted', () => {
    const j = judgeRuns([run({ error: `no such column: x${'y'.repeat(400)}` }, t([[1]]))], false);
    const r = sqlSubmission(j, () => 'Sample rows');
    expect(r.verdict).toBe('error');
    expect(r.cases[0].error.length).toBe(300);
    expect(r.cases[0].got).toBe('');
  });
  it('report links open real SQL practice pages', () => {
    expect(practiceLink('sql', 'joins')).toBe('/me/practice/sql?topic=joins');
    expect(practiceLink('sql', 'astrology')).toBe('/me/practice/sql');
    expect(topicName('sql', 'joins')).toBe(SQL_TOPICS.find((x) => x.id === 'joins').name);
  });
});

describe('the server catalog points at real content', () => {
  const groups = new Set(APT.groups.map((g) => g.id));
  const topics = new Set(APT.topics.map((x) => x.id));
  const sql = new Set(SQL_TOPICS.map((x) => x.id));
  it('every aptitude group, topic and SQL topic exists (Pseudocode only in sections that wait for it)', () => {
    for (const t of CATALOG.tests) {
      for (const s of t.sections) {
        for (const part of s.parts || [s]) {
          for (const g of part.groups || []) expect(groups.has(g), `${t.id}/${s.id}: ${g}`).toBe(true);
          for (const x of part.topics || []) expect(topics.has(x) || (x === WAITING && s.whenAvailable), `${t.id}/${s.id}: ${x}`).toBe(true);
        }
        for (const x of s.sqlTopics || []) expect(sql.has(x), `${t.id}/${s.id}: ${x}`).toBe(true);
      }
    }
  });
  it('company tests are titled "<Company>-style test" and carry no branding', () => {
    const company = CATALOG.tests.filter((t) => t.company);
    expect(company.map((t) => t.name)).toEqual(['TCS NQT-style test', 'Infosys-style test', 'Wipro-style test', 'Accenture-style test', 'Cognizant GenC-style test', 'Capgemini-style test']);
    for (const t of company) {
      expect(t.name.startsWith(t.company) && t.name.endsWith('-style test')).toBe(true);
      expect(Object.keys(t).filter((k) => /logo|image|brand|color/i.test(k))).toEqual([]);
    }
  });
});
