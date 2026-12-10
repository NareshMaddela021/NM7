// @vitest-environment happy-dom
// nm7 Courses, DSA visually: the DSA scene draws a recorded snapshot. The binary-search array (Plan D's reference list,
// recorded by the real algorithm) shows the index labels, the named pointers low, mid and high, the thrown-away half
// greyed with a dashed outline and the found box popping green; every other scene type draws its picture (buckets,
// stack, queue, linked list, tree, graph, grid, DP table, call stack). The code panel lights the running line in the
// language picked (Plain steps, Python, Java, C++, JavaScript) and shows a common mistake step's buggy line; the tracker shows
// the live variables and the race bar this way against the simple way.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { ct } from '../../../lib/lessons/strings';
import { record } from '../../../lib/lessons/dsa/recorders';
import DsaScene, { Stage, raceNum } from './DsaScene';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const { default: lesson } = await import('../../../content/courses/dsa/lessons/dsa-1-1.json');
const REF = [3, 8, 12, 15, 21, 26, 30, 37, 41, 45, 52, 58, 63, 70, 77];
const t = ct('en');
let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const draw = (el) => act(() => { root.render(el); });

beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the binary-search array scene', () => {
  const { trace } = record({ algo: 'binarySearch', input: { a: REF, target: 26 } });
  it('boxes with index labels and the pointers low, mid and high', () => {
    draw(<Stage frame={trace[1]} />);
    const boxes = [...host.querySelectorAll('.dx-box')];
    expect(boxes.map((b) => b.querySelector('.dx-v').textContent)).toEqual(REF.map(String));
    expect(boxes.map((b) => b.querySelector('.dx-idx').textContent)).toEqual(REF.map((_, i) => String(i)));
    const ptrs = Object.fromEntries([...host.querySelectorAll('.dx-ptr')].map((p) => [p.dataset.ptr, p.style.getPropertyValue('--at')]));
    expect(ptrs).toEqual({ low: '0', mid: '7', high: '14' });
    expect(boxes[7].dataset.st).toBe('scan');
  });
  it('the thrown-away half is greyed with a dashed outline', () => {
    draw(<Stage frame={trace[2]} />);
    const boxes = [...host.querySelectorAll('.dx-box')];
    expect(boxes.filter((b) => b.dataset.out).map((b) => b.querySelector('.dx-v').textContent)).toEqual(['37', '41', '45', '52', '58', '63', '70', '77']);
    const out = host.querySelectorAll('.dx-out');
    expect(out).toHaveLength(1);
    expect(out[0].style.getPropertyValue('--a')).toBe('7');
    expect(out[0].style.getPropertyValue('--b')).toBe('14');
  });
  it('the found box pops green, with both halves greyed', () => {
    draw(<Stage frame={trace[6]} />);
    const boxes = [...host.querySelectorAll('.dx-box')];
    expect(boxes[5].dataset.st).toBe('found');
    expect(host.querySelectorAll('.dx-out')).toHaveLength(2);
    expect(boxes.filter((b) => b.dataset.out)).toHaveLength(12);
  });
});

describe('the other scene types', () => {
  const end = (algo, input) => record({ algo, input }).trace.at(-1);
  it.each([
    ['buckets', end('hashBuckets', { keys: [12, 7, 25], m: 5, find: 7 })],
    ['stack', end('stackOps', { ops: ['push 1', 'push 2'] })],
    ['queue', end('queueOps', { ops: ['push_back 1', 'push_back 2'] })],
    ['list', end('listWalk', { values: [4, 7, 1], find: 7 })],
    ['tree', end('treeBfs', { values: [8, 3, 10, null, 6] })],
    ['graph', end('graphBfs', { nodes: [{ id: 'A', x: 0, y: 0 }, { id: 'B', x: 1, y: 1 }], edges: [['A', 'B']], start: 'A' })],
    ['grid', end('gridFlood', { grid: [[1, 0], [1, 1]], start: [0, 0] })],
    ['dp', end('dpStairs', { n: 4 })],
    ['calls', record({ algo: 'fibCalls', input: { n: 2 } }).trace[2]],
  ])('%s', (kind, frame) => {
    draw(<Stage frame={frame} />);
    expect(q(`dx-${kind}`), kind).toBeTruthy();
    expect(q(`dx-${kind}`).textContent.length).toBeGreaterThan(0);
  });
});

