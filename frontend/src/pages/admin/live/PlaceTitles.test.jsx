// Admin -> Jobs -> Collector review, 30 Nov: live jobs whose title is only a place ("Vilnius, Lithuania").
import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { PlaceTitles } from './JobPages';

describe('Collector review: titles that are only a place', () => {
  it('starts with a Check button and moves nothing on its own', () => {
    const run = vi.fn();
    const html = renderToStaticMarkup(<PlaceTitles run={run} busy={false} toast={() => {}} onDone={() => {}} />);
    expect(html).toContain('Live jobs whose title is only a place');
    expect(html).toContain('data-testid="rq-place-check"');
    expect(html).not.toContain('rq-place-move');
    expect(run).not.toHaveBeenCalled();
  });
});
