// Admin -> SEO helpers: changed cells, share and trend text, week labels, the question list from a textarea.
import { describe, expect, it } from 'vitest';
import { cellMap, changeText, changedCells, monthLabel, questionsFromText, shareText, sourcesSeen, weekLabel } from './seoText';

describe('seo log helpers', () => {
  it('sends only the cells that changed', () => {
    const saved = cellMap([{ q: 'q01', engine: 'chatgpt', try: 1, cited: true, who: 'Nm7', note: '' }]);
    const draft = { ...saved, 'q01|chatgpt|2': { cited: false, who: ' Naukri ', note: '' }, 'q02|perplexity|1': { cited: null, who: '', note: '' } };
    expect(changedCells(saved, draft)).toEqual([{ q: 'q01', engine: 'chatgpt', try: 2, cited: false, who: 'Naukri', note: '' }]);
    const cleared = { 'q01|chatgpt|1': { cited: null, who: '', note: '' } };
    expect(changedCells(saved, cleared)).toEqual([{ q: 'q01', engine: 'chatgpt', try: 1, cited: null, who: '', note: '' }]);
  });
  it('says the share and the change plainly', () => {
    expect(shareText({ logged: 4, cited: 3, share: 75 })).toBe('3 of 4 (75%)');
    expect(shareText({ logged: 0, cited: 0, share: null })).toBe('Nothing logged');
    expect(changeText(10)).toBe('+10 pts');
    expect(changeText(-5)).toBe('-5 pts');
    expect(changeText(0)).toBe('no change');
    expect(changeText(null)).toBe('');
    expect(monthLabel('2026-11')).toMatch(/Nov.*2026/);
    expect(weekLabel('2026-11-30')).toMatch(/^Week of 30 Nov.* 2026$/);
  });
  it('shows only the sources that sent visits', () => {
    const sources = [{ key: 'chatgpt', label: 'ChatGPT' }, { key: 'claude', label: 'Claude' }, { key: 'perplexity', label: 'Perplexity' }];
    expect(sourcesSeen(sources, [{ bySource: { perplexity: 1 } }, { bySource: { chatgpt: 2 } }]).map((s) => s.key)).toEqual(['chatgpt', 'perplexity']);
  });
  it('keeps question ids when a line is edited or moved', () => {
    const saved = [{ id: 'q01', text: 'what is nm7.si' }, { id: 'q02', text: 'nsr registration' }];
    expect(questionsFromText('nsr registration\nwhat is nm7.si\n\n new one ', saved)).toEqual([
      { id: 'q02', text: 'nsr registration' }, { id: 'q01', text: 'what is nm7.si' }, { id: undefined, text: 'new one' },
    ]);
    expect(questionsFromText('what is nm7.si, really\nnsr registration', saved)).toEqual([
      { id: 'q01', text: 'what is nm7.si, really' }, { id: 'q02', text: 'nsr registration' },
    ]);
  });
});
