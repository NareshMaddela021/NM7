// The AI tutor (backend app/playground/tutor.py): "Explain the error", "Give me a hint" (a next step, never the
// answer) and "Review my code", one AI answer each within the AI daily limits. Signed-in people only. Without an
// AI answer (the limit, no AI), the error is explained by rules (lib/playground/tutor/rules.js) in the same words
// for everyone. Nothing is saved.
// Hints off: during a timed coding round or a skill check the server refuses (403 "hints_off"); the panel asks
// first (tutorStatus) and then shows only that plain message, no buttons (the rule tips too: no help in a round).
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { LIVE, useAuth } from '../../../lib/auth';
import { askTutor, tutorStatus } from '../../../lib/playground/project/api';
import { explainByRules } from '../../../lib/playground/tutor/rules';

export default function TutorPanel({ language, code, error, problem, lang, t }) {
  const { user } = useAuth();
  const [busy, setBusy] = useState('');
  const [answer, setAnswer] = useState(null); // { mode, lines, ai } | { mode, rules, note }
  const [off, setOff] = useState(''); // the server's "Hints are off ..." message while a round is running
  const can = LIVE && !!user;

  useEffect(() => {
    if (!can) return undefined;
    let live = true;
    tutorStatus().then((s) => { if (live) setOff(s && s.on === false ? s.message || 'Hints are off right now.' : ''); }, () => {});
    return () => { live = false; };
  }, [can]); // eslint-disable-line react-hooks/exhaustive-deps

  const ask = async (mode) => {
    setBusy(mode);
    setAnswer(null);
    try {
      const r = await askTutor({ mode, language, code, error: error || '', problem: problem || null, lang });
      setAnswer({ mode, lines: r.lines, ai: true });
    } catch (e) {
      if (e?.code === 'hints_off') { setOff(e.message || 'Hints are off right now.'); return; }
      setAnswer({ mode, rules: mode === 'explain' ? explainByRules(error) : null, note: e?.status === 429 ? t('pgl.tutor.limit') : t('pgl.tutor.noAi') });
    } finally {
      setBusy('');
    }
  };
  const rulesOnly = () => setAnswer({ mode: 'explain', rules: explainByRules(error), note: '' });

  return (
    <section className="pg-pane stack g8" aria-label={t('pgl.tutor.title')} data-testid="pgl-tutor">
      <h2 className="pg-pane-title">{t('pgl.tutor.title')}</h2>
      {off ? (
        <p className="xs muted" role="status" data-testid="pgl-tutor-off">{off}</p>
      ) : can ? (
        <div className="row g4">
          <button type="button" className="btn btn-outline pg-small" onClick={() => ask('explain')} disabled={!!busy || !error} data-testid="pgl-tutor-explain">{t('pgl.tutor.explain')}</button>
          {problem && <button type="button" className="btn btn-outline pg-small" onClick={() => ask('hint')} disabled={!!busy || !code.trim()} data-testid="pgl-tutor-hint">{t('pgl.tutor.hint')}</button>}
          <button type="button" className="btn btn-outline pg-small" onClick={() => ask('review')} disabled={!!busy || !code.trim()} data-testid="pgl-tutor-review">{t('pgl.tutor.review')}</button>
        </div>
      ) : (
        <div className="row g4">
          <button type="button" className="btn btn-outline pg-small" onClick={rulesOnly} disabled={!error}>{t('pgl.tutor.explain')}</button>
          {LIVE && <Link className="xs" to={`/login?next=${encodeURIComponent(typeof location === 'undefined' ? '/playground' : location.pathname)}`}>{t('pgl.tutor.signIn')}</Link>}
        </div>
      )}
      {!off && busy && <p className="xs muted" role="status">{t('pgl.tutor.thinking')}</p>}
      {!off && answer && (
        <div className="stack g4" role="status" data-testid="pgl-tutor-answer">
          {answer.lines?.map((l, i) => <p key={i} className="xs pgl-tutor-line">{l}</p>)}
          {answer.note && <p className="xs muted">{answer.note}</p>}
          {answer.rules && (
            <p className="xs pgl-tutor-line">
              {answer.rules.line ? `${t('pgl.tutor.line', { n: answer.rules.line })} ` : ''}{t(`pgl.tutor.rule.${answer.rules.key}`)}
            </p>
          )}
          {answer.ai && <p className="xs muted">{t('pgl.tutor.aiNote')}</p>}
        </div>
      )}
    </section>
  );
}
