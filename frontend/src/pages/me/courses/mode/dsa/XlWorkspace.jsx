// Excel course (slug excel, PR EXCEL-L): one practice task or the assignment in the one coding layout (CodingLayout, as
// every coding question). Left: Description (the task, where the formula goes, 3 examples worked out by the model
// formula), Tutorial (the idea step by step, the model formula after a solve or on request), Hints (one at a time),
// Discuss, My submissions. Right, in place of a code editor: the formula bar (the name box shows the task's cell) over
// the task's small sheet, on nm7's own spreadsheet engine; Testcase (where the formula goes and the hidden checks by
// name) and Test result (each checked cell, yours and the right one).
// Run puts the formula in its cell and fills it down (or right) like the fill handle, then marks every checked cell
// right or wrong. Submit does the same and also judges the formula on the hidden checks (copies of the sheet with other
// codes, a missing code, other prices: lib/excelcourse/judge.js), so a typed answer or a formula that only fits the
// cells on screen does not pass; the result goes to the server (POST /api/me/excelcourse/questions/<id>/result).
// A lesson of the first Excel course not upgraded yet opens its 3 old Practise tasks here too (`old`: no hidden
// checks, saved to excel_tasks as before).
import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowLeft, IcArrowRight, IcCheck } from '../../../../../components/icons';
import { makeSheet } from '../../../../../lib/excel/sheet';
import { snap } from '../../../../../lib/excel/recorder';
import { cellsText, fillRange } from '../../../../../lib/excel/judge';
import { answerAt, runSheet, submitSheet } from '../../../../../lib/excelcourse/judge';
import { useCourseT } from '../../../../../lib/lessons/strings';
import { threadId } from '../../../../../lib/discuss';
import { useQuestionNotes } from '../../../../../lib/questionNotes';
import CodingLayout from '../../../practice/problem/CodingLayout';
import { ExampleBlock, HintSteps, SubmissionList, Tutorial } from '../../../practice/problem/CodingParts';
import Discuss from '../../../practice/problem/Discuss';
import { FormulaBar, FormulaText, SheetGrid } from '../../ExcelGrid';
import { storeOf } from '../localStore';
import '../../../../../styles/excel.css';

const HINT_NAMES = ['Hint 1: the idea', 'Hint 2: the approach', 'Hint 3: the outline'];
const WHY = {
  empty: 'Type a formula first. The cell is empty.',
  notFormula: 'That is a typed value, not a formula. Start with = and read the cells.',
  norefs: 'Your formula must read the cells of the sheet.',
  unreadable: 'Excel cannot read this formula. Check the brackets, commas and quotes.',
};

/** "E4 = K03, D2 = 2106" for an example's changed cells; the sheet as shown otherwise. */
const exampleInput = (set) => (set && Object.keys(set).length ? Object.entries(set).map(([c, v]) => `${c} = ${v === null ? '(empty)' : v}`).join(', ') : 'The sheet as shown');
const where = (q) => (q.fill ? `${q.cell}, filled to ${q.fill}` : q.spill ? `${q.cell}, spilling to ${q.spill}` : q.cell);

/** The Test result tab: the verdict, then each checked cell (yours and the right one), and the hidden checks. */
export function SheetResult({ res, q }) {
  if (!res) return <p className="muted" data-testid="xl-res-empty">Press Run to put your formula in {where(q)} and check every cell.</p>;
  const first = res.mode === 'submit' ? res.first : res;
  const reason = first.reason;
  const ok = res.mode === 'submit' ? res.ok : first.ok;
  return (
    <div className="stack g12" data-testid="xl-ws-result">
      <p className={`cl-verdict ${ok ? 'ok' : 'bad'}`} data-testid="xl-ws-verdict">
        <b>{ok ? (res.mode === 'submit' ? 'Accepted' : 'Every cell is right') : reason === 'needs' ? `Use ${(first.missing || []).join(', ')}` : WHY[reason] || 'Not yet'}</b>
        {res.mode === 'submit' && ` ${res.passed} of ${res.total} sheets passed (the one on screen and ${res.total - 1} hidden).`}
      </p>
      {first.cells?.length > 0 && (
        <table className="cm-tbl xl-ws-cells" data-testid="xl-ws-cells">
          <thead><tr><th scope="col">Cell</th><th scope="col">Yours</th><th scope="col">Right answer</th><th scope="col"><span className="sr-only">Result</span></th></tr></thead>
          <tbody>
            {first.cells.map((c) => (
              <tr key={c.cell} data-ok={c.ok || undefined}><td>{c.cell}</td><td>{c.text || '(empty)'}</td><td>{c.wantText}</td><td>{c.ok ? 'Right' : 'Wrong'}</td></tr>
            ))}
          </tbody>
        </table>
      )}
      {res.mode === 'submit' && res.checks.length > 0 && (
        <ul className="cl-steps" data-testid="xl-ws-hidden">
          {res.checks.map((c) => <li key={c.name}><b>{c.ok ? 'Passed' : 'Failed'}</b>: hidden check, {c.name}</li>)}
        </ul>
      )}
      {!ok && (res.hint || first.hint) && <p className="cx-hint small" data-testid="xl-ws-hint">{res.hint || first.hint}</p>}
    </div>
  );
}

