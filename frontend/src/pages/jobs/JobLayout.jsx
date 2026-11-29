// The job page's frame (/jobs/<slug>), full width like the board. Desktop (1024 px and up): the job on the left (its
// head, then the facts, skills and "About the job"), a sidebar on the right that stays in view (apply, save, share,
// your match, the company, pay); the related jobs below, across the page. Phones and tablets: one column in reading
// order, head, then the sidebar (so Apply is right under the title), then the rest of the job, then related jobs.
// The parts are passed in (Jobs.jsx JobPage); this only places them, with the landmarks.

/** head, side, body: the job's parts. below: the related-jobs sections. sideLabel: the sidebar's accessible name. */
export function JobLayout({ head, side, body, below, sideLabel }) {
  return (
    <>
      <article className="job-layout" data-testid="job-detail">
        <div className="job-layout-head">{head}</div>
        <aside className="job-layout-side stack g12" aria-label={sideLabel} data-testid="job-side">{side}</aside>
        <div className="job-layout-body">{body}</div>
      </article>
      {below}
    </>
  );
}

/** A full-width section of job cards under the job ("Similar jobs", "Jobs at Acme"); nothing when there are none. */
export function JobsBelow({ id, title, testid, children }) {
  const items = [children].flat().filter(Boolean);
  if (!items.length) return null;
  return (
    <section className="stack g12 job-below" aria-labelledby={id} data-testid={testid}>
      <h2 id={id} className="job-h2">{title}</h2>
      <div className="job-below-list">{items}</div>
    </section>
  );
}
