// nm7 Courses, the side playground for How the web works and APIs (PR L2): the request tester (RequestTester.jsx) on
// nm7's practice API, starting from this lesson's Try it request. Any request may be sent; nothing is checked (the
// lesson's Try it still judges its own task).
import RequestTester from '../RequestTester';

export default function WebPlayground({ lesson, t }) {
  return <div className="pg-web" data-testid="pg-web"><RequestTester start={lesson.tryIt?.start} t={t} /></div>;
}
