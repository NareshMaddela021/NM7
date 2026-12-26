// Aptitude course (PR APT-L), screens d) Practice questions and the Assignment. A long-format lesson (a course file in
// content/aptitudecourse/lessons, like 3.2) is the code courses' screen (DsaCodingScreen: its 10 questions and the
// assignment, each in AptExercise). A lesson of Aptitude, visually not rewritten yet keeps what it had: its Try it (one
// timed question) and its 3 Placement aptitude questions, solved here as on the old lesson page and saved as before
// (aptitude_answers), so a question solved before shows solved and Practise is done once one of them is solved (the
// old rule, router.solved_practice). Its Assignment is coming soon.
import { Suspense, lazy, useState } from 'react';
import { lazyRetry } from '../../../../../lib/chunks';
import { useCourseT } from '../../../../../lib/lessons/strings';
import useAptSolved from '../../apt/useAptSolved';
import DsaCodingScreen from './DsaCodingScreen';
import { Soon } from './shared';

const AptTryIt = lazy(lazyRetry(() => import('../../apt/AptTryIt')));
const InCoursePractise = lazy(lazyRetry(() => import('../../practise/InCoursePractise')));
const Wait = () => <div className="cm-wait" aria-busy="true" />;

function OldPractise({ lr, progress }) {
  const t = useCourseT();
  const lesson = lr.data.lesson;
  const saved = useAptSolved(lesson.practice || []);
  const [now, setNow] = useState([]);
  const [tried, setTried] = useState(false);
  const solved = [...new Set([...saved, ...now])];
  const onSolved = async (id) => {
    setNow((l) => (l.includes(id) ? l : [...l, id]));
    if (!lr.state.steps.includes('practise')) { await lr.record('practise'); progress?.reload?.(); }
  };
  return (
    <div className="cm-coding" data-testid="apt-old-practise">
      <p className="cm-mut">Solve at least one of these questions to finish this part. Each one also counts in Placement aptitude practice.</p>
      <Suspense fallback={<Wait />}>
        {lesson.tryIt && (
          <section className="cm-card" data-testid="apt-tryit">
            <h2 className="cm-h2">Warm-up: try it</h2>
            <AptTryIt lesson={lesson} t={t} onSolved={() => setTried(true)} solved={tried} />
          </section>
        )}
        <InCoursePractise lesson={lesson} t={t} solved={solved} onSolved={onSolved} />
      </Suspense>
    </div>
  );
}

export default function AptCodingScreen(props) {
  const { item, lr } = props;
  if (lr?.data === undefined) return <Wait />;
  if (lr.data?.course || !lr.data?.lesson) return <DsaCodingScreen {...props} />;
  if (item.part === 'assignment') return <Soon>The assignment for this lesson is coming soon. You can carry on with Next unit.</Soon>;
  return <OldPractise {...props} />;
}
