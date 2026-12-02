// The review drawer (Auto Apply 2.0): a panel from the right (a bottom sheet on phones) that lists every answer for one
// application (the kit's ready answers, the profile fields one by one, the cover note), shows "X of Y ready", and asks
// only the questions still missing: yes / no and the company's choices as buttons, numbers and words as boxes. Answers
// go to the saved answers (POST .../review/{id}/answers), so the next application is filled. Nothing is guessed and no
// consent box is ever ticked: consent, declaration and personal questions are listed as "left for you" with no input.
// Used from the Approve tab, Jobs ready and the Nm7 Apply helper's flow (Jobs ready opened with ?review=<id>, and the
// fields the helper couldn't fill). A modal dialog (components/SlideOver): focus stays inside, Esc closes, focus goes
// back to the button that opened it. English, Telugu and Hindi (reviewStrings.js).
import { useCallback, useEffect, useState } from 'react';
import SlideOver from '../../components/SlideOver';
import { useLang } from '../../lib/i18n';
import { http } from '../../services/http';
import { rt } from './reviewStrings';
import '../../styles/me-aa2.css';

const BASE = '/api/me/auto-apply/v2/review';

/** An item's label in the reader's language: profile fields and the cover note are Nm7's own words; a question is the
 * company's words, shown as they are. */
export function labelOf(item, t) {
  if (item.key === 'cover') return t('rv.src.cover');
  if (item.key.startsWith('p:')) {
    const k = `rv.f.${item.key.slice(2)}`;
    const s = t(k);
    return s === k ? item.label : s;
  }
  return item.label;
}

/** The answers to send: only the questions answered, numbers as numbers, words trimmed. */
export function bodyOf(missing, answers) {
  const out = {};
  for (const q of missing) {
    const v = answers[q.id];
    if (v == null || String(v).trim() === '') continue;
    out[q.id] = q.kind === 'number' ? Number(String(v).trim()) : String(v).trim();
  }
  return out;
}

function Choices({ q, value, onPick, t }) {
  const opts = q.kind === 'yesno' ? [['yes', t('rv.yes')], ['no', t('rv.no')]] : q.options.map((o) => [o, o]);
  return (
    <div className="row g8 rv-choices" role="group" aria-labelledby={`rv-q-${q.id}`}>
      {opts.map(([v, label]) => (
        <button key={v} type="button" className={`btn btn-sm ${value === v ? 'btn-signal' : 'btn-outline'}`} aria-pressed={value === v} onClick={() => onPick(v)} data-testid="rv-choice">{label}</button>
      ))}
    </div>
  );
}

function Question({ q, value, onChange, t }) {
  const id = `rv-q-${q.id}`;
  const buttons = q.kind === 'yesno' || (q.kind === 'choice' && q.options.length > 0);
  return (
    <li className="stack g8 rv-q" data-testid="rv-question" data-kind={q.kind}>
      {buttons ? <span id={id} className="small rv-qtext">{q.text}</span> : <label htmlFor={`${id}-in`} id={id} className="small rv-qtext">{q.text}</label>}
      {buttons && <Choices q={q} value={value} onPick={onChange} t={t} />}
      {q.kind === 'number' && <input id={`${id}-in`} className="input" type="number" inputMode="numeric" min="0" step="1" value={value ?? ''} placeholder={t('rv.numberPh')} onChange={(e) => onChange(e.target.value)} />}
      {!buttons && q.kind !== 'number' && (
        <>
          <textarea id={`${id}-in`} className="input" rows={2} maxLength={500} value={value ?? ''} placeholder={t('rv.textPh')} aria-describedby={q.choice ? `${id}-hint` : undefined} onChange={(e) => onChange(e.target.value)} />
          {q.choice && <span id={`${id}-hint`} className="xs muted">{t('rv.choiceHint')}</span>}
        </>
      )}
    </li>
  );
}

