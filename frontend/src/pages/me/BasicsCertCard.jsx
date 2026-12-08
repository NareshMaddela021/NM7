// The Programming basics certificate on the Job Profile: the "Show my Programming basics certificate" switch
// (privacy.basicsCert, off by default) and the card others see while it is on (the expert's view of a shared Job
// Profile gets it from GET /api/work/<order>/profile only with the switch on). Earned with all 25 topic badges
// (pages/me/practice/BasicsHome.jsx). Kept small: no content imports.
import { IcCap } from '../../components/icons';

/** "Tue 8 Dec 2026" for a time in ms (or ''). */
const when = (ms) => { try { return ms ? new Date(ms).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : ''; } catch { return ''; } };

/** The certificate card: { earned, at, topics }. Nothing when it is not earned. */
export function BasicsCertView({ cert, testid = 'basics-cert' }) {
  if (!cert?.earned) return null;
  return (
    <section className="card stack g8" aria-label="Programming basics certificate" data-testid={testid}>
      <strong className="row g8"><IcCap size={16} />Programming basics certificate</strong>
      <span className="small">Passed all {cert.topics || 25} topic checkpoints on Nm7 Practice (Python){cert.at ? `, ${when(cert.at)}` : ''}.</span>
      <span className="xs muted">Practice on Nm7, not a verified skill check.</span>
    </section>
  );
}

/** The Job Profile switch, saved with the other privacy switches. */
export function ShowBasicsCert({ on, onChange }) {
  return (
    <>
      <label className="sh-check"><input type="checkbox" role="switch" checked={!!on} onChange={(e) => onChange(e.target.checked)} data-testid="pf-show-basics-cert" />Show my Programming basics certificate on my Job Profile</label>
      <span className="xs muted" style={{ paddingLeft: 28 }}>Off unless you turn it on. Shown only once you earn it (all 25 topic badges), wherever your Job Profile is shown.</span>
    </>
  );
}
