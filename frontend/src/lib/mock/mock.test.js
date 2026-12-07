// Mock company tests, the shared pieces: palette states and counts, the countdown from the server's time left (never
// the browser's date), the honesty counter (tab switches and full-screen exits, warnings only) and the report's weak
// topic links, which must open real practice pages.
import { readFileSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';
import { aptTopics } from '../aptitude';
import { TOPICS as CODING_TOPICS } from '../coding';
import { metaFor } from '../meta';
import { WEAK_MAX, endsAt, minutes, paletteCounts, paletteState, practiceLink, secondsLeft, skippedCount, skippedNote, watchHonesty, weakTopics } from './index';

describe('palette', () => {
  it('names every state: answered, skipped, flagged, not visited', () => {
    expect(paletteState({ choice: null, visited: false, flagged: false })).toBe('not-visited');
    expect(paletteState({ choice: null, visited: true, flagged: false })).toBe('skipped');
    expect(paletteState({ choice: 0, visited: true, flagged: false })).toBe('answered');
    expect(paletteState({ choice: 2, visited: true, flagged: true })).toBe('flagged');
    expect(paletteState({ choice: null, visited: true, flagged: true })).toBe('flagged');
  });
  it('counts each state once, adding up to the questions', () => {
    const items = [
      { choice: 1, visited: true }, { choice: null, visited: true }, { choice: null, visited: false },
      { choice: 3, visited: true, flagged: true }, { choice: null, visited: false },
    ];
    expect(paletteCounts(items)).toEqual({ answered: 1, skipped: 1, flagged: 1, 'not-visited': 2 });
  });
});

describe('section timer', () => {
  it('counts down from the time left the server sent, whatever the phone clock says', () => {
    const got = 1_000_000; // when the answer arrived, on this browser's clock
    const end = endsAt(90_000, got);
    expect(secondsLeft(end, got)).toBe(90);
    expect(secondsLeft(end, got + 30_500)).toBe(60);
    expect(secondsLeft(end, got + 90_000)).toBe(0);
    expect(secondsLeft(end, got + 999_999)).toBe(0);
    // a browser clock years off changes nothing: only the difference counts
    const skewed = 4_000_000_000_000;
    expect(secondsLeft(endsAt(90_000, skewed), skewed + 1000)).toBe(89);
    expect(endsAt(-5, 10)).toBe(10);
  });
  it('says the time in minutes', () => {
    expect(minutes(45 * 60)).toBe('45 min');
    expect(minutes(115 * 60)).toBe('1 h 55 min');
    expect(minutes(120 * 60)).toBe('2 h');
  });
});

describe('honesty counter', () => {
  const fakeDoc = () => {
    const doc = new EventTarget();
    doc.visibilityState = 'visible';
    doc.fullscreenElement = null;
    return doc;
  };
  it('counts a tab switch each time the page is hidden, and a full-screen exit only after full screen', () => {
    const doc = fakeDoc();
    const seen = vi.fn();
    const stop = watchHonesty(doc, seen);
    doc.visibilityState = 'hidden'; doc.dispatchEvent(new Event('visibilitychange'));
    doc.visibilityState = 'visible'; doc.dispatchEvent(new Event('visibilitychange'));
    doc.dispatchEvent(new Event('fullscreenchange')); // not in full screen before: nothing
    doc.fullscreenElement = {}; doc.dispatchEvent(new Event('fullscreenchange'));
    doc.fullscreenElement = null; doc.dispatchEvent(new Event('fullscreenchange'));
    expect(seen.mock.calls).toEqual([['tab'], ['fullscreen']]);
    stop();
    doc.visibilityState = 'hidden'; doc.dispatchEvent(new Event('visibilitychange'));
    expect(seen).toHaveBeenCalledTimes(2);
  });
  it('does nothing without a document', () => {
    expect(watchHonesty(null, () => {})()).toBeUndefined();
  });
});

describe('weak topic links', () => {
  const app = readFileSync(new URL('../../App.jsx', import.meta.url), 'utf8');
  const routes = [...app.matchAll(/<Route\s+path="(practice[^"]*)"/g)].map((m) => `/me/${m[1]}`);
  /** True when the app has a route for this link (":topic" matches one path part). */
  const routed = (to) => {
    const path = to.split('?')[0];
    return routes.some((r) => new RegExp(`^${r.replace(/:[^/]+/g, '[^/]+')}$`).test(path));
  };

  it('every aptitude and coding topic of a report opens a real practice page for that topic', () => {
    const topics = [
      ...aptTopics().map((t) => ({ kind: 'aptitude', topic: t.id, right: 1, total: 5, pct: 20, level: 'medium', weak: true })),
      ...CODING_TOPICS.map((t) => ({ kind: 'coding', topic: t.id, right: 0, total: 1, pct: 0, level: 'easy', weak: true })),
      { kind: 'aptitude', topic: 'percentages', right: 5, total: 5, pct: 100, level: 'easy', weak: false },
    ];
    const weak = weakTopics({ topics }, Infinity);
    expect(weak).toHaveLength(aptTopics().length + CODING_TOPICS.length);
    expect(routes).toEqual(expect.arrayContaining(['/me/practice/aptitude/:topic', '/me/practice/coding', '/me/practice/mock', '/me/practice/mock/report/:id']));
    for (const t of weak) {
      expect(routed(t.to), t.to).toBe(true);
      expect(t.name).not.toBe(t.topic);
      if (t.kind === 'aptitude') expect(t.to).toBe(`/me/practice/aptitude/${t.topic}?level=medium`);
      else expect(t.to).toBe(`/me/practice/coding?topic=${t.topic}`);
    }
    // the coding page reads ?topic= (the same link the problem page uses)
    expect(readFileSync(new URL('../../pages/me/practice/CodingHome.jsx', import.meta.url), 'utf8')).toMatch(/get\('topic'\)/);
  });

  it('an unknown topic falls back to the track page, never a broken link', () => {
    expect(practiceLink('aptitude', 'astrology', 'easy')).toBe('/me/practice/aptitude');
    expect(practiceLink('coding', 'astrology')).toBe('/me/practice/coding');
    expect(weakTopics(null)).toEqual([]);
  });

  it('weak topics: only the ones the server marked, weakest first then the most answered, at most 5', () => {
    const t = (topic, pct, answered, weak = true) => ({ kind: 'aptitude', topic, right: 0, answered, total: answered + 3, pct, level: 'easy', weak });
    const topics = [t('seating', 40, 2), t('time-work', 0, 2), t('averages-ages', 0, 5), t('percentages', 10, 3), t('profit-loss', 0, 3), t('series', 30, 4), t('blood-relations', 0, 0, false)];
    const weak = weakTopics({ topics });
    expect(WEAK_MAX).toBe(5);
    expect(weak.map((x) => x.topic)).toEqual(['averages-ages', 'profit-loss', 'time-work', 'percentages', 'series']);
  });

  it('skipped counts come from the sections (server counts, or the questions themselves for an older report)', () => {
    const sections = [
      { kind: 'aptitude', count: 20, skipped: 18, items: [] },
      { kind: 'aptitude', items: [{ choice: 1 }, { choice: null }, {}] },
      { kind: 'coding', problems: [{ result: { verdict: 'wrong' } }, { result: null }] },
    ];
    expect(skippedCount({ sections })).toEqual({ skipped: 18 + 2 + 1, total: 25, answered: 4 });
    expect(skippedNote({ sections })).toBe('You skipped 21 of 25 questions. There are no minus marks, so answer every question next time.');
    expect(skippedNote({ sections: [{ kind: 'aptitude', count: 10, skipped: 5 }] })).toBeNull(); // exactly half: no note
    expect(skippedNote({ sections: [] })).toBeNull();
  });
});

describe('page titles', () => {
  it('each mock page has its own title and is never indexed (signed-in pages)', () => {
    expect(metaFor('/me/practice/mock')).toMatchObject({ title: 'Mock company tests · Practice', noindex: true });
    expect(metaFor('/me/practice/mock/attempt/65f0c0ffee')).toMatchObject({ title: 'Mock test in progress · Practice', noindex: true });
    expect(metaFor('/me/practice/mock/report/65f0c0ffee')).toMatchObject({ title: 'Mock test report · Practice', noindex: true });
  });
});
