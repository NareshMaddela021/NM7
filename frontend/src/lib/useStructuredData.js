// Puts page-level JSON-LD blocks (BreadcrumbList, FAQPage, HowTo from lib/structuredData.js) in <head> while a page
// shows, and takes them off when it goes. `key` names the blocks (data-nm7-ld) so a pre-rendered copy with the same
// key is replaced, not doubled. Falsy blocks are skipped; nothing is added when there are none.
import { useEffect } from 'react';

export function useStructuredData(key, blocks) {
  const list = (Array.isArray(blocks) ? blocks : [blocks]).filter(Boolean);
  const json = list.length ? JSON.stringify(list) : '';
  useEffect(() => {
    if (!json || typeof document === 'undefined') return undefined;
    document.head.querySelectorAll(`script[data-nm7-ld="${key}"]`).forEach((el) => el.remove());
    const els = JSON.parse(json).map((b) => {
      const el = document.createElement('script');
      el.type = 'application/ld+json';
      el.dataset.nm7Ld = key;
      el.textContent = JSON.stringify(b);
      document.head.appendChild(el);
      return el;
    });
    return () => els.forEach((el) => el.remove());
  }, [key, json]);
}
