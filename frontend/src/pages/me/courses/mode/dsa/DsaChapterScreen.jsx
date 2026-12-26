// DSA course mode (PLAN DSA-BEGINNER): a chapter's Grand assignment (one bigger problem in the course workspace,
// content/dsacourse/grand/<chapter id>.json; a pass is sent to POST /api/me/dsacourse/grand/<chapter>/result, 10
// points once) and its Chapter quiz (Quiz.jsx QuizBody, marked on the server, as on SQL).
import { useEffect, useState } from 'react';
import { useStepT } from '../../../../../lib/lessons/stepStrings';
import { kitOf } from '../../../../../lib/dsacourse/kits';
import { QuizBody } from '../../Quiz';
import DsaWorkspace from './DsaWorkspace';
import { Soon, chapterLangs, useItemLang } from './shared';
import '../../../../../styles/course-exam.css';

function Grand({ item, order, progress, done, course }) {
  const kit = kitOf(course?.id);
  const [g, setG] = useState(undefined);
  const [lang, setLang] = useItemLang(order, item);
  useEffect(() => { let on = true; kit.load.loadGrand(item.chapterId).then((x) => on && setG(x || null)); return () => { on = false; }; }, [item.chapterId, kit]);
  if (g === undefined) return <div className="cm-wait" aria-busy="true" />;
  if (!g?.problem) return <Soon>The grand assignment for this chapter is coming soon.</Soon>;
  return (
    <div className="cm-reading-wide" data-testid="cm-grand">
      <DsaWorkspace kit={kit} q={g.problem} langs={chapterLangs(order, item.chapter)} lang={lang} setLang={setLang} back={null} solved={done}
        onResult={async (body) => {
          const r = await kit.api.sendGrand(item.chapterId, body).catch(() => null);
          if (body.passed) { progress?.markGrand?.(item.chapter); progress?.reload?.(); }
          return r;
        }} />
    </div>
  );
}

export default function DsaChapterScreen(props) {
  const { item, course, progress } = props;
  const t = useStepT();
  if (item.kind === 'grand') return <Grand {...props} />;
  return (
    <div className="cm-reading-wide" data-testid="cm-chquiz">
      <section className="mcard stack g12">
        {item.quizId ? <QuizBody course={course.id} quizId={item.quizId} t={t} onDone={() => progress?.reload?.()} /> : <p className="small muted">{t(course.id === 'aptitude' ? 'cx.quizSoon15' : 'cx.quizSoon')}</p>}
      </section>
    </div>
  );
}
