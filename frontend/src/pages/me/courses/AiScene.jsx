// nm7 Courses, AI basics for everyone: draws one frame of an AI scene (lib/lessons/ai/play.js builds the frames from
// the lesson's pre-written data; nothing here calls a model). A text box with the words as chips (new words pop in,
// confident wrong words in red), the LLM box that pulses while it scores, next-word chance bars that grow with the
// top one highlighted and the picked one outlined, the loop diagram (read, score, pick, add) lighting per stage, a
// phone keyboard with its suggestion row, chat bubbles, two columns to compare, token chips and cards. Columns sit
// side by side on wide screens and stack on phones; prefers-reduced-motion turns every movement off
// (styles/aicourse.css). Also the lesson's New words list (NewWords).
import { Fragment } from 'react';
import { IcAlert, IcArrowRight, IcCheckCircle, IcInfo, IcMessage, IcMobile, IcSpark, IcUser } from '../../../components/icons';
import { STAGES, markParts } from '../../../lib/lessons/ai/play';
import { newWordsOf } from '../../../lib/lessons/ai/glossary';
import '../../../styles/aicourse.css';

/** The New words list under the lesson title: each term with its meaning in plain words. */
export function NewWords({ lesson, t }) {
  const words = newWordsOf(lesson);
  return (
    <section className="ai-words" aria-labelledby="ai-words-h" data-testid="ai-new-words">
      <h2 className="ai-words-h" id="ai-words-h">{t('ai.newWords')}</h2>
      {words.length ? (
        <dl>
          {words.map((w) => (
            <div key={w.term} className="ai-word" data-testid={`ai-word-${w.term}`}><dt>{w.term}</dt><dd>{w.means}</dd></div>
          ))}
        </dl>
      ) : <p className="small muted">{t('ai.noNewWords')}</p>}
    </section>
  );
}

function Chips({ chips, t, label }) {
  return (
    <p className="ai-chips" aria-label={label} data-testid="ai-chips">
      {chips.map((c, i) => (
        <span key={`${i}-${c.w}`} className="ai-chip" data-s={c.s}>
          {c.w}{c.s === 'wrong' && <span className="sr-only"> ({t('ai.wrongWord')})</span>}
        </span>
      ))}
    </p>
  );
}

function LlmBox({ pulse, t }) {
  return (
    <div className="ai-llm" data-pulse={pulse || undefined} data-testid="ai-llm">
      <IcSpark size={18} />
      <strong>{t('ai.llm')}</strong>
      <span className="xs">{pulse ? t('ai.scoring') : t('ai.waiting')}</span>
    </div>
  );
}

/** Next-word chance bars: [{ w, p, label, top, picked }]; they grow when `grown`. */
export function Bars({ bars, grown, t }) {
  return (
    <section className="ai-bars-wrap" aria-label={t('ai.chances')}>
      <span className="ai-cap">{t('ai.chances')}</span>
      <ol className="ai-bars" data-testid="ai-bars">
        {bars.map((b) => (
          <li key={b.w} className="ai-bar" data-top={b.top || undefined} data-picked={b.picked || undefined} data-testid={`ai-bar-${b.w}`}>
            <span className="ai-bar-w">{b.w}{b.label && <span className="xs muted"> {b.label}</span>}</span>
            <span className="ai-bar-track"><span className="ai-bar-fill" style={{ width: grown ? `${b.p}%` : '0%' }} /></span>
            <span className="ai-bar-p">{b.p}</span>
            <span className="ai-bar-tags">
              {b.top && <span className="mchip mchip-ok">{t('ai.top')}</span>}
              {b.picked && <span className="mchip mchip-accent">{b.yours ? t('ai.yourPick') : t('ai.picked')}</span>}
            </span>
          </li>
        ))}
      </ol>
    </section>
  );
}

function Loop({ stage, t }) {
  return (
    <ol className="ai-loop" aria-label={t('ai.loop')} data-testid="ai-loop">
      {STAGES.map((s, k) => (
        <Fragment key={s}>
          {k > 0 && <li className="ai-loop-arrow" aria-hidden="true"><IcArrowRight size={14} /></li>}
          <li className="ai-loop-stage" data-on={stage === s || undefined} aria-current={stage === s ? 'step' : undefined} data-testid={`ai-loop-${s}`}>{t(`ai.loop.${s}`)}</li>
        </Fragment>
      ))}
    </ol>
  );
}

function Predict({ f, t }) {
  return (
    <>
      <div className="ai-flow">
        <section className="ai-textbox" data-lit={f.lit || undefined}>
          <span className="ai-cap">{t('ai.yourText')}</span>
          <Chips chips={f.chips} t={t} label={t('ai.yourText')} />
        </section>
        <LlmBox pulse={f.pulse} t={t} />
        {f.bars ? <Bars bars={f.bars} grown={f.grown} t={t} /> : <div className="ai-bars-wrap ai-bars-empty" aria-hidden="true" />}
      </div>
      {f.showLoop && <Loop stage={f.loop} t={t} />}
    </>
  );
}

