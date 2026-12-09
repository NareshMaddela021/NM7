// Practice home: the College contests card (C4), only when the student's college has made a contest for them. Kept
// in its own small module so the Practice home doesn't load the contest pages.
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { LIVE, http } from '../../../services/http';
import { IcArrowRight, IcTrophy } from '../../../components/icons';
import { ME_BASE, ME_PATH } from '../../../lib/collegeContests';

/** The card on the Practice home: only when the student's college has made a contest for them. */
export default function CollegeContestsCard() {
  const [n, setN] = useState(0);
  useEffect(() => {
    if (!LIVE) return undefined; // the demo has no colleges
    let on = true;
    http(ME_BASE).then((d) => on && setN((d?.contests || []).length), () => {});
    return () => { on = false; };
  }, []);
  if (!n) return null;
  return (
    <section className="px-card" data-testid="px-college-contests">
      <span className="row g8 small muted"><IcTrophy size={16} />College contests</span>
      <strong className="px-card-title">Contests from your college</strong>
      <span className="small muted">Timed contests your college made for its students. Register before the start.</span>
      <Link className="btn btn-outline px-go" to={ME_PATH} style={{ alignSelf: 'flex-start' }}>Open college contests<IcArrowRight size={16} /></Link>
    </section>
  );
}
