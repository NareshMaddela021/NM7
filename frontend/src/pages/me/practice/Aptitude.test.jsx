// @vitest-environment happy-dom
// Placement aptitude pages: the Practice card stays Coming soon until a topic is live; the topic list; practice (timer,
// hints one by one, check, why my option is wrong, solution, shortcut, common mistake, similar, next, level filter,
// saved answers); DI tables and charts (accessible SVG with a hidden table); reading passages; timed tests (skip, flag,
// map, submit, auto-submit at time up, result with map review, topic bars and what to practise next).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import FIXTURE from '../../../lib/aptitude/testFixture.json';
import { _setSourcesForTests } from '../../../lib/aptitude';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const { default: AptitudeHome } = await import('./AptitudeHome');
const { default: AptitudeTopic } = await import('./AptitudeTopic');
const { default: AptitudeTest } = await import('./AptitudeTest');
const { Chart, DataTable, chartSummary, niceMax } = await import('./aptitude/DataView');

let host; let root;
const q = (sel) => document.querySelector(sel);
const qa = (sel) => [...document.querySelectorAll(sel)];
const text = () => host.textContent;
const settle = async () => { for (let i = 0; i < 5; i += 1) await act(async () => { await Promise.resolve(); }); };
const show = async (path) => {
  act(() => root.unmount()); root = createRoot(host);
  await act(async () => {
    root.render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/me/practice/aptitude" element={<AptitudeHome />} />
          <Route path="/me/practice/aptitude/test" element={<AptitudeTest />} />
          <Route path="/me/practice/aptitude/:topic" element={<AptitudeTopic />} />
        </Routes>
      </MemoryRouter>,
    );
  });
  await settle();
};
const click = async (sel) => { const el = typeof sel === 'string' ? q(sel) : sel; expect(el, String(sel)).toBeTruthy(); await act(async () => { el.click(); }); await settle(); };

beforeEach(() => {
  localStorage.clear();
  _setSourcesForTests({ questions: FIXTURE.questions, passages: FIXTURE.passages });
  host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
});
afterEach(() => { act(() => root.unmount()); host.remove(); vi.useRealTimers(); _setSourcesForTests(); });

describe('Practice home card', () => {
  it('says Coming soon while no topic is live, and opens the aptitude pages once one is', async () => {
    vi.resetModules();
    (await import('../../../lib/aptitude'))._setSourcesForTests(); // nothing live
    let { TRACKS } = await import('./PracticeHome');
    expect(TRACKS.find((t) => t.id === 'aptitude').to).toBeUndefined();
    const { default: Home } = await import('./PracticeHome');
    const out = renderToStaticMarkup(<MemoryRouter><Home /></MemoryRouter>);
    expect(out).toMatch(/data-testid="px-track-aptitude"[^]*?Coming soon/);
    vi.resetModules();
    const lib = await import('../../../lib/aptitude');
    lib._setSourcesForTests({ questions: FIXTURE.questions, live: ['percentages'] });
    ({ TRACKS } = await import('./PracticeHome'));
    expect(TRACKS.find((t) => t.id === 'aptitude').to).toBe('/me/practice/aptitude');
    vi.resetModules();
  });
});

describe('topic list', () => {
  it('groups the 26 topics; topics not live say Coming soon', async () => {
    await show('/me/practice/aptitude');
    for (const g of ['Quantitative aptitude', 'Logical reasoning', 'Verbal ability', 'Data interpretation', 'Programming logic', 'Technical']) expect(text()).toContain(g);
    expect(qa('[data-testid^="ap-topic-"]')).toHaveLength(26);
    expect(q('[data-testid="ap-topic-cs-fundamentals"]').textContent).toContain('CS fundamentals');
    expect(q('[data-testid="ap-topic-pseudocode"]').textContent).toContain('Pseudocode');
    expect(q('[data-testid="ap-topic-percentages"]').tagName).toBe('DIV');
    expect(q('[data-testid="ap-topic-percentages"]').textContent).toContain('Coming soon');
    expect(q('[data-testid="ap-tests"]')).toBeNull();
  });
  it('a live topic links to its practice page with x/100 solved', async () => {
    _setSourcesForTests({ questions: FIXTURE.questions, live: ['percentages'] });
    localStorage.setItem('nm7-aptitude-v1', JSON.stringify({ answers: { 'apt-percentages-e1': { solved: true }, 'apt-percentages-e2': { solved: false } } }));
    await show('/me/practice/aptitude');
    const card = q('[data-testid="ap-topic-percentages"]');
    expect(card.getAttribute('href')).toBe('/me/practice/aptitude/percentages');
    expect(card.textContent).toContain('1/100 solved');
    expect(q('[data-testid="ap-tests"]')).toBeTruthy();
  });
  it('the live Pseudocode topic counts out of its 300 questions', async () => {
    _setSourcesForTests({ questions: FIXTURE.questions, live: ['pseudocode'] });
    await show('/me/practice/aptitude');
    const card = q('[data-testid="ap-topic-pseudocode"]');
    expect(card.getAttribute('href')).toBe('/me/practice/aptitude/pseudocode');
    expect(card.textContent).toContain('0/300 solved');
  });
});

