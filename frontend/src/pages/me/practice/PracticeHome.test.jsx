// @vitest-environment happy-dom
// Practice home tracks: the tracks with no page yet (Contests, Daily practice) are hidden but kept in ALL_TRACKS; Mock
// company tests is visible and opens /me/practice/mock; the visible cards are numbered 1 to 4; the coding card names
// the four languages and shows its counts in the Indian number format, with no "planned" left on the page.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import PracticeHome, { ALL_TRACKS, SHOW_UNBUILT, TRACKS } from './PracticeHome';
import CodingHome from './CodingHome';
import AptitudeHome from './AptitudeHome';
import { PLANNED, PROBLEMS } from '../../../lib/coding';

const HIDDEN = ['contests', 'daily'];

describe('Practice home tracks', () => {
  it('keeps the unbuilt tracks in code but does not show them', () => {
    expect(SHOW_UNBUILT).toBe(false);
    expect(ALL_TRACKS.filter((t) => t.unbuilt).map((t) => t.id).sort()).toEqual([...HIDDEN].sort());
    expect(TRACKS.map((t) => t.id)).toEqual(['coding', 'aptitude', 'sql', 'mock']);
    expect(TRACKS.map((t) => t.n)).toEqual([1, 2, 3, 4]);
    expect(TRACKS.find((t) => t.id === 'mock').to).toBe('/me/practice/mock');
  });

  it('renders the four visible cards with the new texts and not the hidden ones', () => {
    const host = document.createElement('div');
    host.innerHTML = renderToStaticMarkup(<MemoryRouter><PracticeHome /></MemoryRouter>);
    for (const id of HIDDEN) expect(host.querySelector(`[data-testid="px-track-${id}"]`)).toBeNull();
    for (const name of ['Contests', 'Daily practice']) expect(host.textContent).not.toContain(name);
    const cards = [...host.querySelectorAll('[data-testid^="px-track-"]')];
    expect(cards.map((c) => c.dataset.testid)).toEqual(['px-track-coding', 'px-track-aptitude', 'px-track-sql', 'px-track-mock']);
    expect(cards.map((c) => c.querySelector('.px-num').textContent)).toEqual(['1', '2', '3', '4']);
    expect(cards[3].tagName).toBe('A');
    expect(cards[3].getAttribute('href')).toBe('/me/practice/mock');
    expect(cards[3].textContent).toContain('Mock company tests');
    expect(cards[3].textContent).toContain('Live');
    const coding = cards[0].textContent;
    expect(coding).toContain('Write Python, JavaScript, Java or C++ and run the tests right here.');
    expect(coding).not.toContain('Python or JavaScript');
    expect(coding).toContain(`0 of ${PROBLEMS.length.toLocaleString('en-IN')} solved · ${PLANNED.toLocaleString('en-IN')} problems`);
    expect(cards[1].textContent).toContain('2,700 questions in 26 topics, with timed tests');
    expect(cards[1].textContent).toContain('Numbers, reasoning, verbal, pseudocode and technical questions');
    expect(host.textContent).not.toContain('planned');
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
