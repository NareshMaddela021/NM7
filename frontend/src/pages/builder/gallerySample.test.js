import { describe, expect, it } from 'vitest';
import { DEFAULT_DESIGN, TEMPLATE_PRESETS } from './design';
import { FIT, GALLERY_SAMPLE, sampleDesign, sampleFor } from './gallerySample';
import { INITIAL } from './schema';

describe('template gallery sample', () => {
  it('is a complete software-engineer resume, separate from the demo person', () => {
    expect(GALLERY_SAMPLE.personal.name).toBe('Sai Varsha');
    expect(GALLERY_SAMPLE.personal.headline).toMatch(/^Software Engineer/);
    expect(GALLERY_SAMPLE.personal.phone).toBe('+91 98XXX XXXXX');
    expect(GALLERY_SAMPLE.exp).toHaveLength(2);
    expect(GALLERY_SAMPLE.proj).toHaveLength(2);
    expect(GALLERY_SAMPLE.ach).toHaveLength(3);
    expect(INITIAL.personal.headline).not.toMatch(/Software Engineer/); // the builder's demo person is unchanged
  });

  it('has a fit for real templates only, cutting the last achievement first', () => {
    for (const k of Object.keys(FIT)) expect(TEMPLATE_PRESETS[k]).toBeTruthy();
    expect(sampleFor('work')).toBe(GALLERY_SAMPLE);
    const one = sampleFor('twocol');
    expect(one.ach.map((a) => a.title)).toEqual(GALLERY_SAMPLE.ach.slice(0, 2).map((a) => a.title));
    expect(one.proj).toHaveLength(2);
    expect(sampleFor('formal').personal.name).toBe('Sai Varsha');
  });

  it('tightens the page only for templates that need it', () => {
    expect(sampleDesign('work', DEFAULT_DESIGN)).toEqual(DEFAULT_DESIGN);
    expect(sampleDesign('fresher', DEFAULT_DESIGN).lineHeight).toBeLessThan(DEFAULT_DESIGN.lineHeight);
  });
});
