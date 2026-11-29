// @vitest-environment happy-dom
// PR C: the search box's suggestions as an accessible combobox: fetched while typing (debounced, never for a value
// the page set), Up / Down with aria-activedescendant, Enter takes a suggestion, Escape closes then clears.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, useState } from 'react';
import { createRoot } from 'react-dom/client';
import SearchBox, { DEBOUNCE } from './SearchBox';
import { searchStrings } from './searchStrings';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const s = searchStrings((k) => k, 'en');
const ITEMS = [{ kind: 'role', label: 'Data analyst' }, { kind: 'skill', label: 'Data entry' }, { kind: 'city', label: 'Hyderabad', count: 42 }];

let root; let host; let picked; let fetcher;
function Harness({ start = '' }) {
  const [v, setV] = useState(start);
  return <SearchBox id="q" label="Role, skill or company" value={v} onChange={setV} onPick={(it) => { picked.push(it); setV(it.label); }} s={s} fetcher={fetcher} />;
}
const input = () => host.querySelector('input');
const type = async (text) => {
  const set = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
  await act(async () => { set.call(input(), text); input().dispatchEvent(new Event('input', { bubbles: true })); });
  await act(async () => { vi.advanceTimersByTime(DEBOUNCE + 10); });
  await act(async () => {});
};
const key = async (k) => act(async () => { input().dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true })); });

describe('SearchBox', () => {
  beforeEach(() => {
    vi.useFakeTimers();
    picked = [];
    fetcher = vi.fn(() => Promise.resolve({ items: ITEMS }));
    host = document.createElement('div');
    document.body.appendChild(host);
    root = createRoot(host);
  });
  afterEach(() => { act(() => root.unmount()); host.remove(); vi.useRealTimers(); });

  it('is a labelled combobox that controls a listbox', async () => {
    await act(async () => root.render(<Harness />));
    const el = input();
    expect(el.getAttribute('role')).toBe('combobox');
    expect(el.getAttribute('aria-autocomplete')).toBe('list');
    expect(el.getAttribute('aria-expanded')).toBe('false');
    expect(host.querySelector(`#${el.getAttribute('aria-controls')}`).getAttribute('role')).toBe('listbox');
    expect(host.querySelector('label').getAttribute('for')).toBe('q');
  });

  it('suggests while typing (debounced), moves with the arrows and takes one with Enter', async () => {
    await act(async () => root.render(<Harness />));
    await type('d');
    expect(fetcher).not.toHaveBeenCalled(); // one letter: nothing yet
    await type('dat');
    expect(fetcher).toHaveBeenCalledTimes(1);
    expect(fetcher).toHaveBeenCalledWith('dat');
    const opts = host.querySelectorAll('[role="option"]');
    expect([...opts].map((o) => o.textContent)).toEqual(['Data analystRole', 'Data entrySkill', 'HyderabadCity · 42 jobs']);
    expect(input().getAttribute('aria-expanded')).toBe('true');
    expect(host.querySelector('[aria-live="polite"]').textContent).toContain('3 suggestions');
    await key('ArrowDown');
    await key('ArrowDown');
    expect(input().getAttribute('aria-activedescendant')).toBe('q-opt-1');
    expect(host.querySelector('#q-opt-1').getAttribute('aria-selected')).toBe('true');
    await key('ArrowUp');
    await key('ArrowUp'); // wraps to the last
    expect(input().getAttribute('aria-activedescendant')).toBe('q-opt-2');
    await key('Enter');
    expect(picked).toEqual([ITEMS[2]]);
    expect(input().getAttribute('aria-expanded')).toBe('false');
    await act(async () => { vi.advanceTimersByTime(DEBOUNCE + 10); });
    expect(fetcher).toHaveBeenCalledTimes(1); // the picked value is not looked up again
  });

  it('Escape closes the list, a second Escape clears the box; a value the page set is never looked up', async () => {
    await act(async () => root.render(<Harness start="java developer" />));
    await act(async () => { vi.advanceTimersByTime(DEBOUNCE + 10); });
    expect(fetcher).not.toHaveBeenCalled();
    await type('java dev');
    expect(input().getAttribute('aria-expanded')).toBe('true');
    await key('Escape');
    expect(input().getAttribute('aria-expanded')).toBe('false');
    expect(input().value).toBe('java dev');
    await key('Escape');
    expect(input().value).toBe('');
  });

  it('a late answer never replaces a newer one', async () => {
    let first;
    fetcher = vi.fn((q) => (q === 'da' ? new Promise((r) => { first = r; }) : Promise.resolve({ items: [ITEMS[0]] })));
    await act(async () => root.render(<Harness />));
    await type('da');
    await type('data');
    await act(async () => { first({ items: ITEMS }); });
    expect(host.querySelectorAll('[role="option"]')).toHaveLength(1);
  });
});
