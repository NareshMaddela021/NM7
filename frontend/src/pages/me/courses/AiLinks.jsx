// nm7 Courses I2: AI basics for everyone, linked from other pages (lib/lessons/ai/links.js; only live lessons, all
// inside nm7). An AI literacy question (Placement aptitude) shows "Learn it" with the lessons that teach it; the
// resume and interview prep pages suggest one lesson of chapter 5 (AI at work). Loaded lazily by those pages, so they
// don't carry the course plan. English only, like the pages they sit on.
import { Link } from 'react-router-dom';
import { IcArrowRight, IcBook } from '../../../components/icons';
import { placeLesson, questionLessons } from '../../../lib/lessons/ai/links';

/** After an AI literacy question is checked: "Learn it: <lesson>" (nothing when no lesson is live). */
export function AiQuestionLessons({ qid }) {
  const lessons = questionLessons(qid);
  if (!lessons.length) return null;
  return (
    <p className="small row g8 wrap" data-testid="ap-ai-lessons">
      <IcBook size={16} />
      {lessons.map((l) => <Link key={l.id} to={l.to} data-testid={`ap-ai-lesson-${l.id}`}>Learn it: {l.title}</Link>)}
    </p>
  );
}

const PLACE_TEXT = {
  resumes: 'Using AI on your resume? Learn to keep it true and tailored',
  interview: 'Practise with AI the right way',
};

/** A small suggestion on the resume or interview prep page: the AI course lesson for it (nothing when not live). */
export default function AiPlaceLesson({ place }) {
  const l = placeLesson(place);
  if (!l) return null;
  return (
    <p className="small row g8 wrap" role="note" data-testid={`ai-place-${place}`}>
      <IcBook size={16} />
      <span>{PLACE_TEXT[place] || 'From AI basics for everyone'}:</span>
      <Link className="row g4" to={l.to} data-testid={`ai-place-go-${place}`}>{l.title}, 5 min<IcArrowRight size={14} /></Link>
    </p>
  );
}