export default function XlWorkspace({ kit, q, back, prev, next, onResult, solved = false }) {
  const t = useCourseT();
  const STORE = storeOf(kit?.id || 'excel');
  const local = STORE.useLocalCourse();
  const st = local.q[q.id] || {};
  const savedText = typeof st.code === 'string' ? st.code : st.code?.formula;
  const [text, setText] = useState(() => savedText ?? q.starter ?? '');
  const [shown, setShown] = useState(null); // the formula on the sheet (after Run or Submit), or null
  const [res, setRes] = useState(null);
  const [sel, setSel] = useState(q.cell);
  const [solvedNow, setSolvedNow] = useState(null);
  const [note, setNote] = useState('');
  const notes = useQuestionNotes(`${kit?.kind || 'excel'}:${q.id}`);
  useEffect(() => { if (!note) return undefined; const id = setTimeout(() => setNote(''), 2500); return () => clearTimeout(id); }, [note]);
  const edit = (v) => { setText(v); STORE.saveCode(q.id, { formula: v }); };
  const sheet = useMemo(() => {
    const s = makeSheet(q.sheet);
    if (shown) { s.put(q.cell, shown); if (q.fill) s.fill(fillRange(q)); }
    return s;
  }, [q, shown]);
  const first = res ? (res.mode === 'submit' ? res.first : res) : null;
  const marks = {};
  for (const c of first?.cells || []) marks[c.cell] = c.ok ? 'good' : 'bad';
  const editing = sel === q.cell;
  const barText = editing ? text : sheet.formula(sel) ?? sheet.text(sel);
  const picture = snap({ sheet, ov: { sel, bar: { cell: sel, text: barText }, marks, arrows: [] } });
  const go = async (mode) => {
    const f = text.trim();
    setSel(q.cell);
    setShown(f && f.startsWith('=') ? f : null);
    setSolvedNow(null);
    const r = mode === 'submit' ? { mode, ...submitSheet(q, f) } : { mode, ...runSheet(q, f) };
    setRes(r);
    if (mode !== 'submit') return;
    STORE.saveSubmit(q.id, { verdict: r.ok ? 'accepted' : 'wrong', solved: r.ok, lang: 'excel', formula: f, passedTests: r.passed, totalTests: r.total });
    setSolvedNow(r.ok);
    await onResult?.({ lang: 'excel', passed: r.ok, passedTests: r.passed, totalTests: r.total, formula: f });
  };
  const isSolved = solved || !!st.solved || solvedNow === true;
  const h = q.hints || {};
  const hints = [h.idea, h.approach, h.outline].filter(Boolean);
  const tabs = {
    desc: (
      <div className="stack g12" data-testid="cm-desc">
        <h1 className="pp-title" data-testid="cm-q-title">{q.display}. {q.title}</h1>
        <div className="row g8 wrap">
          <span className={`cm-lv cm-lv-${String(q.level || 'easy').toLowerCase()}`} data-testid="cm-q-level">{q.level}</span>
          {isSolved && <span className="px-solved" data-testid="cm-q-solved"><IcCheck size={14} />Solved</span>}
        </div>
        <p className="px-text" data-testid="cm-q-prompt">{q.prompt}</p>
        <p className="small" data-testid="xl-ws-where"><b>Your formula goes in </b>{where(q)}. {q.fill ? 'Run fills it like the fill handle. ' : ''}Every cell from {cellsText(q)} is checked.</p>
        {(q.examples || []).slice(0, 3).map((e, k) => (
          <ExampleBlock key={k} n={k + 1} input={`${exampleInput(e.set)}; cell ${e.cell}`} output={answerAt(q, e.cell, e.set ? { set: e.set } : null) || '(empty)'} explanation={e.why} />
        ))}
        {(q.checks || []).length > 0 && <p className="small muted" data-testid="xl-ws-hidden-note">Submit also checks your formula on {q.checks.length} hidden copies of this sheet with other values, so a typed answer does not pass.</p>}
      </div>
    ),
    tutorial: (
      <Tutorial key={q.id} steps={q.tutorial?.steps || []} why={q.tutorial?.why || ''} locked={!isSolved}
        mistake={q.mistake ? `${q.mistake.text} ${q.mistake.why}` : ''}
        solution={<pre className="cl-pre" data-testid="xl-ws-model"><FormulaText text={q.solution} /></pre>} />
    ),
    hints: <HintSteps key={q.id} hints={hints} names={HINT_NAMES} />,
    discuss: <Discuss qid={threadId(kit?.kind || 'excel', q.id)} />,
    subs: <SubmissionList empty="No submissions yet. Press Submit to check your formula on this sheet and the hidden ones."
      rows={(st.subs || []).slice().reverse().map((s) => ({ verdict: s.verdict, lang: 'Formula', detail: `${s.formula || ''} (${s.passedTests ?? 0} / ${s.totalTests ?? 0})`, at: s.at }))} />,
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
  const editor = (
    <div className="xl-ws stack g8" data-testid="xl-ws-sheet">
      <FormulaBar bar={{ cell: sel }} t={t}>
        {editing
          ? <input className="xl-input" value={text} onChange={(e) => edit(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); go('run'); } }}
              aria-label={`Your formula for ${q.cell}`} spellCheck={false} autoCapitalize="off" autoComplete="off" placeholder="=" data-testid="cm-code" />
          : <span className="xl-bartext xl-ro" data-testid="xl-bartext"><FormulaText text={barText} /></span>}
      </FormulaBar>
      {!editing && <p className="xs muted"><button type="button" className="btn btn-ghost btn-sm" onClick={() => setSel(q.cell)} data-testid="xl-ws-back-cell">Back to {q.cell}</button> {sel} is read only.</p>}
      <div className="xl-ws-grid"><SheetGrid snap={picture} t={t} onCell={setSel} testid="xl-ws-grid" label={q.title} /></div>
    </div>
  );
  const testcase = (
    <div className="stack g8" data-testid="xl-ws-cases">
      <p className="small">Your formula goes in <b>{where(q)}</b>. Run checks {cellsText(q)} on the sheet on screen.</p>
      {(q.checks || []).length > 0 && (
        <>
          <p className="small muted">Submit also checks these hidden copies of the sheet:</p>
          <ul className="cl-steps">{q.checks.map((c) => <li key={c.name}>{c.name}</li>)}</ul>
        </>
      )}
    </div>
  );
  const result = (
    <>
      <SheetResult res={res} q={q} />
      {solvedNow === true && <p className="px-note ok" data-testid="cm-accepted"><IcCheck size={14} />Accepted. Your formula is right on every sheet.</p>}
      {solvedNow === false && <p className="px-note bad" data-testid="cm-wrong">Not yet. Look at the cells marked wrong and the hint.</p>}
    </>
  );
  return (
    <CodingLayout testid="cm-workspace" top={top} tabs={tabs} picker={{ fixed: 'Excel formula' }} editor={editor}
      ed={{ file: 'formula.txt', text, onChange: edit, label: `Your formula for ${q.title}` }}
      onReset={() => { edit(q.starter ?? ''); setShown(null); setRes(null); setNote(q.starter ? 'Back to the starting formula.' : 'Cleared.'); }}
      notice={note ? <p className="px-note" role="status" data-testid="cm-note">{note}</p> : null}
      testcase={testcase} result={result} saved="Saved" langLabel={`Formula in ${q.cell}`}
      onRun={() => go('run')} onSubmit={() => go('submit')} notes={notes} />
  );
}
