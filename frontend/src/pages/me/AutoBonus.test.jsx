import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { AutoBonus, bonusText, shortDate } from './AutoBonus';

describe('Auto Apply invite bonus', () => {
  it('shows "+5 a day until 7 Dec" while a bonus runs, nothing otherwise', () => {
    const until = Date.UTC(2026, 11, 7, 6);
    expect(shortDate(until)).toBe('7 Dec');
    expect(bonusText({ extra: 5, until })).toBe('+5 a day until 7 Dec');
    expect(renderToStaticMarkup(<AutoBonus bonus={{ extra: 5, until }} />)).toContain('Invite bonus: +5 a day until 7 Dec');
    expect(renderToStaticMarkup(<AutoBonus bonus={null} />)).toBe('');
  });
});
