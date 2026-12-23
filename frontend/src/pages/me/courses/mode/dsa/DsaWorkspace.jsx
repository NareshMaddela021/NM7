// DSA course mode (PLAN DSA-BEGINNER), screen e): one course problem (a practice problem, the assignment or a
// chapter's grand assignment) in the one coding layout every coding question uses (practice/problem/CodingLayout.jsx,
// the same as the Practice problem page):
//   top          Previous / Next (the question before or after, else the course unit before or after)
//   left tabs    Description (number, title, level, Solved, the problem, at least 3 examples with Input, Output and
//                Explanation, the constraints), Tutorial (the steps, why, then the full answer in the language picked),
//                Hints (idea, approach, outline: one at a time), Discuss, My submissions
//   right        the language picker (Python, JavaScript; Java and C++ shown as coming soon; chapter 1: Python only),
//                More, the editor, Testcase / Test result, and the footer with Debug, Run and Submit
// Python and JavaScript run in this browser (lib/coding/run.js: the same engines as Practice). Java and C++ do not run
// yet (no code runner): the picker cannot choose them. A pass is kept in this browser (localStore.js) and sent to the
// server (lib/dsacourse/api.js), which completes Coding practice and the Assignment. The code is kept per problem and
// language in this browser.
import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowLeft, IcArrowRight, IcCheck } from '../../../../../components/icons';
import { allPassed, runCases } from '../../../../../lib/coding/run';
import { engineCases, engineProblem, starterCode } from '../../../../../lib/dsacourse/run';
import { COURSE_LANGS, langLabel } from '../../../../../lib/dsacourse/lang';
import { constraintsOf, examplesFor } from '../../../../../lib/dsacourse/describe';
import { startCasesOf } from '../../../../../lib/dsacourse/run';
import { pickerOptions, runnableLang } from '../../../../../lib/coding/langs';
import { formatCode } from '../../../../../lib/coding/formatCode';
import { threadId } from '../../../../../lib/discuss';
import CodingLayout from '../../../practice/problem/CodingLayout';
import { ExampleBlock, HintSteps, SubmissionList, Tutorial } from '../../../practice/problem/CodingParts';
import { DebugBody, DebugPanel, Result, Testcase } from '../../../practice/problem/TestPanel';
import { useQuestionNotes } from '../../../../../lib/questionNotes';
import Discuss from '../../../practice/problem/Discuss';
import { storeOf } from '../localStore';
import { isGiven, oneRun } from '../../../../../lib/pycourse/given';

/** PLAN PY: run a given-values problem: every case in one Python, its values read in front of line 1 (given.js). */
function runGiven({ lang, code, p, cases }) {
  const one = oneRun(code, cases);
  const job = runCases({ lang, code: one.code, p, cases: one.cases });
  return { stop: job.stop, done: job.done.then((out) => (out.status === 'ok' ? { ...out, cases: out.cases.map((x, k) => ({ ...x, input: cases[k].args[0] })) } : out)) };
}

const HINT_NAMES = [['idea', 'Hint 1: the idea'], ['approach', 'Hint 2: the approach'], ['outline', 'Hint 3: the outline']];
const FILE = { python: 'main.py', javascript: 'main.js', java: 'Main.java', cpp: 'main.cpp' };
export const LATER = 'Java and C++ will run on the code runner later. To run your code now, use Python or JavaScript.';

const show = (q, v) => (q.type === 'program' ? String(v) : JSON.stringify(v));
const inputOf = (q, t) => (q.type === 'program' ? t.in : q.params.map((p, j) => `${p.name} = ${JSON.stringify(t[0][j])}`).join('\n'));
// PLAN PY: a test's files are part of its key (two examples can read the same input with other files)
const argsKey = (args, files, fetch) => args.join('\u0000') + (files ? `\u0000${JSON.stringify(files)}` : '') + (fetch ? `\u0000${JSON.stringify(fetch)}` : '');

/** The full answer in a language: a tab per language that has one. */
function AnswerCode({ q, lang }) {
  const have = COURSE_LANGS.filter((l) => q.solution?.[l.id]);
  const [pick, setPick] = useState(have.some((l) => l.id === lang) ? lang : have[0]?.id);
  if (!have.length) return <p className="muted">The written answer for this problem is coming soon.</p>;
  const shown = have.some((l) => l.id === pick) ? pick : have[0].id;
  return (
    <div className="stack g4" data-testid="cm-answer">
      <div className="pp-cases" role="tablist" aria-label="Answer language">
        {have.map((l) => <button key={l.id} type="button" role="tab" aria-selected={shown === l.id} className="pp-case" onClick={() => setPick(l.id)} data-testid={`cm-ans-${l.id}`}>{l.label}</button>)}
      </div>
      <pre className="px-pre px-code" data-testid="cm-answer-code">{q.solution[shown]}</pre>
    </div>
  );
}

