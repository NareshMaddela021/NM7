// @vitest-environment happy-dom
// The "For colleges" menu in the public header (PR CL): a button that says whether it is open, three links (College
// sign in, Start free for your college, Plans and demo), Escape closes it and puts focus back on the button, a click
// outside closes it, and it sits inside the phone Menu too.
import { act, createElement } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import Header from './Header';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
let root; let box;
beforeEach(async () => {
  box = document.createElement('div'); document.body.appendChild(box);
  root = createRoot(box);
  await act(async () => { root.render(createElement(MemoryRouter, { initialEntries: ['/'] }, createElement(Header, { variant: 'public' }))); });
});
afterEach(() => { act(() => root.unmount()); box.remove(); });

const btn = () => [...box.querySelectorAll('.nav-drop-btn')].find((b) => b.textContent === 'For colleges');
const menu = () => box.querySelector('#colleges-menu');

describe('For colleges menu', () => {
  it('is a closed button inside the main menu (also the phone Menu), with three links', () => {
    expect(box.querySelector('#main-nav').contains(btn())).toBe(true);
    expect(btn().getAttribute('aria-expanded')).toBe('false');
    expect(btn().getAttribute('aria-controls')).toBe('colleges-menu');
    expect(menu().hidden).toBe(true);
    expect([...menu().querySelectorAll('a')].map((a) => [a.textContent, a.getAttribute('href')])).toEqual([
      ['College sign in', '/college/login'], ['Start free for your college', '/college/signup'], ['Plans and demo', '/for-orgs'],
    ]);
  });
  it('opens on click; Escape closes it and focus goes back to the button', async () => {
    await act(async () => { btn().click(); });
    expect(btn().getAttribute('aria-expanded')).toBe('true');
    expect(menu().hidden).toBe(false);
    await act(async () => { document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); });
    expect(btn().getAttribute('aria-expanded')).toBe('false');
    expect(document.activeElement).toBe(btn());
  });
  it('a click outside closes it', async () => {
    await act(async () => { btn().click(); });
    expect(menu().hidden).toBe(false);
    await act(async () => { document.body.click(); });
    expect(menu().hidden).toBe(true);
  });
  it('For students still works beside it', async () => {
    const students = [...box.querySelectorAll('.nav-drop-btn')].find((b) => b.textContent === 'For students');
    await act(async () => { students.click(); });
    expect(box.querySelector('#students-menu').hidden).toBe(false);
    expect(menu().hidden).toBe(true);
  });
});