describe('practice', () => {
  it('one question with a timer, hints one by one, check, then the explanation, saved', async () => {
    await show('/me/practice/aptitude/percentages');
    expect(text()).toContain('Question 1 of 3');
    expect(text()).toContain('0/100 solved');
    expect(q('.ap-timer').textContent).toContain('0:00');
    expect(q('strong').textContent).toBeTruthy();
    expect(host.innerHTML).toContain('<strong>15%</strong>'); // **bold** in the text
    expect(q('[data-testid="ap-check"]').disabled).toBe(true);
    await click('[data-testid="ap-hint"]');
    expect(text()).toContain('Hint 1:');
    expect(text()).not.toContain('Hint 2:');
    expect(q('[data-testid="ap-hint"]').textContent).toContain('Show hint 2 of 3');
    await click('[data-testid="ap-opt-1"]');
    expect(q('[data-testid="ap-opt-1"]').getAttribute('aria-checked')).toBe('true');
    await click('[data-testid="ap-check"]');
    expect(q('[data-testid="ap-verdict"]').textContent).toContain('Not right. The answer is A: ₹680');
    expect(text()).toContain('Why B is wrong');
    expect(text()).toContain('This is the discount, not the price paid.');
    for (const s of ['Solution', 'Shortcut', 'Common mistake (option B)', 'Similar questions']) expect(text()).toContain(s);
    expect(q('[data-testid="ap-similar-apt-percentages-m1"]').getAttribute('href')).toBe('/me/practice/aptitude/percentages?q=apt-percentages-m1');
    expect(q('[data-testid="ap-opt-0"]').dataset.state).toBe('right');
    expect(q('[data-testid="ap-opt-1"]').dataset.state).toBe('wrong');
    const saved = JSON.parse(localStorage.getItem('nm7-aptitude-v1')).answers['apt-percentages-e1'];
    expect(saved).toMatchObject({ choice: 1, right: false, solved: false, tries: 1, hints: 1 });
    await click('[data-testid="ap-again"]');
    await click('[data-testid="ap-opt-0"]');
    await click('[data-testid="ap-check"]');
    expect(q('[data-testid="ap-verdict"]').textContent).toContain('Right.');
    expect(text()).not.toContain('Why A is wrong');
    expect(text()).toContain('1/100 solved');
    expect(JSON.parse(localStorage.getItem('nm7-aptitude-v1')).answers['apt-percentages-e1']).toMatchObject({ solved: true, tries: 2 });
    await click('[data-testid="ap-next"]');
    expect(text()).toContain('Question 2 of 3');
    expect(text()).toContain('Riya scored 45');
    await click('[data-testid="ap-chip-medium"]');
    expect(text()).toContain('Question 1 of 1');
    expect(text()).toContain('price of petrol');
    expect(q('[data-testid="ap-prev"]').disabled).toBe(true);
  });
  it('shows pseudocode as a monospace block with its spaces and line breaks, and the reading rules', async () => {
    await show('/me/practice/aptitude/pseudocode?q=apt-pseudocode-e2');
    expect(text()).toContain('0/300 solved');
    const intro = q('[data-testid="ap-intro"]');
    expect(intro.querySelector('summary').textContent).toBe('How to read the pseudocode');
    expect(intro.textContent).toContain('-7 / 2 is -3');
    const block = q('[data-testid="ap-code"]');
    expect(block.tagName).toBe('PRE');
    expect(block.className).toBe('ap-code');
    expect(block.querySelector('code').textContent).toBe(FIXTURE.questions.pseudocode[1].code);
    expect(block.textContent).toContain('\n    r = r + s[i]\n'); // indentation and line breaks kept as written
    expect(block.innerHTML).not.toContain('<br');
    await click('[data-testid="ap-opt-2"]');
    await click('[data-testid="ap-check"]');
    expect(q('[data-testid="ap-verdict"]').textContent).toContain('Right.');
    expect(q('[data-testid="ap-similar-apt-pseudocode-e1"]').textContent).toBe('Integer a, b, x / Set a = 4, b = 3 / x = a + b * 2');
    expect(block.getAttribute('aria-label')).toBe('Pseudocode');
    await show('/me/practice/aptitude/percentages');
    expect(q('[data-testid="ap-code"]')).toBeNull();
    expect(q('[data-testid="ap-intro"]')).toBeNull();
  });
  it('shows a technical question\'s SQL as a code block, with no pseudocode rules', async () => {
    await show('/me/practice/aptitude/cs-fundamentals?q=apt-cs-fundamentals-e2');
    expect(q('[data-testid="ap-code"]')).toBeNull(); // a question without code has no block
    await click('[data-testid="ap-opt-1"]');
    await click('[data-testid="ap-check"]');
    expect(q('[data-testid="ap-verdict"]').textContent).toContain('Right.');
    expect(q('[data-testid="ap-similar-apt-cs-fundamentals-e1"]').textContent).toBe('How many rows does this query count?');
    await show('/me/practice/aptitude/cs-fundamentals?q=apt-cs-fundamentals-e1');
    const block = q('[data-testid="ap-code"]');
    expect(block.getAttribute('aria-label')).toBe('Code');
    expect(block.querySelector('code').textContent).toBe(FIXTURE.questions['cs-fundamentals'][0].code);
    expect(block.textContent).toContain('\n  1, Asha\n'); // spaces and line breaks kept
    expect(q('[data-testid="ap-intro"]')).toBeNull();
  });
  it('opens a question from ?q= and says Coming soon for a topic without questions', async () => {
    await show('/me/practice/aptitude/seating?q=apt-seating-m1');
    expect(text()).toContain('Question 3 of 3');
    await show('/me/practice/aptitude/vocabulary');
    expect(q('[data-testid="ap-soon"]')).toBeTruthy();
  });
  it('shows a DI table as a real table and a reading passage with its questions', async () => {
    await show('/me/practice/aptitude/di-tables');
    expect(q('table.ap-table caption').textContent).toBe('Cups of tea sold at a station stall');
    expect(qa('table.ap-table tbody tr')).toHaveLength(4);
    expect(q('table.ap-table th[scope="col"]').textContent).toBe('Month');
    await show('/me/practice/aptitude/reading-comprehension');
    expect(q('[data-testid="ap-passage"]').textContent).toContain('The evening library');
    expect(q('[data-testid="ap-passage"]').textContent).toContain('3 questions on this passage');
  });
});

