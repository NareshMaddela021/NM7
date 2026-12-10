// nm7 Courses I2: what Admin -> Practice -> Courses previews as a lesson's Try it answer. SQL: the query; DSA: the
// Python solution; AI basics: the pre-written right answers (the top word of each round, the made-up sentence, the
// good change of each workbench step, or each card's group). Nothing here calls a model.
import { topWord } from './play';

/** The AI Try it's right answers in plain text. */
export function aiTryAnswer(tr) {
  if (!tr) return '';
  if (tr.type === 'nextWord') return tr.rounds.map((r) => `${r.text} ${topWord(r.bars)}`).join('\n');
  if (tr.type === 'findFact') return `Made up: ${tr.sentences.find((s) => s.made)?.text || ''}`;
  if (tr.type === 'workbench') return tr.steps.map((s, k) => `${k + 1}. ${s.options.find((o) => o.good)?.text || ''}`).join('\n');
  if (tr.type === 'sort') return tr.cards.map((c) => `${tr.bins[c.bin]}: ${c.text}`).join('\n');
  return '';
}

/** Try it's answer to preview for any lesson. */
export function tryItText(lesson) {
  const tr = lesson?.tryIt;
  if (!tr) return '';
  if (lesson.scene === 'ai') return aiTryAnswer(tr);
  return typeof tr.solution === 'string' ? tr.solution : tr.solution?.python || '';
}
