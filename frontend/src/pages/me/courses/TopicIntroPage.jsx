// nm7 Courses, PR L6-SQL: a chapter's topic intro on its own page (/me/courses/:course/topic/:chapter), opened from
// the course page's "Topic intro" row before the chapter's first lesson. The words are lesson data
// (content/courses/<course>/intros/<chapter id>.json, lib/lessons/extras/intros.js); Intros.jsx draws them. "I've
// read this, start lesson N.1" records the Topic step of that lesson (it counts toward the lesson's completion) and
// opens the lesson; Download as PDF makes the same words into a PDF in the browser.
import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { IcArrowLeft, IcChevronRight } from '../../../components/icons';
import { coursePath, courseById, lessonPath } from '../../../lib/lessons';
import { loadIntro } from '../../../lib/lessons/extras/intros';
import { saveStep } from '../../../lib/lessons/stepStore';
import { setMark } from '../../../lib/lessons/marks';
import { hasQuiz } from '../../../lib/lessons/quiz';
import { useCourseT } from '../../../lib/lessons/strings';
import { TopicIntroBody, useTopicPdf } from './Intros';
import '../../../styles/courses.css';

export default function TopicIntroPage() {
  const { course: courseId, chapter: chapterId } = useParams();
  const t = useCourseT();
  const navigate = useNavigate();
  const course = courseById(courseId);
  const chapter = course?.chapters.find((c) => c.id === chapterId) || null;
  const [intro, setIntro] = useState(undefined);
  useEffect(() => {
    let on = true;
    setIntro(undefined);
    loadIntro(courseId, chapterId).then((x) => on && setIntro(x));
    return () => { on = false; };
  }, [courseId, chapterId]);
  const [pdf, download] = useTopicPdf(intro, course, chapter);
  if (intro === undefined) return <p className="muted" role="status">{t('cx.loading')}</p>;
  if (!intro || !course || !chapter) {
    return (
      <div className="stack g12">
        <Link className="px-back" to={course ? coursePath(course.id) : '/me/courses'}><IcArrowLeft size={16} />{course?.title || t('cx.title')}</Link>
        <p className="mcard mcard-tight" role="alert">{t('ix.notHere')}</p>
      </div>
    );
  }
  const first = chapter.lessons[0];
  const start = async () => {
    setMark(first.id, { topic: true });
    try { await saveStep(first.id, 'topic'); } catch { /* the lesson page asks again; reading it is never lost here */ }
    navigate(lessonPath(course.id, first.id));
  };
  return (
    <div className="stack g16" data-testid="ix-topic-page">
      <nav aria-label={t('cx.crumbs')}>
        <ol className="cx-crumbs">
          <li><Link to="/me/courses">{t('cx.title')}</Link></li>
          <li><IcChevronRight size={14} className="cx-sep" /><Link to={coursePath(course.id)}>{course.title}</Link></li>
          <li aria-current="page"><IcChevronRight size={14} className="cx-sep" />{t('cx.chapterN', { n: chapter.n })}</li>
        </ol>
      </nav>
      <header className="stack g4">
        <span className="small muted">{t('ix.topicOf', { n: chapter.n })}</span>
        <h1 className="display me-h1 cx-h1">{intro.name}</h1>
      </header>
      <TopicIntroBody intro={intro} course={course} chapter={chapter} onStart={start} onPdf={download} pdf={pdf} quiz={hasQuiz(course.id, chapter.quiz)} t={t} />
    </div>
  );
}