describe('DI charts', () => {
  const charts = FIXTURE.questions['di-charts'].map((x) => x.data.chart);
  it('draws bar, line and pie charts as SVG with a summary and a hidden table of every value', () => {
    for (const c of charts) {
      const out = renderToStaticMarkup(<Chart chart={c} />);
      expect(out).toContain('role="img"');
      expect(out).toContain(`aria-label="${chartSummary(c)}"`);
      expect(out).toContain('class="sr-only"');
      expect(out).not.toMatch(/<img/);
      for (const v of c.series[0].values) expect(out).toContain(`<td>${v}</td>`);
    }
    expect(renderToStaticMarkup(<Chart chart={charts[0]} />)).toContain('<rect');
    expect(renderToStaticMarkup(<Chart chart={charts[1]} />)).toContain('<polyline');
    expect(renderToStaticMarkup(<Chart chart={charts[2]} />)).toContain('<path');
    expect(chartSummary(charts[1])).toBe('Line chart: UPI payments at a shop (thousands of rupees). 4 values, Jan to Apr, 2 series: 2025, 2026. Every value is in the table that follows.');
    expect([niceMax(75), niceMax(50), niceMax(1800), niceMax(0)]).toEqual([80, 60, 2000, 1]);
    expect(renderToStaticMarkup(<DataTable table={{ caption: 'c', columns: ['a', 'b'], rows: [['x', 1250]] }} />)).toContain('<td>1,250</td>');
  });
});

