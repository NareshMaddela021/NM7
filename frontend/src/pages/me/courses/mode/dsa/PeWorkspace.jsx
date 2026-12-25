// Prompt engineering course (slug pe): a prompt challenge in the one coding layout (CodingLayout, as every coding
// question). Left: Description (the task, what a good answer looks like, 3 examples, what the prompt is checked for),
// Tutorial (the idea step by step, then the model prompt and its token count, after a solve or on request), Hints
// (one at a time), Discuss, My submissions. Right: the prompt editor (always wrapped), the Testcase tab (the inputs the
// prompt will be used with) and the Test result tab (the score, each checklist item met or missed, the token count).
// No AI is called anywhere and no key is needed: Run scores the prompt in this browser
// (lib/promptChallenges/scoring.js: 15 a checklist item, up to 25 for fewer tokens, the exact count by gpt-tokenizer);
// Submit does the same and sends the prompt to the server, which scores it again (app/lessons/pecourse.py). 90 passes.
// The AI product management course (kit pm, app/lessons/pmcourse.py) uses this same workspace. Its question says what
// the student writes: "answerKind": "prompt" (a prompt, as here) or "written" (a short piece of PM writing: a problem
// statement, a spec section, a rollout plan...). A written task reads "Your answer" and counts words in the footer;
// it is scored the same way (the checklist and the token score: a shorter clear answer scores more).
// The Power BI course (kit pb, app/lessons/pbcourse.py) the same way, with "answerKind": "dax" (a DAX measure: "Your
// measure", its token count) or "written" (a short design answer). Power BI does not run in a browser, so a measure is
// never run: it is checked against its checklist like any answer.
import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowLeft, IcArrowRight, IcCheck } from '../../../../../components/icons';
import { PASS, scorePrompt } from '../../../../../lib/promptChallenges/scoring';
import { loadTokenizer, useTokenCount } from '../../../../../lib/promptChallenges/tokenizer';
import { threadId } from '../../../../../lib/discuss';
import { useQuestionNotes } from '../../../../../lib/questionNotes';
import CodingLayout from '../../../practice/problem/CodingLayout';
import { ExampleBlock, HintSteps, SubmissionList, Tutorial } from '../../../practice/problem/CodingParts';
import Discuss from '../../../practice/problem/Discuss';
import { storeOf } from '../localStore';

const HINT_NAMES = ['Hint 1', 'Hint 2', 'Hint 3'];
/** What the student writes, as the screen names it: a prompt (the default) or a written answer. */
const KINDS = {
  prompt: { noun: 'prompt', Noun: 'Prompt', file: 'prompt.txt', model: 'model prompt', short: 'make the prompt shorter' },
  written: { noun: 'answer', Noun: 'Answer', file: 'answer.txt', model: 'model answer', short: 'make the answer shorter' },
  dax: { noun: 'measure', Noun: 'DAX', file: 'measure.dax', model: 'model measure', short: 'make the measure shorter' },
};
export const wordingOf = (q) => KINDS[q?.answerKind] || KINDS.prompt;
/** The number of words in a text (a written answer's footer). */
export const wordCount = (t) => { const s = String(t || '').trim(); return s ? s.split(/\s+/).length : 0; };

/** The score of a prompt with its exact token count (the tokenizer loads on first use). */
export async function scoreNow(q, text) {
  const count = await loadTokenizer();
  const tokens = String(text || '').trim() ? count(text) : 0;
  return { ...scorePrompt(q, text, tokens), tokens };
}

