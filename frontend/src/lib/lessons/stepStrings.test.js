import { describe, it, expect } from 'vitest';
import { STEP_STRINGS, stepT } from './stepStrings';

describe('6-step lesson words', () => {
  it('Telugu and Hindi have every English key', () => {
    const en = Object.keys(STEP_STRINGS.en).sort();
    expect(Object.keys(STEP_STRINGS.te).sort()).toEqual(en);
    expect(Object.keys(STEP_STRINGS.hi).sort()).toEqual(en);
  });
  it('stepT finds the step words and the course words', () => {
    const t = stepT('en');
    expect(t('ls.cheatsheet')).toBe('Cheat sheet');
    expect(t('ls.quiz')).toBe('Quiz');
    expect(t('nope.key')).toBe('nope.key');
  });
});