function Generate({ f, t }) {
  return (
    <>
      <div className="ai-flow ai-flow-gen">
        <section className="ai-textbox">
          <span className="ai-cap">{t('ai.ask')}</span>
          <p className="ai-ask" data-testid="ai-ask">{f.prompt}</p>
        </section>
        <LlmBox pulse={f.pulse || (f.loop && f.loop !== null)} t={t} />
        <section className="ai-textbox ai-answer">
          <span className="ai-cap">{t('ai.answer')}</span>
          <Chips chips={f.chips} t={t} label={t('ai.answer')} />
        </section>
      </div>
      {f.showLoop && <Loop stage={f.loop} t={t} />}
    </>
  );
}

const KEYS = ['qwertyuiop', 'asdfghjkl', 'zxcvbnm'];
function Keyboard({ f, t }) {
  return (
    <div className="ai-phone" data-testid="ai-phone">
      <div className="ai-phone-top"><IcMobile size={16} /></div>
      <p className="ai-phone-field" data-testid="ai-typed">
        {f.added ? <>{f.typed.slice(0, f.typed.length - f.added.length)}<span className="ai-chip" data-s="new">{f.added}</span></> : f.typed}
        <span className="ai-caret" aria-hidden="true" />
      </p>
      <ul className="ai-suggest" aria-label={t('ai.keyboard')} data-testid="ai-suggest">
        {f.suggest.map((s, k) => <li key={s} data-on={f.picked === k || undefined}>{s}</li>)}
      </ul>
      <div className="ai-keys" aria-hidden="true">
        {KEYS.map((row) => <div key={row} className="ai-keyrow">{[...row].map((c) => <span key={c}>{c}</span>)}</div>)}
      </div>
    </div>
  );
}

function Chat({ f, t }) {
  return (
    <div className="ai-chat" data-testid="ai-chat">
      {f.msgs.map((m, k) => (
        <div key={k} className="ai-msg" data-from={m.from} data-testid={`ai-msg-${k}`}>
          <span className="ai-msg-who">{m.from === 'ai' ? <IcSpark size={14} /> : m.from === 'you' ? <IcUser size={14} /> : <IcMessage size={14} />}{m.who || ''}</span>
          <p>{markParts(m.text, m.wrong).map((p, i) => (p.mark ? <mark key={i} className="ai-wrong">{p.text}<span className="sr-only"> ({t('ai.wrongWord')})</span></mark> : <Fragment key={i}>{p.text}</Fragment>))}</p>
        </div>
      ))}
      {f.writing !== null && f.writing !== undefined && (
        <div className="ai-msg ai-msg-writing" data-from="ai" data-testid="ai-writing">
          <span className="ai-msg-who"><IcSpark size={14} />{f.writing}</span>
          <p><span className="ai-dots" aria-hidden="true"><i /><i /><i /></span><span className="sr-only">{t('ai.writing')}</span></p>
        </div>
      )}
    </div>
  );
}

function Column({ side }) {
  return (
    <section className="ai-col" data-tone={side.tone || undefined}>
      <h3 className="ai-col-h">{side.title}</h3>
      <ul>{side.lines.map((l) => <li key={l}>{l}</li>)}</ul>
    </section>
  );
}

function Compare({ f }) {
  return <div className="ai-compare" data-testid="ai-compare"><Column side={f.left} /><Column side={f.right} /></div>;
}

function Tokens({ f, t }) {
  return (
    <div className="ai-tokens" data-testid="ai-tokens">
      <p className="ai-ask">{f.text}</p>
      <p className="ai-chips">{f.pieces.map((p, k) => <span key={k} className="ai-tok" data-k={k % 4}>{p.replace(/ /g, ' ')}</span>)}</p>
      {f.count !== null && <p className="ai-tok-count" data-testid="ai-tok-count">{t('ai.tokens', { n: f.count })}</p>}
    </div>
  );
}

function Cards({ f }) {
  return (
    <div className="ai-cardset" data-testid="ai-cards">
      {f.title && <h3 className="ai-col-h">{f.title}</h3>}
      <ul>
        {f.items.map((c) => (
          <li key={c.text} className="ai-card" data-tone={f.tagged ? c.tone || undefined : undefined}>
            <span>{c.text}</span>
            {f.tagged && c.tag && <span className={`mchip ${c.tone === 'bad' ? 'mchip-bad' : c.tone === 'ok' ? 'mchip-ok' : 'mchip-neutral'}`}>{c.tag}</span>}
          </li>
        ))}
      </ul>
    </div>
  );
}

const DRAW = { predict: Predict, generate: Generate, keyboard: Keyboard, chat: Chat, compare: Compare, tokens: Tokens, cards: Cards };
const NOTE_IC = { bad: IcAlert, ok: IcCheckCircle, info: IcInfo };

export default function AiScene({ frame, t }) {
  if (!frame) return null;
  const Draw = DRAW[frame.type];
  const NoteIc = NOTE_IC[frame.note?.tone] || IcInfo;
  return (
    <div className="ai-scene" data-type={frame.type} data-testid="ai-scene">
      {Draw && <Draw f={frame} t={t} />}
      {frame.note && <p className="ai-note" data-tone={frame.note.tone} role="note" data-testid="ai-note"><NoteIc size={16} /><span>{frame.note.text}</span></p>}
    </div>
  );
}