describe('code panel, tracker and race bar', () => {
  const step = lesson.steps[1];
  const frame = step.frames.at(-1);
  it('lights the running line in the picked language, and switches', () => {
    const onLang = vi.fn();
    draw(<DsaScene lesson={lesson} frame={frame} step={step} lang="python" onLang={onLang} t={t} />);
    expect(q('dx-lang').value).toBe('python'); // one compact list, not 5 buttons
    expect([...q('dx-lang').options].map((o) => o.textContent)).toEqual(['Plain steps', 'Python', 'Java', 'C++', 'JavaScript']);
    expect(q('dx-hl').textContent.trim()).toBe('if a[i] == target:');
    act(() => { const sel = q('dx-lang'); sel.value = 'java'; sel.dispatchEvent(new Event('change', { bubbles: true })); });
    expect(onLang).toHaveBeenCalledWith('java');
    draw(<DsaScene lesson={lesson} frame={frame} step={step} lang="plain" onLang={onLang} t={t} />);
    expect(q('dx-hl').textContent.trim()).toBe('Is the number in box i the target?');
  });
  it('Wrap long lines (remembered), and Expand code: a larger view that still lights the running line', () => {
    try { localStorage.clear(); } catch { /* none */ }
    draw(<DsaScene lesson={lesson} frame={frame} step={step} lang="python" onLang={() => {}} t={t} />);
    expect(host.querySelector('.dx-lines').classList.contains('dx-wrap')).toBe(false);
    act(() => { q('dx-wrap').click(); });
    expect(host.querySelector('.dx-lines').classList.contains('dx-wrap')).toBe(true);
    expect(q('dx-wrap').getAttribute('aria-pressed')).toBe('true');
    expect(localStorage.getItem('nm7-dx-code-wrap')).toBe('true');
    act(() => { q('dx-expand').click(); });
    const big = document.querySelector('[data-testid="dx-code-big"]');
    expect(big.getAttribute('role')).toBe('dialog');
    expect(big.querySelector('.dx-line[data-hl]').textContent.trim()).toBe('if a[i] == target:');
    const next = lesson.steps[2];
    draw(<DsaScene lesson={lesson} frame={next.frames.at(-1)} step={next} lang="python" onLang={() => {}} t={t} />);
    act(() => { q('dx-expand').click(); });
    expect(document.querySelector('[data-testid="dx-code-big"] .dx-line[data-hl]').textContent).toBe(q('dx-hl').textContent); // follows the step
    act(() => { document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' })); });
    expect(document.querySelector('[data-testid="dx-code-big"]')).toBeNull();
  });
  it('a drag handle between the stage and the code panel: arrow keys resize it, the width is remembered', () => {
    try { localStorage.clear(); } catch { /* none */ }
    draw(<DsaScene lesson={lesson} frame={frame} step={step} lang="python" onLang={() => {}} t={t} />);
    const handle = q('dx-divider');
    expect(handle.getAttribute('role')).toBe('separator');
    expect(q('cx-scene').style.getPropertyValue('--dx-side')).toBe('340px');
    act(() => { handle.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true })); });
    expect(q('cx-scene').style.getPropertyValue('--dx-side')).toBe('360px');
    expect(localStorage.getItem('nm7-dx-code-width')).toBe('360');
    draw(<DsaScene lesson={lesson} frame={frame} step={step} lang="python" onLang={() => {}} t={t} />);
    expect(q('cx-scene').style.getPropertyValue('--dx-side')).toBe('360px');
    act(() => { handle.ownerDocument.querySelector('[data-testid="dx-divider"]').dispatchEvent(new MouseEvent('dblclick', { bubbles: true })); });
    expect(q('cx-scene').style.getPropertyValue('--dx-side')).toBe('340px');
  });
  it('the tracker shows the live variables and the race bar both ways', () => {
    draw(<DsaScene lesson={lesson} frame={frame} step={step} lang="python" onLang={() => {}} t={t} />);
    const vars = [...q('dx-tracker').querySelectorAll('.dx-var')].map((d) => `${d.querySelector('dt').textContent}=${d.querySelector('dd').textContent}`);
    expect(vars).toEqual(['i=3', 'a[i]=23', 'target=61']);
    expect(q('dx-race-mine').textContent).toBe('4');
    expect(q('dx-race-other').textContent).toBe('7');
    expect(q('dx-race').textContent).toContain('Stop at the match');
    expect(q('dx-race').textContent).toContain('Check every box');
  });
  it('the cost step races a big input; a common mistake step marks its buggy line', () => {
    const cost = lesson.steps.find((s) => s.race);
    draw(<DsaScene lesson={lesson} frame={cost.frames.at(-1)} step={cost} lang="python" onLang={() => {}} t={t} />);
    expect(q('dx-race-mine').textContent).toBe('10,00,000');
    const mistake = lesson.steps.find((s) => s.bug);
    draw(<DsaScene lesson={lesson} frame={mistake.frames.at(-1)} step={mistake} lang="python" onLang={() => {}} t={t} />);
    expect(host.querySelector('[data-bug]').textContent.trim()).toBe('answer = i');
    expect(q('dx-bugnote')).toBeTruthy();
  });
});

describe('graphs with letters, weights and arrows (chapters 13 and 16)', () => {
  it('a weighted graph shows each weight; a trie shows letters, arrows and end marks', () => {
    const nodes = [{ id: 'A', x: 10, y: 50 }, { id: 'B', x: 50, y: 20 }, { id: 'C', x: 90, y: 50 }];
    draw(<Stage frame={record({ algo: 'dijkstra', input: { nodes, edges: [['A', 'B', 4], ['B', 'C', 2]], start: 'A' } }).trace.at(-1)} />);
    expect([...host.querySelectorAll('.dx-weight')].map((w) => w.textContent)).toEqual(['4', '2']);
    draw(<Stage frame={record({ algo: 'trie', input: { words: ['ab'], find: 'ab' } }).trace.at(-1)} />);
    expect([...host.querySelectorAll('.dx-tnode')].map((n) => n.firstChild.textContent)).toEqual(['*', 'a', 'b']);
    expect(host.querySelectorAll('.dx-head').length).toBe(2);
    expect(host.querySelector('.dx-tnode:last-child').dataset.st).toBe('scan');
    expect(q('dx-graph').querySelector('figcaption').textContent).toBe('directed graph');
  });
  it('the race bar says "about 10^k" for counts too big to write out', () => {
    expect(raceNum(1000000)).toBe('10,00,000');
    expect(raceNum(1.4e209)).toBe('about 10^209');
  });
});
