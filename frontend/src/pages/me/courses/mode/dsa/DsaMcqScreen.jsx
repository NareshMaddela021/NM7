// DSA course mode (PLAN DSA-BEGINNER), screen c) MCQ practice: a lesson's 5 questions, marked on the server as on
// SQL (McqScreen.jsx), and the Start here Quick check (skip chapter 1): about 8 short Python questions marked on the
// server (POST /api/me/dsacourse/start/check, at least `pass` right). A pass makes chapter 1 count as done for this
// student (its lessons, grand assignment and quiz: the server's finished.py and exams.py decide it the same way); the
// chapter can still be opened. The right answers show only after a pass. Without a server (the preview build) it is
// marked and kept in this browser.
import { useEffect, useState } from 'react';
import { LIVE } from '../../../../../services/http';
import { kitOf, skipName } from '../../../../../lib/dsacourse/kits';
import McqScreen, { McqPractice, markAnswers } from '../McqScreen';
import { storeOf } from '../localStore';
import { Soon } from './shared';

function QuickCheck({ item, done, progress, course }) {
  const kit = kitOf(course?.id);
  const STORE = storeOf(kit.id);
  const local = STORE.useLocalCourse();
  const [file, setFile] = useState(undefined);
  const [reveal, setReveal] = useState(null);
  useEffect(() => { let on = true; kit.load.loadStartItem(item.startId).then((x) => on && setFile(x || null)); return () => { on = false; }; }, [item.startId, kit]);
  if (file === undefined) return <div className="cm-wait" aria-busy="true" />;
  if (!file?.quiz?.length) return <Soon>The quick check is coming soon.</Soon>;
  // the questions without their answers on the live site (the server marks them)
  const questions = file.quiz.map((q) => ({ q: q.q, options: q.options, ...(LIVE ? {} : { answer: q.answer, explain: q.explain }) }));
  const list = local.quiz[item.startId] || [];
  const passMark = file.pass || questions.length;
  const passedHere = list.some((a) => a.passed === true) || progress?.skip;
  const shownKey = reveal || (!LIVE && passedHere ? { key: file.quiz.map((q) => q.answer), why: file.quiz.map((q) => q.explain || '') } : null);
  return (
    <div data-testid="cm-quick-check">
      <section className="cm-card cm-read">
        <p data-testid="cm-check-intro">{file.intro}</p>
        {passedHere && <p className="cm-ok" data-testid="cm-check-passed">You passed. {skipName(kit)} counts as done for you. You can still open it any time.</p>}
      </section>
      <McqPractice questions={questions} attempts={list} done={done} reveal={shownKey} need={passMark}
        onSubmit={async (answers) => {
          let m;
          if (LIVE) {
            const r = await kit.api.sendCheck(answers).catch(() => null);
            if (!r) return null;
            m = { right: r.right, total: r.total, results: r.results, passed: !!r.passed };
            if (r.key) setReveal({ key: r.key, why: r.why || [] });
          } else {
            const x = markAnswers(file.quiz, answers);
            m = { ...x, passed: x.right >= passMark };
          }
          STORE.addQuizAttempt(item.startId, { ...m, answers });
          STORE.markStart(item.startId); // taken: the Start here item is done; only a pass skips the chapter
          if (m.passed) { progress?.setSkip?.(true); progress?.reload?.(); }
          return m;
        }} />
    </div>
  );
}

export default function DsaMcqScreen(props) {
  if (props.item.kind === 'start') return <QuickCheck {...props} />;
  return <McqScreen {...props} />;
}
