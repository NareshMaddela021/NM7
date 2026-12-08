// Practice home rules: the New tag's 14 days, the card order and "Revise basics", basics progress before and after
// the Programming basics group exists, card names from the Dashboard menu editor, and the Today's set strip states.
import { describe, expect, it } from 'vitest';
import { BASICS_PLAN, BASICS_TO, REVISE_AFTER, basicsProgress, cardName, codingSolvedCount, dailyStrip, isNewCard, orderCards, shouldRevise } from './practiceCards';

const CARDS = ['basics', 'coding', 'sql', 'aptitude', 'mock'].map((id) => ({ id, name: id, tag: id === 'basics' ? 'New to coding? Start here' : '' }));
const fakeTopics = [
  { id: 'b-hello', problems: [{ id: 'b1' }, { id: 'b2' }] },
  { id: 'b-vars', problems: [{ id: 'b3' }] },
];

describe('New tag', () => {
  it('lasts 14 days from its first day, then goes', () => {
    expect(isNewCard('2026-12-08', '2026-12-08')).toBe(true);
    expect(isNewCard('2026-12-08', '2026-12-21')).toBe(true); // day 14
    expect(isNewCard('2026-12-08', '2026-12-22')).toBe(false); // day 15
    expect(isNewCard('2026-12-08', '2027-02-01')).toBe(false);
    expect(isNewCard('2026-12-08', '2026-12-07')).toBe(false);
    expect(isNewCard('2026-12-08', '')).toBe(false);
    expect(isNewCard('not a day', '2026-12-08')).toBe(false);
  });
});

describe('card order and Revise basics', () => {
  it('keeps basics first until 20 coding problems are solved', () => {
    expect(REVISE_AFTER).toBe(20);
    expect(orderCards(CARDS, { codingSolved: 19 }).map((c) => c.id)).toEqual(['basics', 'coding', 'sql', 'aptitude', 'mock']);
    const moved = orderCards(CARDS, { codingSolved: 20 });
    expect(moved.map((c) => c.id)).toEqual(['coding', 'sql', 'aptitude', 'mock', 'basics']);
    expect(moved[4]).toMatchObject({ name: 'Revise basics', tag: '', isNew: false, revise: true });
  });

  it('moves basics to the end once all basics topics are done', () => {
    expect(shouldRevise({ codingSolved: 0, basicsAllDone: true })).toBe(true);
    expect(orderCards(CARDS, { codingSolved: 3, basicsAllDone: true }).at(-1).name).toBe('Revise basics');
    expect(shouldRevise({})).toBe(false);
    expect(shouldRevise()).toBe(false);
  });
});

describe('basics progress', () => {
  it('is zero of the plan while there are no basics topics, and never all done', () => {
    expect(basicsProgress([], ['x'])).toMatchObject({ topicsDone: 0, topicsTotal: BASICS_PLAN.topics, solved: 0, total: BASICS_PLAN.problems, allDone: false });
    expect(basicsProgress(undefined, undefined).allDone).toBe(false);
  });

  it('counts problems solved and topics done (every problem solved, or the checkpoint passed)', () => {
    expect(basicsProgress(fakeTopics, ['b1', 'a1'])).toMatchObject({ topicsDone: 0, topicsTotal: 2, solved: 1, total: 3, allDone: false });
    expect(basicsProgress(fakeTopics, ['b1', 'b2'])).toMatchObject({ topicsDone: 1, solved: 2 });
    expect(basicsProgress(fakeTopics, ['b1', 'b2', 'b3']).allDone).toBe(true);
    expect(basicsProgress(fakeTopics, [], { 'b-vars': { passed: true } })).toMatchObject({ topicsDone: 1, solved: 0, allDone: false });
    expect(basicsProgress(fakeTopics, ['b3'], { 'b-hello': { passed: true } }).allDone).toBe(true);
    expect(basicsProgress(fakeTopics, [], { 'b-hello': { passed: false } }).topicsDone).toBe(0);
  });

  it('leaves basics problems out of the coding count', () => {
    const { ids } = basicsProgress(fakeTopics, []);
    expect(codingSolvedCount(['a1', 'b1', 'sql-joins-e1', 'a1'], (id) => !id.startsWith('sql-'), ids)).toBe(1);
  });
});

describe('card names', () => {
  it('uses the menu editor default labels without "Practice: "', () => {
    expect(cardName(null, '/me/practice/sql', 'x')).toBe('SQL & data');
    expect(cardName({}, '/me/practice/coding', 'x')).toBe('Coding practice');
    expect(BASICS_TO).toBe('/me/practice/basics');
    expect(cardName(null, BASICS_TO, 'x')).toBe('Programming basics');
    expect(cardName(null, '', 'Contests')).toBe('Contests');
  });

  it("uses Admin's shortcut name for the same page, but not an outside link", () => {
    const menu = { items: [{ key: 'x_abcd', name: 'SQL lab', to: '/me/practice/sql', external: false }, { key: 'x_efgh', name: 'Elsewhere', to: '/me/practice/coding', external: true }] };
    expect(cardName(menu, '/me/practice/sql', 'x')).toBe('SQL lab');
    expect(cardName(menu, '/me/practice/coding', 'x')).toBe('Coding practice');
  });
});

describe("Today's set strip", () => {
  it('has a plain state while the set is not known', () => {
    expect(dailyStrip(null)).toMatchObject({ state: 'none', total: 5 });
  });

  it('shows N of 5 and the streak day today is', () => {
    expect(dailyStrip({ done: 2, total: 5, streak: { current: 3 } })).toEqual({ state: 'todo', done: 2, total: 5, day: 4 });
    expect(dailyStrip({ done: 0, total: 5, streak: { current: 0 } })).toMatchObject({ day: 1 });
  });

  it('is done when all 5 are done (the streak then counts today)', () => {
    expect(dailyStrip({ done: 5, total: 5, streak: { current: 4 } })).toEqual({ state: 'done', done: 5, total: 5, day: 4 });
  });
});
