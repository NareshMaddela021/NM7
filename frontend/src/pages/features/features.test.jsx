// The official pages in the app (rounds G1/G2): the answer first, "Last updated", numbered steps, safety and questions
// render from the same words as the pre-rendered HTML and /llms-full.txt.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { PAGES, SAFETY } from '../../content/featurePages';
import FeatureSections, { Answer, LastUpdated, StatusNote } from './FeatureSections';

const draw = (el) => renderToStaticMarkup(<MemoryRouter>{el}</MemoryRouter>);
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#x27;');

describe('official page sections', () => {
  it('shows "Last updated" with a machine-readable date', () => {
    expect(draw(<LastUpdated />)).toMatch(/Last updated · <time datetime="2026-12-01">1 December 2026<\/time>/i);
  });

  it.each(['about', 'autoApply', 'chromeHelper', 'skillChecks', 'playground', 'pricing'])('%s: answer, numbered steps, safety, questions', (k) => {
    const p = PAGES[k];
    expect(draw(<Answer page={p} />)).toContain(esc(p.answer));
    const out = draw(<FeatureSections page={p} live={null} />);
    expect(out).toMatch(/<h2[^>]*>How it works<\/h2><ol/);
    for (const s of SAFETY) expect(out).toContain(esc(s));
    expect(out).toContain('Questions</h2>');
    expect(out).toContain(esc(p.faq[0][0]));
  });

  it('marks a switched-off feature as not open to everyone yet', () => {
    expect(draw(<StatusNote page={PAGES.chromeHelper} live={{ chromeHelper: false }} />)).toContain('Not open to everyone yet');
    expect(draw(<StatusNote page={PAGES.chromeHelper} live={{ chromeHelper: true }} />)).toBe('');
  });
});
