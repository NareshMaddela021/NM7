import { describe, expect, it } from 'vitest';
import { metaFor } from './meta';
import { TEMPLATE_COUNT } from '../pages/home/templateMeta';

describe('the template count', () => {
  it('is the same on /templates and /builder as the real number of templates', () => {
    for (const path of ['/templates', '/builder']) {
      const m = metaFor(path);
      const nums = `${m.title} ${m.description}`.match(/(\d+) (?:free, )?(?:ATS-safe )?(?:resume )?templates|(\d+) Free/gi) || [];
      expect(nums.length, path).toBeGreaterThan(0);
      for (const n of nums) expect(Number(n.match(/\d+/)[0]), `${path}: ${n}`).toBe(TEMPLATE_COUNT);
    }
  });
});
