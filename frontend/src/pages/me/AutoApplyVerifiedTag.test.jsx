// Auto Apply 2.0 -> Rules: "Add my Verified tag" shows only with a tag, says what it adds, and is unticked by default.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { VerifiedTagView, tagLine } from './AutoApplyVerifiedTag';

const tag = { status: 'verified', test: 'SQL', role: 'Data Analyst', score: 84, expiresAt: Date.UTC(2027, 2, 1) };

describe('Verified tag on Auto Apply', () => {
  it('shows nothing without a tag', () => {
    expect(renderToStaticMarkup(<VerifiedTagView d={{ on: false, tags: [] }} />)).toBe('');
    expect(renderToStaticMarkup(<VerifiedTagView d={null} />)).toBe('');
  });
  it('is unticked by default and says what it adds', () => {
    const out = renderToStaticMarkup(<VerifiedTagView d={{ on: false, tags: [tag] }} onChange={() => {}} />);
    expect(out).toContain('Add my Verified tag');
    expect(out).not.toContain('checked=""');
    expect(out).toContain('Data Analyst: Verified, 84/100, until');
    expect(renderToStaticMarkup(<VerifiedTagView d={{ on: true, tags: [tag] }} onChange={() => {}} />)).toContain('checked=""');
  });
  it('says when no tag is valid', () => {
    const out = renderToStaticMarkup(<VerifiedTagView d={{ on: true, tags: [{ ...tag, status: 'held' }] }} onChange={() => {}} />);
    expect(out).toContain('No tag is valid right now');
    expect(tagLine({ ...tag, status: 'review' })).toBe('Data Analyst: Being checked by our team');
  });
});
