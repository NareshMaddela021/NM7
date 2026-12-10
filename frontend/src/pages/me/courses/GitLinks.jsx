// nm7 Courses G3: Git and GitHub basics, suggested on other pages (lib/lessons/git/links.js; only live lessons, all
// inside nm7). Under the Job Profile's GitHub link: the Show your work chapter; on the Projects page: put a project live
// with its repository link. Loaded lazily by those pages, so they don't carry the course plan. English only, like the
// pages they sit on.
import { Link } from 'react-router-dom';
import { IcArrowRight, IcBook } from '../../../components/icons';
import { gitPlaceLesson } from '../../../lib/lessons/git/links';

const PLACE_TEXT = {
  profile: 'No GitHub yet, or a bare one? Make a profile recruiters notice',
  projects: 'Sending your work as a link? Put it on GitHub, live',
};

/** A small suggestion: the Git course lesson for this page (nothing when it is not live). */
export default function GitPlaceLesson({ place }) {
  const l = gitPlaceLesson(place);
  if (!l) return null;
  return (
    <p className="small row g8 wrap" role="note" data-testid={`git-place-${place}`}>
      <IcBook size={16} />
      <span>{PLACE_TEXT[place] || 'From Git and GitHub basics'}:</span>
      <Link className="row g4" to={l.to} data-testid={`git-place-go-${place}`}>{l.title}, 5 min<IcArrowRight size={14} /></Link>
    </p>
  );
}
