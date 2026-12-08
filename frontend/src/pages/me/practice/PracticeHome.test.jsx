// @vitest-environment happy-dom
// Practice home: the Today's set strip on top (N of 5 done, the fire icon and Day N, Continue; All done today with
// Share), the six cards in order (Programming basics first with its tag and a 14-day New tag, then Coding practice,
// SQL & data, Placement aptitude, Contests, Mock company tests) with no 1-5 numbers and no Live badges, Coming soon kept,
// "Revise basics" at the end after 20 coding problems, and card names from the Dashboard menu editor (renames show).
import { afterEach, describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { PLANNED, PROBLEMS } from '../../../lib/coding';
import { BASICS_TO } from '../../../lib/practiceCards';
import { BASICS_PROBLEMS, BASICS_TOPICS } from '../../../lib/basics';

const menuRef = vi.hoisted(() => ({ current: null }));
vi.mock('../MeLayout', async (orig) => ({ ...(await orig()), useMeMenu: () => menuRef.current }));

const { default: PracticeHome, ALL_TRACKS, DailyStrip, SHOW_UNBUILT, TRACKS, practiceCards } = await import('./PracticeHome');
const { default: CodingHome } = await import('./CodingHome');
const { default: AptitudeHome } = await import('./AptitudeHome');

const render = (el) => {
  const host = document.createElement('div');
  host.innerHTML = renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>);
  return host;
};
const cardsOf = (host) => [...host.querySelectorAll('[data-testid^="px-track-"]')];
const fakeSolved = (n) => PROBLEMS.slice(0, n).map((p) => p.id);

afterEach(() => { menuRef.current = null; });

