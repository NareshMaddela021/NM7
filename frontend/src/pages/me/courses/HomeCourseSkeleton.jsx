// nm7 Courses: the Home course card while the account's lesson progress loads (and while its chunk loads: MeHome uses
// it as the Suspense fallback, so it is tiny and uses only base.css). The size of the Continue your course card: a
// title, one line, the bar and two buttons, with no numbers and no Start or Continue that could be wrong.
const line = (width, height) => <span className="shimmer" style={{ display: 'block', width, maxWidth: '100%', height }} />;

export default function HomeCourseSkeleton() {
  return (
    <section className="card stack g8" role="status" aria-busy="true" aria-label="Loading your course progress" data-testid="home-course-loading">
      {line('45%', 20)}
      {line('80%', 18)}
      {line('100%', 8)}
      <span className="row g8 wrap" aria-hidden="true">
        <span className="shimmer" style={{ display: 'inline-block', width: 120, height: 44, borderRadius: 10 }} />
        <span className="shimmer" style={{ display: 'inline-block', width: 120, height: 44, borderRadius: 10 }} />
      </span>
    </section>
  );
}
