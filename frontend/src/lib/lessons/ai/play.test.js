// nm7 Courses, AI basics for everyone: the scene frames (lib/lessons/ai/play.js) and the reference lesson, Predicting
// the next word, exactly as the plan says (8 steps, the percentages, the 3 Try it rounds), plus the Try it judges.
import { describe, expect, it } from 'vitest';
import { AI_PLAYER, aiStates, benchAt, compile, factRight, markParts, roundRight, roundsPassed, sortResults, topWord } from './play';
import REF from '../../../content/courses/ai/lessons/ai-2-1.json';
import { LABELS } from '../labels';

describe('predict frames', () => {
  const scene = { type: 'predict', text: 'The capital of India is', loop: true, rounds: [{ bars: [['New', 92], ['Delhi', 5], ['Mumbai', 2], ['a', 1]] }] };
  const { frames, gate } = compile(scene);
  it('read, score (LLM pulses, bars empty), grow, pick (top highlighted, picked outlined), add', () => {
    expect(frames.map((f) => f.loop)).toEqual([null, 'read', 'score', 'score', 'pick', 'add']);
    expect(frames[2].pulse).toBe(true);
    expect(frames[2].grown).toBe(false);
    expect(frames[3].grown).toBe(true);
    expect(frames[4].bars.find((b) => b.top).w).toBe('New');
    expect(frames[4].bars.find((b) => b.picked).w).toBe('New');
    expect(frames[5].chips.map((c) => c.w).join(' ')).toBe('The capital of India is New');
    expect(frames[5].chips.at(-1).s).toBe('new');
    expect(gate).toBe(3); // a Guess waits with the bars grown, nothing picked
  });
  it('a later round settles the earlier new word and scores again', () => {
    const two = compile({ type: 'predict', text: 'a', rounds: [{ bars: [['b', 60], ['c', 40]] }, { bars: [['d', 70], ['e', 30]] }] }).frames;
    const last = two.at(-1);
    expect(last.chips.map((c) => [c.w, c.s])).toEqual([['a', 'given'], ['b', 'gen'], ['d', 'new']]);
  });
  it('pick null stops after the bars grow; then-words and wrong words in red; the note last', () => {
    expect(compile({ type: 'predict', text: 'x', rounds: [{ bars: [['y', 100]], pick: null }] }).frames.at(-1).chips).toHaveLength(1);
    const trap = compile(REF.steps[6].scene).frames;
    const end = trap.at(-1);
    expect(end.chips.filter((c) => c.s === 'wrong').map((c) => c.w)).toEqual(['astronaut', 'Mark']);
    expect(end.note.tone).toBe('bad');
  });
});

describe('other scenes', () => {
  it('keyboard: suggestions, the picked one lights, then it is added', () => {
    const { frames } = compile(REF.steps[0].scene);
    expect(frames[0].suggest).toEqual(['way', 'phone', 'bus']);
    expect(frames[1].picked).toBe(0);
    expect(frames[2].typed).toBe("I'm on my way");
  });
  it('generate: one word per frame', () => {
    const { frames } = compile({ type: 'generate', prompt: 'p', words: 'one two three', wrong: [2] });
    expect(frames.map((f) => f.chips.length)).toEqual([0, 1, 2, 3, 3]);
    expect(frames.at(-1).chips[2].s).toBe('wrong');
  });
  it('chat: an AI reply shows a writing pulse first; the gate is before the last message', () => {
    const { frames, gate } = compile({ type: 'chat', msgs: [{ from: 'you', text: 'hi' }, { from: 'ai', text: 'hello' }] });
    expect(frames.map((f) => [f.msgs.length, f.writing])).toEqual([[0, null], [1, null], [1, ''], [2, null]]);
    expect(gate).toBe(1);
  });
  it('compare, tokens and cards', () => {
    const c = compile({ type: 'compare', left: { title: 'L', lines: ['a', 'b'] }, right: { title: 'R', lines: ['c'] } });
    expect(c.frames.at(-1).left.lines).toEqual(['a', 'b']);
    expect(c.frames[c.gate].right.lines).toEqual([]);
    const tk = compile({ type: 'tokens', text: 'unhappy', pieces: ['un', 'happy'] });
    expect(tk.frames.at(-1).count).toBe(2);
    const cards = compile({ type: 'cards', items: [{ text: 'x', tag: 'AI' }] });
    expect(cards.frames.at(-1).tagged).toBe(true);
    expect(() => compile({ type: 'nope' })).toThrow();
  });
  it('marks wrong phrases', () => {
    expect(markParts('It was Mark Lee.', ['Mark Lee'])).toEqual([{ text: 'It was ', mark: false }, { text: 'Mark Lee', mark: true }, { text: '.', mark: false }]);
  });
});