/** The drawer's content for one application (`d` is GET .../review/{id}). */
export function ReviewBody({ d, t, onSave, busy = false, err = '' }) {
  const [answers, setAnswers] = useState({});
  const set = (id, v) => setAnswers((a) => ({ ...a, [id]: v }));
  const save = (e) => { e.preventDefault(); onSave(bodyOf(d.missing, answers), () => setAnswers({})); };
  const pct = d.total ? Math.round((d.ready / d.total) * 100) : 100;
  const helperLeft = d.missing.filter((q) => q.source === 'helper').length;
  return (
    <div className="stack g16" data-testid="rv-body">
      <div className="stack g8">
        <span className="xs muted aa2-wrap">{d.job.title}{d.job.company ? ` · ${d.job.company}` : ''}</span>
        <strong className="small" data-testid="rv-progress">{t('rv.progress', { x: d.ready, y: d.total })}</strong>
        <div className="meter" role="progressbar" aria-valuemin={0} aria-valuemax={d.total} aria-valuenow={d.ready} aria-label={t('rv.progress', { x: d.ready, y: d.total })}><span style={{ width: `${pct}%`, background: 'var(--accent)' }} /></div>
        {d.helperFill && d.helperFill.total > 0 && <span className="xs muted" data-testid="rv-helper-fill">{t('rv.helperFill', d.helperFill)}</span>}
      </div>
      {d.missing.length > 0 ? (
        <form className="stack g12 rv-missing" onSubmit={save} aria-labelledby="rv-missing-h" data-testid="rv-missing">
          <h3 id="rv-missing-h" className="small" style={{ margin: 0 }}>{t('rv.missingH', { n: d.missing.length })}</h3>
          {helperLeft > 0 && <span className="xs">{t('rv.helperLeft', { n: helperLeft })}</span>}
          <span className="xs muted">{t('rv.missingHelp')}</span>
          <ul className="stack g12 aa2-list">{d.missing.map((q) => <Question key={q.id} q={q} value={answers[q.id]} onChange={(v) => set(q.id, v)} t={t} />)}</ul>
          {err && <p className="error small" role="alert" style={{ margin: 0 }} data-testid="rv-error">{err}</p>}
          <button type="submit" className="btn btn-signal" style={{ alignSelf: 'flex-start' }} disabled={busy} data-testid="rv-save">{busy ? t('rv.saving') : t('rv.save')}</button>
        </form>
      ) : <p className="small aa2-note" role="status" style={{ margin: 0 }} data-testid="rv-all-ready">{t('rv.allReady')}</p>}
      {d.left.length > 0 && (
        <section className="stack g8" aria-labelledby="rv-left-h" data-testid="rv-left">
          <h3 id="rv-left-h" className="small" style={{ margin: 0 }}>{t('rv.leftH')}</h3>
          <span className="xs muted">{t('rv.leftHelp')}</span>
          <ul className="stack g8 aa2-list">
            {d.left.map((x) => <li key={x.text} className="aa2-kitrow" data-testid="rv-left-item"><span className="stack g4"><span className="small aa2-wrap">{x.text}</span><span className="xs muted">{t(`rv.why.${x.why}`)}</span></span></li>)}
          </ul>
        </section>
      )}
      {d.items.length > 0 && (
        <section className="stack g8" aria-labelledby="rv-items-h">
          <h3 id="rv-items-h" className="small" style={{ margin: 0 }}>{t('rv.itemsH')}</h3>
          <ul className="stack g8 aa2-list">
            {d.items.map((x) => (
              <li key={x.key} className="aa2-kitrow" data-testid="rv-item" data-source={x.source}>
                <span className="stack g4"><span className="xs muted">{labelOf(x, t)} · {t(`rv.src.${x.source}`)}</span><span className={`small aa2-wrap ${x.source === 'cover' ? 'aa2-pre' : ''}`}>{x.value}</span></span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

/** The drawer itself: loads the application's answers, saves answers to the missing questions. */
export default function ReviewDrawer({ id, onClose, toast, onSaved }) {
  const [, lang] = useLang();
  const t = rt(lang);
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);
  const [saveErr, setSaveErr] = useState('');
  const load = useCallback(() => { setErr(''); return http(`${BASE}/${id}`).then(setD, () => setErr(t('rv.error'))); }, [id]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { load(); }, [load]);
  const save = async (answers, clear) => {
    if (!Object.keys(answers).length) { setSaveErr(t('rv.needOne')); return; }
    setBusy(true); setSaveErr('');
    try {
      const r = await http(`${BASE}/${id}/answers`, { method: 'POST', body: { answers } });
      setD(r); clear(); toast?.(t('rv.saved')); onSaved?.(r);
    } catch (x) { setSaveErr(x.message); } finally { setBusy(false); }
  };
  return (
    <SlideOver title={t('rv.title')} onClose={onClose} closeLabel={t('rv.close')} testid="rv-drawer">
      <div className="rv-body stack g16">{err ? (
        <div className="stack g8"><p className="error small" role="alert" style={{ margin: 0 }}>{err}</p><button type="button" className="btn btn-outline btn-sm" style={{ alignSelf: 'flex-start' }} onClick={load}>{t('rv.retry')}</button></div>
      ) : !d ? <p className="small muted" role="status">{t('rv.loading')}</p> : <ReviewBody d={d} t={t} onSave={save} busy={busy} err={saveErr} />}</div>
    </SlideOver>
  );
}

/** "Review answers" (with how many are left to answer) and the drawer it opens. `open` opens it at once (a deep link). */
export function ReviewButton({ id, toast, onChanged, missing = 0, open: first = false, className = 'btn btn-outline btn-sm' }) {
  const [, lang] = useLang();
  const t = rt(lang);
  const [open, setOpen] = useState(first);
  return (
    <>
      <button type="button" className={className} aria-haspopup="dialog" onClick={() => setOpen(true)} data-testid="rv-open">{missing > 0 ? t('rv.openMissing', { n: missing }) : t('rv.open')}</button>
      {open && <ReviewDrawer id={id} toast={toast} onClose={() => setOpen(false)} onSaved={onChanged} />}
    </>
  );
}