describe('timed tests', () => {
  it('waits for the first live topic', async () => {
    await show('/me/practice/aptitude/test');
    expect(q('[data-testid="ap-test-soon"]')).toBeTruthy();
  });
  it('runs a topic test: answer, skip, flag, map, submit, then the result with review and what to practise next', async () => {
    await show('/me/practice/aptitude/test?topic=seating');
    expect(q('[data-testid="ap-kind-mixed"]')).toBeNull(); // no live topic, so no mixed test
    expect(q('[data-testid="ap-kind-topic"]').getAttribute('aria-checked')).toBe('true');
    await click('[data-testid="ap-start"]');
    expect(q('[data-testid="ap-run"]')).toBeTruthy();
    expect(q('[data-testid="ap-left"]').textContent).toContain('12:00');
    expect(qa('.ap-map-btn')).toHaveLength(3);
    const first = text().match(/Five friends|P, Q, R and S|K, L, M, N, O and P/)[0];
    const pickRight = async () => {
      const id = Object.values(FIXTURE.questions.seating).find((x) => host.textContent.includes(x.text.slice(0, 20)));
      await click(`[data-testid="ap-t-opt-${id.answer}"]`);
      return id;
    };
    await pickRight();
    expect(q('[data-testid="ap-t-next"]').textContent).toContain('Next');
    await click('[data-testid="ap-t-next"]');
    expect(q('[data-testid="ap-t-next"]').textContent).toContain('Skip');
    await click('[data-testid="ap-flag"]');
    expect(text()).toContain('Flagged');
    await click('[data-testid="ap-t-next"]');
    const third = await pickRight();
    await click(qa('.ap-map-btn')[1]);
    expect(qa('.ap-map-btn')[1].dataset.flag).toBe('true');
    expect(qa('.ap-map-btn')[0].dataset.state).toBe('answered');
    await click('[data-testid="ap-submit"]');
    expect(text()).toContain('2 of 3 answered, 1 flagged');
    await click('[data-testid="ap-submit-yes"]');
    expect(q('[data-testid="ap-result"]')).toBeTruthy();
    expect(q('[data-testid="ap-score"]').textContent).toBe('2/3');
    expect(text()).toContain('Accuracy100%');
    expect(text()).toContain('Skipped1');
    expect(qa('[data-testid^="ap-r-"]').map((b) => b.dataset.state)).toEqual(['right', 'skipped', 'right']);
    await click('[data-testid="ap-r-1"]');
    expect(q('[data-testid="ap-review"]').textContent).toContain('Skipped');
    expect(q('[data-testid="ap-review"]').textContent).toContain('Solution');
    expect(text()).toContain('Seating arrangement');
    expect(q('[data-testid="ap-next-up"]').textContent).toContain('Seating arrangement: 1 skipped (67% right)');
    expect(q('[data-testid="ap-result"]').textContent).not.toMatch(/missed/i);
    expect(first).toBeTruthy(); expect(third).toBeTruthy();
    await settle();
    const saved = JSON.parse(localStorage.getItem('nm7-aptitude-v1')).tests;
    expect(saved).toHaveLength(1);
    expect(saved[0]).toMatchObject({ kind: 'topic', topic: 'seating', total: 3, right: 2, skipped: 1, limitSeconds: 720 });
    expect(saved[0].items[1]).toMatchObject({ choice: null, right: false, flagged: true, seen: true });
    expect(text()).toContain('Saved to your practice history.');
    await click('[data-testid="ap-again-test"]');
    expect(text()).toContain('Your past tests');
  });
  it('submits by itself when the time is up', async () => {
    vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval', 'Date'] });
    await show('/me/practice/aptitude/test?topic=di-charts');
    await click('[data-testid="ap-start"]');
    expect(q('[data-testid="ap-run"]')).toBeTruthy();
    await act(async () => { vi.advanceTimersByTime(11 * 60 * 1000); });
    expect(q('[data-testid="ap-left"]').textContent).toContain('1:00');
    await act(async () => { vi.advanceTimersByTime(61 * 1000); });
    await settle();
    expect(q('[data-testid="ap-result"]')).toBeTruthy();
    expect(q('[data-testid="ap-score"]').textContent).toBe('0/3');
    // the first question was on screen when the time ran out (skipped); the other two were never shown
    expect(text()).toContain('0 right, 0 wrong, 1 skipped, 2 not reached');
    expect(q('[data-testid="ap-skipped"]').textContent).toBe('1');
    expect(q('[data-testid="ap-not-reached"]').textContent).toBe('2');
    expect(qa('[data-testid^="ap-r-"]').map((b) => b.dataset.state)).toEqual(['skipped', 'not-reached', 'not-reached']);
    await click('[data-testid="ap-r-2"]');
    expect(q('[data-testid="ap-review"]').textContent).toContain('Not reached');
    expect(q('[data-testid="ap-next-up"]').textContent).toMatch(/: 1 skipped, 2 not reached \(0% right\)/);
    expect(q('[data-testid="ap-result"]').textContent).not.toMatch(/missed/i);
  });
  it('a mixed test draws across the live topics', async () => {
    _setSourcesForTests({ questions: FIXTURE.questions, passages: FIXTURE.passages, live: ['percentages', 'seating', 'di-tables'] });
    await show('/me/practice/aptitude/test');
    expect(q('[data-testid="ap-kind-mixed"]').getAttribute('aria-checked')).toBe('true');
    await click('[data-testid="ap-start"]');
    expect(qa('.ap-map-btn')).toHaveLength(9); // only 9 questions in the three fixture topics
  });
});
