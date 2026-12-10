// @vitest-environment happy-dom
// nm7 Courses, AI basics for everyone: the AI scenes draw their frames (lib/lessons/ai/play.js, from the reference
// lesson's pre-written data): the text box's word chips with the new word added, the LLM box pulsing while it scores,
// the chance bars grown with the top one highlighted and the picked one outlined, the loop diagram lighting its
// stage, the phone keyboard's suggestion row, confident wrong words in red, chat, compare, tokens and cards, and the
// New words list.
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { ct } from '../../../lib/lessons/strings';
import { compile } from '../../../lib/lessons/ai/play';
import AiScene, { NewWords } from './AiScene';

globalThis.IS_REACT_ACT_ENVIRONMENT = true;
const { default: REF } = await import('../../../content/courses/ai/lessons/ai-2-1.json');
const t = ct('en');
let host; let root;
const q = (id) => host.querySelector(`[data-testid="${id}"]`);
const draw = (frame) => act(() => { root.render(<AiScene frame={frame} t={t} />); });
const frames = (k) => compile(REF.steps[k].scene).frames;

beforeEach(() => { host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host); });
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('the predict scene', () => {
  it('the LLM box pulses while it scores and the bars start empty', () => {
    const f = frames(3).find((x) => x.pulse);
    draw(f);
    expect(q('ai-llm').dataset.pulse).toBe('true');
    expect(q('ai-llm').textContent).toContain('Scoring every next word');
    expect(q('ai-bar-Delhi').querySelector('.ai-bar-fill').style.width).toBe('0%');
    expect(q('ai-loop-score').dataset.on).toBe('true');
  });
  it('grown bars: the top one highlighted, the picked one outlined, the word added', () => {
    const fr = frames(3);
    const pick = fr.find((x) => x.loop === 'pick');
    draw(pick);
    expect(q('ai-bar-Delhi').querySelector('.ai-bar-fill').style.width).toBe('97%');
    expect(q('ai-bar-Delhi').dataset.top).toBe('true');
    expect(q('ai-bar-Delhi').dataset.picked).toBe('true');
    expect(q('ai-bar-York').dataset.top).toBeUndefined();
    expect(q('ai-loop-pick').getAttribute('aria-current')).toBe('step');
    draw(fr.at(-1));
    const chips = [...q('ai-chips').querySelectorAll('.ai-chip')];
    expect(chips.map((c) => c.textContent).join(' ')).toBe('The capital of India is New Delhi .');
    expect(chips.at(-1).dataset.s).toBe('new');
  });
  it('wrong confident words are red, with the note', () => {
    draw(frames(6).at(-1));
    const wrong = [...host.querySelectorAll('.ai-chip[data-s="wrong"]')].map((c) => c.firstChild.textContent);
    expect(wrong).toEqual(['astronaut', 'Mark']);
    expect(q('ai-note').dataset.tone).toBe('bad');
    expect(q('ai-note').textContent).toContain('No one has walked on Mars yet');
  });
});

describe('the other scenes', () => {
  it('the phone keyboard: the suggestion row, the picked one lit, then added', () => {
    const fr = frames(0);
    draw(fr[1]);
    const row = [...q('ai-suggest').querySelectorAll('li')];
    expect(row.map((li) => li.textContent)).toEqual(['way', 'phone', 'bus']);
    expect(row[0].dataset.on).toBe('true');
    draw(fr[2]);
    expect(q('ai-typed').textContent).toBe("I'm on my way");
  });
  it('generated words appear one at a time', () => {
    const fr = frames(4);
    draw(fr[3]);
    expect(q('ai-chips').querySelectorAll('.ai-chip')).toHaveLength(3);
    expect(q('ai-ask').textContent).toContain('job post');
  });
  it('chat, compare, tokens and cards', () => {
    draw(frames(7).at(-1));
    expect(q('ai-msg-1').textContent).toContain('scores every possible next word');
    draw(compile({ type: 'chat', msgs: [{ from: 'ai', text: 'It was Mark.', wrong: ['Mark'] }] }).frames.at(-1));
    expect(host.querySelector('mark.ai-wrong').firstChild.textContent).toBe('Mark');
    draw(compile({ type: 'chat', msgs: [{ from: 'ai', text: 'x' }] }).frames[1]);
    expect(q('ai-writing')).not.toBeNull();
    draw(compile({ type: 'compare', left: { title: 'Rules', lines: ['a'] }, right: { title: 'Examples', lines: ['b'] } }).frames.at(-1));
    expect(q('ai-compare').textContent).toContain('Examples');
    draw(compile({ type: 'tokens', text: 'unhappy', pieces: ['un', 'happy'] }).frames.at(-1));
    expect(q('ai-tok-count').textContent).toBe('2 tokens');
    draw(compile({ type: 'cards', items: [{ text: 'Spam filter', tag: 'AI', tone: 'ok' }] }).frames.at(-1));
    expect(q('ai-cards').textContent).toContain('Spam filter');
  });
});

describe('New words', () => {
  it('lists each new word with its meaning', () => {
    act(() => { root.render(<NewWords lesson={REF} t={t} />); });
    expect(q('ai-new-words').querySelector('h2').textContent).toBe('New words');
    expect(q('ai-word-predict').textContent).toContain('guess what comes next');
  });
});
