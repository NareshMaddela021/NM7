// An essay's feedback, for Written English practice and the mock test report: the AI's scores out of 10 (structure,
// grammar and spelling, vocabulary, relevance, overall), up to 10 mistakes with their corrections, 3 tips and an
// improved sample paragraph; and always the basic checks (words, paragraphs, bullets, very long sentences). Without AI
// feedback (none left today, the AI unavailable) the basic checks show with the server's note.
import { IcAlert, IcCheck, IcInfo } from '../../../../components/icons';
import { FALLBACK, TARGET } from '../../../../lib/essay';
import '../../../../styles/essay.css';

const SCORE_NAMES = [
  ['structure', 'Structure'],
  ['grammar', 'Grammar and spelling'],
  ['vocabulary', 'Vocabulary'],
  ['relevance', 'Relevance to the topic'],
  ['overall', 'Overall'],
];

export function BasicChecks({ basic }) {
  if (!basic) return null;
  const [lo, hi] = TARGET;
  return (
    <section className="stack g8" aria-labelledby="es-h-basic" data-testid="es-basic">
      <h3 className="small" id="es-h-basic"><strong>Basic checks</strong></h3>
      <dl className="ap-stats">
        <div><dt>Words</dt><dd data-testid="es-basic-words">{basic.words}</dd></div>
        <div><dt>Paragraphs</dt><dd>{basic.paragraphs}</dd></div>
        <div><dt>Very long sentences</dt><dd>{basic.longSentences?.length || 0}</dd></div>
        <div><dt>Basic score</dt><dd data-testid="es-basic-score">{basic.score}/10</dd></div>
      </dl>
      <span className="xs muted">Target: {lo} to {hi} words in at least 3 paragraphs, no bullet points, no sentence over 35 words.</span>
      {basic.notes?.length > 0 && <ul className="es-hints">{basic.notes.map((n) => <li key={n} className="small">{n}</li>)}</ul>}
      {basic.longSentences?.length > 0 && (
        <span className="xs muted">Long sentences start: {basic.longSentences.map((s) => `"${s}..."`).join(', ')}</span>
      )}
    </section>
  );
}

export default function EssayFeedback({ feedback, basic, note, waiting = false }) {
  return (
    <div className="stack g16" data-testid="es-feedback">
      {note && (
        <p className="px-note" role="status" data-testid="es-note">
          {note === FALLBACK || waiting ? <IcInfo size={16} /> : <IcAlert size={16} />} {note}
        </p>
      )}
      {feedback && (
        <>
          <section className="stack g8" aria-labelledby="es-h-scores">
            <h3 className="small" id="es-h-scores"><strong>AI feedback</strong></h3>
            <dl className="ap-stats" data-testid="es-scores">
              {SCORE_NAMES.map(([k, name]) => (
                <div key={k}><dt>{name}</dt><dd data-testid={`es-score-${k}`}>{feedback.scores?.[k]}/10</dd></div>
              ))}
            </dl>
          </section>
          <section className="stack g8" aria-labelledby="es-h-mistakes">
            <h3 className="small" id="es-h-mistakes"><strong>Mistakes and corrections</strong></h3>
            {feedback.mistakes?.length ? (
              <ol className="es-mistakes" data-testid="es-mistakes">
                {feedback.mistakes.map((m, k) => (
                  <li key={`${m.text}-${k}`}>
                    <span className="es-wrong">{m.text}</span>
                    <span className="small muted"> should be </span>
                    <span className="es-right">{m.correction}</span>
                  </li>
                ))}
              </ol>
            ) : <span className="small"><IcCheck size={14} /> No mistakes found.</span>}
          </section>
          <section className="stack g8" aria-labelledby="es-h-tips">
            <h3 className="small" id="es-h-tips"><strong>3 tips</strong></h3>
            <ul className="es-hints" data-testid="es-tips">{feedback.tips?.map((t) => <li key={t} className="small">{t}</li>)}</ul>
          </section>
          <section className="stack g8" aria-labelledby="es-h-sample">
            <h3 className="small" id="es-h-sample"><strong>An improved paragraph</strong></h3>
            <p className="es-sample" data-testid="es-sample">{feedback.sample}</p>
          </section>
        </>
      )}
      <BasicChecks basic={basic} />
    </div>
  );
}
