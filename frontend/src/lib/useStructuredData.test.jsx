// @vitest-environment happy-dom
// The page-level JSON-LD hook: adds the blocks to <head> while the page shows, replaces an older copy with the same
// key, skips empty blocks and takes them off when the page goes.
import { describe, expect, it } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { useStructuredData } from './useStructuredData';
import { breadcrumbJsonLd } from './structuredData';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const tags = () => [...document.head.querySelectorAll('script[data-nm7-ld="crumbs"]')].map((s) => JSON.parse(s.textContent));

function Page({ blocks }) { useStructuredData('crumbs', blocks); return null; }

describe('useStructuredData', () => {
  it('adds, replaces and removes the blocks', () => {
    const old = document.createElement('script'); old.type = 'application/ld+json'; old.dataset.nm7Ld = 'crumbs'; old.textContent = '{"old":1}';
    document.head.appendChild(old); // e.g. a pre-rendered copy
    const el = document.createElement('div');
    const root = createRoot(el);
    const crumbs = breadcrumbJsonLd([['Home', '/'], ['Jobs', '/jobs']]);
    act(() => root.render(<Page blocks={[crumbs, null]} />));
    expect(tags()).toEqual([crumbs]);
    act(() => root.render(<Page blocks={null} />));
    expect(tags()).toEqual([]);
    act(() => root.render(<Page blocks={crumbs} />));
    expect(tags()).toEqual([crumbs]);
    act(() => root.unmount());
    expect(tags()).toEqual([]);
  });
});