/** The Test result tab: the score, each checklist item met or missed (a missed one with its hint), the tokens. */
export function PromptResult({ res, q }) {
  const w = wordingOf(q);
  if (!res) return <p className="muted" data-testid="pe-res-empty">Press Run to check your {w.noun} against the checklist.</p>;
  if (res.status === 'running') return <p className="muted" aria-busy="true">Checking your {w.noun}...</p>;
  if (res.status === 'empty') return <p className="px-note bad" data-testid="pe-res-blank">Write your {w.noun} first. The box is empty.</p>;
  const pass = res.score >= PASS;
  return (
    <div className="stack g12" data-testid="pe-result">
      <p className={`cl-verdict ${pass ? 'ok' : 'bad'}`} data-testid="pe-score"><b>{res.score} / 100</b> {pass ? 'Passed.' : `Not yet: ${PASS} or more passes.`}</p>
      <ul className="pe-checks" aria-label="Checklist">
        {res.results.map((c) => (
          <li key={c.id} data-met={c.ok || undefined} data-testid={`pe-check-${c.id}`}>
            <b>{c.ok ? 'Met' : 'Missed'}</b>: {c.text}{!c.ok && c.hint ? <span className="muted"> {c.hint}</span> : null}
          </li>
        ))}
      </ul>
      <p className="small" data-testid="pe-tokens">
        Checklist {res.checklist} of 75. Fewer tokens {res.tokenPoints} of 25: your {w.noun} is {res.tokens} tokens; the {w.model} is {q.refTokens}. Full marks at {q.refTokens} tokens or fewer, once every item is met.
      </p>
    </div>
  );
}