/** "... O(n) time and O(1) extra memory." -> { time: 'O(n)', memory: 'O(1)' } when the tutorial says them. */
export function costOf(text) {
  const s = String(text || '');
  const time = /(O\([^)]*\))\s+time/i.exec(s)?.[1] || '';
  const memory = /(O\([^)]*\))\s+(?:extra\s+)?(?:memory|space)/i.exec(s)?.[1] || '';
  return { time, memory };
}


/**
 * q: the problem; langs: the languages offered; lang / setLang: the student's language; back: { path, title } (the
 * coding list; null: no top bar, the grand assignment); prev / next: { path, title } or null (the question or course
 * unit before / after); onResult({ lang, passed, passedTests, totalTests }) -> Promise (the server's answer, or null);
 * solved: already solved on the account.
 */
export default function DsaWorkspace({ kit = null, q, langs, lang: wanted, setLang, back, prev, next, onResult, solved = false }) {
  const kind = kit?.kind || 'dsa'; // PLAN PY: the Python course keeps its own code, notes and threads
  const STORE = storeOf(kit?.id || 'dsa');
  const local = STORE.useLocalCourse();
  const st = local.q[q.id] || {};
  const lang = runnableLang(wanted, langs);
  // given values are Python lines (pycourse/given.js): only a Python run goes that way, never a JavaScript one
  const givenRun = lang === 'python' && isGiven(q);
  const [docV, setDocV] = useState(0);
  const saved = st.code && typeof st.code === 'object' ? st.code[lang] : null;
  const [code, setCode] = useState(() => saved ?? starterCode(q, lang));
  const [res, setRes] = useState(null);
  const notes = useQuestionNotes(`${kind}:${q.id}`);
  const [solvedNow, setSolvedNow] = useState(null);
  const [cases, setCases] = useState(() => startCasesOf(q));
  const [note, setNote] = useState('');
  const job = useRef(null);
  const editor = useRef(null);
  // a new problem or language: its own saved code (or its starter)
  useEffect(() => {
    const s = STORE.localCourse().q[q.id]?.code;
    setCode((s && typeof s === 'object' ? s[lang] : null) ?? starterCode(q, lang));
    setDocV((v) => v + 1); setRes(null); setSolvedNow(null);
  }, [q, lang, STORE]); // STORE: one store per course, the same object every render
  useEffect(() => { setCases(startCasesOf(q)); }, [q]);
  useEffect(() => () => job.current?.stop?.(), []);
  const say = (text) => { setNote(text); setTimeout(() => setNote((n) => (n === text ? '' : n)), 4000); };
  const edit = (text) => {
    setCode(text);
    const s = STORE.localCourse();
    const was = s.q[q.id]?.code;
    STORE.saveCode(q.id, { ...(was && typeof was === 'object' ? was : {}), [lang]: text });
  };
  const running = res?.status === 'running';
  const p = engineProblem(q);
  const go = async (mode) => {
    job.current?.stop?.();
    // Run and Debug: the cases in the Testcase panel (a case that is one of the tests has its answer); Submit: every test
    const known = new Map(engineCases(q).map((c) => [argsKey(c.args, c.files, c.fetch), c.expected]));
    const list = mode === 'submit' ? engineCases(q) : cases.map((c) => ({ ...c, expected: known.get(argsKey(c.args, c.files || q.files, c.fetch)) ?? null }));
    const at = Date.now();
    setRes({ status: 'running', kind: mode, at }); setSolvedNow(null);
    // PLAN PY: a given-values problem runs each case on its own, its values in front of the first line (given.js)
    const r = givenRun ? runGiven({ lang, code, p, cases: list }) : runCases({ lang, code, p, cases: list });
    job.current = r;
    const out = await r.done;
    if (job.current !== r) return;
    job.current = null;
    setRes({ ...out, kind: mode, at });
    if (mode !== 'submit' || out.status === 'stopped') return;
    const passed = allPassed(out);
    const passedTests = out.status === 'ok' ? out.cases.filter((c) => c.ok === true).length : 0;
    STORE.saveSubmit(q.id, { checks: passed ? 3 : 0, score: Math.round((passedTests / Math.max(1, list.length)) * 10), verdict: passed ? 'accepted' : 'wrong', solved: passed, lang, passedTests, totalTests: list.length });
    setSolvedNow(passed);
    await onResult?.({ lang, passed, passedTests, totalTests: list.length });
  };
  const format = () => {
    const tidy = formatCode(lang, code);
    if (tidy.trim() === code.trim()) { say('Your code is already tidy.'); return; }
    if (!editor.current?.replaceAll?.(tidy)) { edit(tidy); setDocV((v) => v + 1); }
    say('Formatted.');
  };
  const isSolved = solved || !!st.solved || solvedNow === true;
  const examples = examplesFor(q);
  const cost = costOf(q.tutorial?.why);
  const tabs = {
    desc: (
      <div className="stack g12" data-testid="cm-desc">
        <h1 className="pp-title" data-testid="cm-q-title">{q.display}. {q.title}</h1>
        <div className="row g8 wrap">
          <span className={`cm-lv cm-lv-${String(q.level || 'easy').toLowerCase()}`} data-testid="cm-q-level">{q.level}</span>
          {isSolved && <span className="px-solved" data-testid="cm-q-solved"><IcCheck size={14} />Solved</span>}
        </div>
        <p className="px-text" data-testid="cm-q-prompt">{q.prompt}</p>
        {examples.map((e, k) => {
          const t = q.tests[e.test];
          const files = q.type === 'program' ? (t.files || q.files) : null;
          // PLAN PY: a test that reads files shows them under its input (the file name, then what is in it)
          const inputNode = files ? (
            <div className="stack g4">
              <pre className="cl-pre">{inputOf(q, t) || '(no input)'}</pre>
              {Object.entries(files).map(([name, text]) => <div key={name} className="stack g4" data-testid="cm-q-file"><span className="cl-io-h">File {name}</span><pre className="cl-pre">{text || '(empty file)'}</pre></div>)}
            </div>
          ) : null;
          return <ExampleBlock key={e.test} n={k + 1} input={inputOf(q, t)} inputNode={inputNode} output={show(q, q.type === 'program' ? t.out : t[1])} explanation={e.why} />;
        })}
        <div className="stack g4" data-testid="cm-constraints"><strong className="small">Constraints</strong><ul className="cl-steps">{constraintsOf(q).map((c) => <li key={c}>{c}</li>)}</ul></div>
      </div>
    ),
    tutorial: <Tutorial key={q.id} steps={q.tutorial?.steps || []} why={q.tutorial?.why || ''} solution={<AnswerCode q={q} lang={lang} />} time={cost.time} memory={cost.memory}
      mistake={q.mistake ? `${q.mistake.text} ${q.mistake.why || ''}`.trim() : ''} locked={!isSolved} />,
    hints: <HintSteps key={q.id} hints={HINT_NAMES.map(([k]) => q.hints?.[k]).filter(Boolean)} names={HINT_NAMES.filter(([k]) => q.hints?.[k]).map(([, n]) => n)} />,
    discuss: <Discuss qid={threadId(kind, q.id)} />,
    subs: <SubmissionList rows={(st.subs || []).slice().reverse().map((s) => ({ verdict: s.verdict, lang: langLabel(s.lang || 'python'), detail: `${s.passedTests ?? 0} / ${s.totalTests ?? 0} tests`, at: s.at }))} />,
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
  const result = (
    <>
      {res?.kind === 'debug' ? <DebugBody res={res} /> : <Result key={res?.at || 0} res={res} />}
      {solvedNow === true && <p className="px-note ok" data-testid="cm-accepted"><IcCheck size={14} />Accepted. Every test passed.</p>}
      {solvedNow === false && <p className="px-note bad" data-testid="cm-wrong">Not yet. Look at the tests that did not pass.</p>}
    </>
  );
  return (
    <CodingLayout testid="cm-workspace" top={top} tabs={tabs}
      picker={{ value: lang, options: pickerOptions(COURSE_LANGS.filter((l) => langs.includes(l.id))), onChange: setLang }}
      ed={{ file: FILE[lang], text: code, docKey: `${q.id}:${lang}:${docV}`, onChange: edit, label: `${langLabel(lang)} for ${q.title}`, editorRef: editor, plainTestid: 'cm-code' }}
      onFormat={format} onReset={() => { edit(starterCode(q, lang)); setDocV((v) => v + 1); say('Back to the starter code.'); }}
      notice={note ? <p className="px-note" role="status" data-testid="cm-note">{note}</p> : null}
      testcase={<Testcase p={q.type === 'program' ? { kind: 'stdio', files: q.files, inputLabel: givenRun ? 'The given values (one name = value line each; change them to try another case)' : q.files?.['index.html'] ? 'What you do on the page, one per line: click #id, type #id text, press #id Enter' : kit?.inputLabel } : { params: q.params, returns: q.returns }} cases={cases} setCases={setCases} lang={lang} />}
      result={result} saved="Saved" langLabel={langLabel(lang)} running={running}
      onRun={() => go('run')} onSubmit={() => go('submit')} onDebug={() => go('debug')} onStop={() => { job.current?.stop?.(); job.current = null; setRes(null); }}
      notes={notes} debugPanel={<DebugPanel res={res} />} />
  );
}