describe('Practice home cards', () => {
  it('keeps the unbuilt tracks in code, drops Daily practice from the cards and puts basics first', () => {
    expect(SHOW_UNBUILT).toBe(false);
    expect(ALL_TRACKS.filter((t) => t.unbuilt).map((t) => t.id)).toEqual([]);
    expect(TRACKS.map((t) => t.id)).toEqual(['basics', 'coding', 'sql', 'aptitude', 'contests', 'mock']);
    expect(TRACKS.find((t) => t.id === 'contests').to).toBe('/me/practice/contests');
    expect(TRACKS.find((t) => t.id === 'basics').to).toBe(BASICS_TO);
    expect(TRACKS.find((t) => t.id === 'mock').to).toBe('/me/practice/mock');
    expect(TRACKS.some((t) => 'n' in t)).toBe(false);
  });

  it('renders the six cards in order with no numbers and no Live badges', () => {
    const host = render(<PracticeHome />);
    const cards = cardsOf(host);
    expect(cards.map((c) => c.dataset.testid)).toEqual(['px-track-basics', 'px-track-coding', 'px-track-sql', 'px-track-aptitude', 'px-track-contests', 'px-track-mock']);
    expect(host.querySelector('.px-num')).toBeNull();
    expect(host.querySelector('.px-tag-live')).toBeNull();
    for (const c of cards) expect(c.textContent).not.toMatch(/\bLive\b/);
    const basics = cards[0];
    expect(basics.getAttribute('href')).toBe(BASICS_TO);
    expect(basics.textContent).toContain('Programming basics');
    expect(host.querySelector('[data-testid="px-tag-basics"]').textContent).toBe('New to coding? Start here');
    expect(host.querySelector('[data-testid="px-progress-basics"]').textContent).toBe('0 of 25 topics done · 0 of 471 problems solved');
    const coding = cards[1].textContent;
    expect(coding).toContain('Write Python, JavaScript, Java or C++ and run the tests right here.');
    expect(coding).toContain(`0 of ${PROBLEMS.length.toLocaleString('en-IN')} solved · ${PLANNED.toLocaleString('en-IN')} problems`);
    expect(cards[3].textContent).toContain('0 of 2,700 solved');
    expect(cards[4].getAttribute('href')).toBe('/me/practice/contests');
    expect(cards[4].textContent).toContain('every Sunday, 8:00 to 9:30 pm IST');
    expect(cards[5].getAttribute('href')).toBe('/me/practice/mock');
    expect(cards[5].textContent).toContain('No test taken yet');
    expect(host.textContent).not.toContain('planned');
  });

  it('shows the New tag for 14 days only', () => {
    const on = practiceCards({ today: '2026-12-21' }).find((c) => c.id === 'basics');
    const off = practiceCards({ today: '2026-12-22' }).find((c) => c.id === 'basics');
    expect(on.isNew).toBe(true);
    expect(off.isNew).toBe(false);
  });

  it('shows each card with my own progress', () => {
    const cards = practiceCards({ solved: [...fakeSolved(3), 'sql-joins-e1', 'sql-joins-e2'], aptSolved: 12, bestMock: 64, today: '2026-12-08' });
    const by = Object.fromEntries(cards.map((c) => [c.id, c]));
    expect(by.coding.progress).toMatch(/^3 of /);
    expect(by.aptitude.progress).toBe('12 of 2,700 solved');
    expect(by.mock.progress).toBe('Best score 64%');
    if (by.sql.progress) expect(by.sql.progress).toMatch(/^2 of /);
  });

  it('moves basics to the end as Revise basics after 20 coding problems', () => {
    expect(practiceCards({ solved: fakeSolved(19) })[0].id).toBe('basics');
    const cards = practiceCards({ solved: fakeSolved(20), today: '2026-12-08' });
    expect(cards.map((c) => c.id)).toEqual(['coding', 'sql', 'aptitude', 'contests', 'mock', 'basics']);
    expect(cards[5]).toMatchObject({ name: 'Revise basics', tag: '', isNew: false });
  });

  it('shows Programming basics progress from the basics topics, solves and checkpoints, and links to its page', () => {
    const p1 = BASICS_TOPICS[0];
    const fresh = practiceCards({ today: '2026-12-08' }).find((c) => c.id === 'basics');
    expect(fresh.to).toBe('/me/practice/basics');
    expect(fresh.progress).toBe('0 of 25 topics done · 0 of 471 problems solved');
    const some = practiceCards({ solved: p1.problems.map((p) => p.id), checkpoints: { [BASICS_TOPICS[1].id]: { passed: true } } }).find((c) => c.id === 'basics');
    expect(some.progress).toBe(`2 of 25 topics done · ${p1.problems.length} of 471 problems solved`);
    // basics solves do not count as coding problems
    const coding = practiceCards({ solved: BASICS_PROBLEMS.slice(0, 30).map((p) => p.id) }).find((c) => c.id === 'coding');
    expect(coding.progress).toMatch(/^0 of 1,000 solved/);
  });

  it('moves basics to the end as Revise basics once all 25 basics topics are done', () => {
    const all = Object.fromEntries(BASICS_TOPICS.map((t) => [t.id, { passed: true }]));
    const almost = { ...all };
    delete almost[BASICS_TOPICS[24].id];
    expect(practiceCards({ checkpoints: almost })[0].id).toBe('basics');
    const cards = practiceCards({ checkpoints: all, today: '2026-12-08' });
    expect(cards.map((c) => c.id)).toEqual(['coding', 'sql', 'aptitude', 'contests', 'mock', 'basics']);
    expect(cards[5]).toMatchObject({ name: 'Revise basics', progress: '25 of 25 topics done · 0 of 471 problems solved' });
  });

  it('names the cards after the Dashboard menu editor, so renames show', () => {
    menuRef.current = { items: [{ key: 'x_abcd1', name: 'Python first steps', to: BASICS_TO, external: false }, { key: 'x_abcd2', name: 'Company tests', to: '/me/practice/mock', external: false }] };
    const host = render(<PracticeHome />);
    const cards = cardsOf(host);
    expect(cards[0].querySelector('.px-card-title').textContent).toBe('Python first steps');
    expect(cards[5].querySelector('.px-card-title').textContent).toBe('Company tests');
    expect(cards[1].querySelector('.px-card-title').textContent).toBe('Coding practice');
  });

  it('the coding and aptitude pages say how many there are, with no "planned", and the coding page names four languages', () => {
    const coding = renderToStaticMarkup(<MemoryRouter><CodingHome /></MemoryRouter>);
    expect(coding).toContain('1,000 problems in 20 topics, from easy to hard. Write Python, JavaScript, Java or C++ and run the tests right here.');
    expect(coding).not.toContain('planned');
    const apt = renderToStaticMarkup(<MemoryRouter><AptitudeHome /></MemoryRouter>);
    expect(apt).toContain('2,700 questions in 26 topics: numbers, reasoning, English, data, pseudocode and technical subjects');
    expect(apt).not.toContain('planned');
  });
});

describe("Today's set strip", () => {
  it('sits at the top of the page and opens Daily practice', () => {
    const host = render(<PracticeHome />);
    const strip = host.querySelector('[data-testid="px-strip"]');
    expect(strip).not.toBeNull();
    expect(strip.compareDocumentPosition(host.querySelector('[data-testid="px-track-basics"]')) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(host.querySelector('[data-testid="px-strip-go"]').getAttribute('href')).toBe('/me/practice/daily');
  });

  it('shows N of 5 done, the fire icon with Day N, and Continue', () => {
    const host = render(<DailyStrip d={{ done: 2, total: 5, streak: { current: 6 } }} />);
    const strip = host.querySelector('[data-testid="px-strip"]');
    expect(strip.dataset.state).toBe('todo');
    expect(strip.textContent).toBe('Today’s set-2 of 5 done-Day 7-Continue');
    expect(host.querySelector('[data-testid="px-strip-day"] svg')).not.toBeNull();
    expect(host.querySelector('[data-testid="px-strip-share"]')).toBeNull();
  });

  it('says All done today with Share when all 5 are done', () => {
    const host = render(<DailyStrip d={{ done: 5, total: 5, streak: { current: 7 } }} />);
    const strip = host.querySelector('[data-testid="px-strip"]');
    expect(strip.dataset.state).toBe('done');
    expect(strip.textContent).toBe('All done today-Share');
    expect(host.querySelector('[data-testid="px-strip-go"]')).toBeNull();
  });
});