export default function PeWorkspace({ kit, q, back, prev, next, onResult, solved = false }) {
  const STORE = storeOf(kit?.id || 'pe');
  const local = STORE.useLocalCourse();
  const st = local.q[q.id] || {};
  const saved = typeof st.code === 'string' ? st.code : st.code?.prompt;
  const [text, setText] = useState(() => saved ?? q.starter ?? '');
  const [docV, setDocV] = useState(0);
  const [res, setRes] = useState(null);
  const [solvedNow, setSolvedNow] = useState(null);
  const [note, setNote] = useState('');
  const editor = useRef(null);
  const latest = useRef(0);
  const notes = useQuestionNotes(`${kit?.kind || 'pe'}:${q.id}`);
  const { tokens, exact } = useTokenCount(text);
  const w = wordingOf(q);
  useEffect(() => { if (!note) return undefined; const t = setTimeout(() => setNote(''), 2500); return () => clearTimeout(t); }, [note]);
  const edit = (v) => { setText(v); STORE.saveCode(q.id, { prompt: v }); };
  const go = async (mode) => {
    const at = Date.now();
    latest.current = at;
    if (!text.trim()) { setRes({ status: 'empty', at }); return; }
    setRes({ status: 'running', at }); setSolvedNow(null);
    const r = await scoreNow(q, text);
    if (latest.current !== at) return;
    setRes({ status: 'ok', at, ...r });
    if (mode !== 'submit') return;
    const passed = r.score >= PASS;
    const met = r.met.length;
    const total = r.results.length;
    STORE.saveSubmit(q.id, { checks: met, score: r.score, verdict: passed ? 'accepted' : 'wrong', solved: passed, lang: 'prompt', tokens: r.tokens, passedTests: met, totalTests: total });
    setSolvedNow(passed);
    await onResult?.({ lang: 'prompt', passed, passedTests: met, totalTests: total, prompt: text, tokens: r.tokens });
  };
  const isSolved = solved || !!st.solved || solvedNow === true;
  const examples = (q.examples || []).slice(0, 3);
  const tabs = {
    desc: (
      <div className="stack g12" data-testid="cm-desc">
        <h1 className="pp-title" data-testid="cm-q-title">{q.display}. {q.title}</h1>
        <div className="row g8 wrap">
          <span className={`cm-lv cm-lv-${String(q.level || 'easy').toLowerCase()}`} data-testid="cm-q-level">{q.level}</span>
          {isSolved && <span className="px-solved" data-testid="cm-q-solved"><IcCheck size={14} />Solved</span>}
        </div>
        <p className="px-text" data-testid="cm-q-prompt">{q.prompt}</p>
        {q.output && <p className="px-text" data-testid="pe-output"><b>A good answer: </b>{q.output}</p>}
        {examples.map((e, k) => <ExampleBlock key={k} n={k + 1} input={e.input} output={e.answer} explanation={e.explain} />)}
        <div className="stack g4" data-testid="pe-checklist">
          <strong className="small">Your {w.noun} is checked for</strong>
          <ul className="cl-steps">{(q.mustHaves || []).map((m) => <li key={m.id}>{m.text}</li>)}</ul>
          <p className="small muted">Each item is worth 15 points, and up to 25 more for a short {w.noun}: {PASS} or more passes. No AI is called: the
            checker reads your {w.noun}, so say each thing in plain words.</p>
        </div>
      </div>
    ),
    tutorial: (
      <Tutorial key={q.id} steps={q.tutorial?.steps || []} why={q.tutorial?.why || ''} locked={!isSolved}
        mistake={q.mistake || ''}
        solution={(
          <div className="stack g4" data-testid="pe-reference">
            <pre className="cl-pre pe-wrap">{q.reference}</pre>
            <span className="small muted">{q.refTokens} tokens</span>
          </div>
        )} />
    ),
    hints: <HintSteps key={q.id} hints={(q.hints || []).slice(0, 3)} names={HINT_NAMES} />,
    discuss: <Discuss qid={threadId(kit?.kind || 'pe', q.id)} />,
    subs: <SubmissionList empty={`No submissions yet. Press Submit to check your ${w.noun} and save it.`} rows={(st.subs || []).slice().reverse().map((s) => ({ verdict: s.verdict, lang: w.Noun, detail: `${s.score ?? 0} / 100, ${s.tokens ?? 0} tokens`, at: s.at }))} />,
  };
  const top = back && (
    <nav className="cl-top cm-pqtop" aria-label="Problems">
      <Link className="cm-pqback" to={back.path} data-testid="cm-ws-back"><IcArrowLeft size={15} />{back.title}</Link>
      <span className="cl-nav">
        {prev ? <Link className="btn btn-outline btn-sm" to={prev.path} data-testid="cm-ws-prev" aria-label={`Previous: ${prev.title}`}><IcArrowLeft size={14} />Previous</Link> : <button type="button" className="btn btn-outline btn-sm" disabled data-testid="cm-ws-prev-off"><IcArrowLeft size={14} />Previous</button>}
        {next ? <Link className="btn btn-outline btn-sm" to={next.path} data-testid="cm-ws-next" aria-label={`Next: ${next.title}`}>Next<IcArrowRight size={14} /></Link> : <button type="button" className="btn btn-outline btn-sm" disabled data-testid="cm-ws-next-off">Next<IcArrowRight size={14} /></button>}
      </span>
    </nav>
  );
  const testcase = (
    <div className="stack g8" data-testid="pe-inputs">
      <p className="small muted">{q.answerKind === 'written' ? 'Your answer is for a case like these.' : q.answerKind === 'dax' ? 'Your measure will be used in reports like these.' : 'Your prompt will be used with inputs like these.'}</p>
      {(q.samples || []).map((s, k) => <div key={k} className="stack g4"><span className="cl-io-h">Input {k + 1}</span><pre className="cl-pre pe-wrap">{s}</pre></div>)}
    </div>
  );
  const result = (
    <>
      <PromptResult res={res} q={q} />
      {solvedNow === true && <p className="px-note ok" data-testid="cm-accepted"><IcCheck size={14} />Accepted. Your {w.noun} scored {PASS} or more.</p>}
      {solvedNow === false && <p className="px-note bad" data-testid="cm-wrong">Not yet. Add what the missed items ask for, or {w.short}.</p>}
    </>
  );
  return (
    <CodingLayout testid="cm-workspace" top={top} tabs={tabs} picker={{ fixed: w.Noun }}
      ed={{ file: w.file, text, docKey: `${q.id}:${docV}`, onChange: edit, label: `Your ${w.noun} for ${q.title}`, editorRef: editor, plainTestid: 'cm-code', wrap: true }}
      onReset={() => { edit(q.starter ?? ''); setDocV((v) => v + 1); setNote(q.starter ? `Back to the starting ${w.noun}.` : 'Cleared.'); }}
      notice={note ? <p className="px-note" role="status" data-testid="cm-note">{note}</p> : null}
      testcase={testcase} result={result} saved="Saved" langLabel={q.answerKind === 'written' ? `Answer, ${wordCount(text)} words` : `${w.Noun}, ${tokens} tokens${exact ? '' : ' (about)'}`} running={res?.status === 'running'}
      onRun={() => go('run')} onSubmit={() => go('submit')} onStop={() => { latest.current = 0; setRes(null); }}
      notes={notes} />
  );
}
