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

describe('PR L6-SQL: the intro card and topic intro words', async () => {
  const { INTRO_STRINGS } = await import('./introStrings');
  it('Telugu and Hindi have every English key; the lesson page finds them', () => {
    const en = Object.keys(INTRO_STRINGS.en).sort();
    expect(Object.keys(INTRO_STRINGS.te).sort()).toEqual(en);
    expect(Object.keys(INTRO_STRINGS.hi).sort()).toEqual(en);
    const t = stepT('en');
    expect(t('ix.intro')).toBe('Intro');
    expect(t('ix.start', { n: '3.1' })).toBe("I've read this, start lesson 3.1");
    expect(t('ix.topicRow')).toBe('Topic intro'); // the course page's row, from the course words
  });
});