describe('the player', () => {
  it('a Guess step plays up to its gate, the reveal plays the rest', () => {
    const g = REF.steps[2];
    const all = compile(g.scene).frames.length;
    const before = AI_PLAYER.frames(null, g, false).length;
    expect(before + AI_PLAYER.reveal(null, g).length).toBe(all);
    expect(AI_PLAYER.frames(null, g, true)).toHaveLength(all);
    const st = aiStates(REF);
    expect(st[2].pre.chips.map((c) => c.w)).not.toContain('New');
    expect(st[2].end.chips.at(-1).w).toBe('New');
    expect(st[3].before).toBe(st[2].end);
  });
});

describe('the reference lesson: Predicting the next word', () => {
  it('has the plan\'s 8 steps in order', () => {
    expect(REF.steps.map((s) => s.title)).toEqual([
      'A very good autocomplete', 'One word at a time', 'Guess which word it adds', 'Add it, then do it again',
      'Long answers are the same loop', 'Words before change the scores', "Where people slip: it predicts, it doesn't check",
      'Every chatbot works like this',
    ]);
    expect(REF.steps.map((s) => s.label)).toEqual(['concept', 'concept', 'guess', 'result', 'result', 'concept', 'mistake', 'concept']);
    expect(LABELS.mistake).toBe('Common mistake'); // what the student sees on that step
  });
  it('uses the plan\'s chances', () => {
    expect(REF.steps[1].scene.rounds[0].bars).toEqual([['New', 92], ['Delhi', 5], ['Mumbai', 2], ['a', 1]]);
    expect(REF.steps[2].guess.options[REF.steps[2].guess.answer]).toBe('New');
    const loop = REF.steps[3].scene;
    expect(loop.loop).toBe(true);
    expect(loop.rounds[0].bars[0]).toEqual(['Delhi', 97]);
    expect(loop.rounds[1].bars[0][0]).toBe('.');
    expect(REF.steps[4].scene.type).toBe('generate');
    expect(REF.steps[5].scene.rounds[0].bars[0]).toEqual(['Calcutta', 78]);
    expect(REF.steps[6].scene.wrong).toEqual(['astronaut', 'Mark']);
    expect(REF.steps[6].scene.note.text).toContain('No one has walked on Mars yet');
  });
  it('has the 3 Try it rounds with their top words', () => {
    expect(REF.tryIt.rounds.map((r) => [r.text, r.bars[0]])).toEqual([
      ['Please find my resume', ['attached', 81]], ['SQL is used to', ['query', 64]], ['Two plus two is', ['four', 96]],
    ]);
    expect(REF.tryIt.rounds[2].why).toContain("pattern, not maths");
  });
});

describe('Try it judges', () => {
  it('Think like an LLM: right is the top word; 2 of 3 passes', () => {
    const r = REF.tryIt.rounds[0];
    expect(topWord(r.bars)).toBe('attached');
    expect(roundRight(r, 'attached')).toBe(true);
    expect(roundRight(r, 'below')).toBe(false);
    expect(roundsPassed(REF.tryIt, [true, false, true])).toBe(true);
    expect(roundsPassed(REF.tryIt, [true, false, false])).toBe(false);
  });
  it('find the fact, workbench and sort', () => {
    const ff = { sentences: [{ text: 'a' }, { text: 'b', made: true }] };
    expect(factRight(ff, 1)).toBe(true);
    expect(factRight(ff, 0)).toBe(false);
    const wb = { start: { prompt: 'p0', answer: 'a0' }, steps: [{ options: [{ good: false }, { good: true, prompt: 'p1', answer: 'a1' }] }] };
    expect(benchAt(wb, 0)).toEqual({ prompt: 'p0', answer: 'a0' });
    expect(benchAt(wb, 1)).toEqual({ prompt: 'p1', answer: 'a1' });
    expect(sortResults({ cards: [{ bin: 0 }, { bin: 1 }] }, [0, 0])).toEqual([true, false]);
  });
});
