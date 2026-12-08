// Contests helpers (lib/contests.js): countdown and clock text, total time with penalties, "Rank N of M", the line
// under Run / Submit, drafts that survive a browser that refuses storage, and no problem content in the frontend.
import { describe, expect, it } from 'vitest';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import * as C from './contests';

describe('contest helpers', () => {
  it('counts down in days, hours and minutes, then mm:ss', () => {
    expect(C.countdown(0)).toBe('Starting now');
    expect(C.countdown(2 * 86400 + 4 * 3600 + 5)).toBe('2 days 4 h');
    expect(C.countdown(86400)).toBe('1 day 0 h');
    expect(C.countdown(3 * 3600 + 5 * 60)).toBe('3 h 05 min');
    expect(C.countdown(12 * 60 + 4)).toBe('12:04');
    expect(C.countdown(-5)).toBe('Starting now');
  });

  it('shows the time left and the total time with penalties', () => {
    expect(C.clock(90 * 60 - 1)).toBe('1:29:59');
    expect(C.clock(299)).toBe('04:59');
    expect(C.clock(0)).toBe('00:00');
    expect(C.timeText(65 * 60)).toBe('1 h 05 min');
    expect(C.timeText(35 * 60 + 59)).toBe('35 min');
    expect(C.timeText(null)).toBe('0 min');
  });

  it('writes Rank N of M', () => {
    expect(C.rankLine(3, 1250)).toBe('Rank 3 of 1,250');
    expect(C.rankLine(null, 10)).toBe('Not ranked yet');
  });

  it('says what Run and Submit found', () => {
    expect(C.resultLine({ kind: 'run', verdict: 'wrong', passed: 1, total: 2 })).toBe('Wrong answer: 1 of 2 sample tests passed');
    expect(C.resultLine({ kind: 'submit', verdict: 'accepted', passed: 9, total: 9 })).toBe('Accepted: all 9 tests passed');
    expect(C.resultLine({ kind: 'submit', verdict: 'time_limit', passed: 4, total: 9 })).toBe('Took too long: 4 of 9 tests passed');
    expect(C.resultLine({ kind: 'submit', practice: true, verdict: 'accepted', passed: 9, total: 9 })).toContain('practice, not ranked');
    expect(C.resultLine(null)).toBe('');
  });

  it('keeps drafts per contest, problem and language, and never throws when storage is refused', () => {
    const m = new Map();
    const store = { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, v) };
    C.saveDraft('coding-2026-12-13', 'p1', 'python', 'print(1)', store);
    expect(C.loadDraft('coding-2026-12-13', 'p1', 'python', store)).toBe('print(1)');
    expect(C.loadDraft('coding-2026-12-13', 'p1', 'java', store)).toBeNull();
    const bad = { getItem: () => { throw new Error('no'); }, setItem: () => { throw new Error('no'); } };
    expect(C.loadDraft('c', 'p', 'python', bad)).toBeNull();
    expect(() => C.saveDraft('c', 'p', 'python', 'x', bad)).not.toThrow();
  });

  it('builds the contest paths and has the paste message', () => {
    expect(C.contestPath('coding-2026-12-13')).toBe('/me/practice/contests/coding-2026-12-13');
    expect(C.problemPath('coding-2026-12-13', 'coding-2026-12-13:p1')).toBe('/me/practice/contests/coding-2026-12-13/coding-2026-12-13%3Ap1');
    expect(C.PASTE_BLOCKED).toMatch(/Pasting is turned off/);
    expect(C.kindPage('coding', 'coding-2026-12-13')).toBe('/me/practice/contests/coding-2026-12-13');
    expect(C.kindPage('unknown', 'x-1')).toBe('/me/practice/contests/x-1');
    C.registerKindPage('sprintfake', (id) => `/me/practice/contests/${id}/sprint`);
    expect(C.kindPage('sprintfake', 'a-1')).toBe('/me/practice/contests/a-1/sprint');
    delete C.KIND_PAGES.sprintfake;
  });
});

describe('hidden until the start', () => {
  it('no contest problem text is in frontend/src (it lives only on the server)', () => {
    const titles = ['Metro card rides', 'Club fee pairs', 'Longest calm stretch', 'Fewest buses'];
    const root = join(dirname(fileURLToPath(import.meta.url)), '..');
    const hits = [];
    const walk = (dir) => {
      for (const name of readdirSync(dir)) {
        const p = join(dir, name);
        if (statSync(p).isDirectory()) { walk(p); continue; }
        if (!/\.(js|jsx|json|css|md)$/.test(name) || name === 'contests.test.js') continue;
        const text = readFileSync(p, 'utf8');
        for (const t of titles) if (text.includes(t)) hits.push(`${p}: ${t}`);
      }
    };
    walk(root);
    expect(hits).toEqual([]);
  });
});
