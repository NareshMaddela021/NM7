// Placement aptitude (/me/practice/aptitude): timed tests, then the 26 topics in six groups (Quantitative aptitude,
// Logical reasoning, Verbal ability, Data interpretation, Programming logic, Technical), each with how many of its
// questions I solved (100 per topic; 300 for Pseudocode, 60 for Cloud, 40 for AI literacy). Topics whose questions are
// not live yet say Coming soon.
import { Link } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcArrowRight, IcClock, IcEdit } from '../../../components/icons';
import { TEST_KINDS, TOTAL_QUESTIONS, aptLive, aptTopics, topicsByGroup } from '../../../lib/aptitude';
import { useAptitude } from '../../../lib/aptitude/store';
import '../../../styles/practice.css';

function TopicCard({ t, solved }) {
  const pct = Math.round((solved / t.total) * 100);
  const inner = (
    <>
      <span className="row g8" style={{ justifyContent: 'space-between' }}>
        <strong className="px-card-title">{t.name}</strong>
        {!t.live && <span className="px-tag px-tag-soon">Coming soon</span>}
      </span>
      <span className="small muted">{t.line}</span>
      {t.live && (
        <>
          <span className="px-bar" aria-hidden="true"><span style={{ width: `${pct}%` }} /></span>
          <span className="xs muted">{solved}/{t.total} solved</span>
        </>
      )}
    </>
  );
  return t.live
    ? <Link className="px-card" to={`/me/practice/aptitude/${t.id}`} data-testid={`ap-topic-${t.id}`}>{inner}</Link>
    : <div className="px-card" data-testid={`ap-topic-${t.id}`}>{inner}</div>;
}

export default function AptitudeHome() {
  const mine = useAptitude();
  return (
    <div className="stack g20">
      <Link className="px-back" to="/me/practice"><IcArrowLeft size={16} />Practice</Link>
      <MeHead title="Placement aptitude" sub={`${TOTAL_QUESTIONS.toLocaleString('en-IN')} questions in ${aptTopics().length} topics: numbers, reasoning, English, data, pseudocode and technical subjects, like the ones in campus placement tests. Every question has hints, the solution, a shortcut and the common mistake.`} />
      {mine.error && <p className="error" role="alert">{mine.error}</p>}
      {aptLive() && (
        <section className="px-card" data-testid="ap-tests">
          <span className="row g8 small muted"><IcClock size={16} />Timed tests</span>
          <strong className="px-card-title">Take a practice test</strong>
          <span className="small muted">{TEST_KINDS.mixed.count} questions in {TEST_KINDS.mixed.seconds / 60} minutes across topics, or {TEST_KINDS.topic.count} in {TEST_KINDS.topic.seconds / 60} minutes on one topic. See your score, accuracy and what to practise next.</span>
          <Link className="btn btn-signal px-go" to="/me/practice/aptitude/test" style={{ alignSelf: 'flex-start' }}>Start a test<IcArrowRight size={16} /></Link>
        </section>
      )}
      {topicsByGroup().map((g) => (
        <section key={g.id} className="stack g12" aria-labelledby={`ap-h-${g.id}`}>
          <h2 className="mcard-title" id={`ap-h-${g.id}`}>{g.name}</h2>
          <ul className="px-grid">
            {g.topics.map((t) => <li key={t.id}><TopicCard t={t} solved={mine.topics[t.id]?.solved || 0} /></li>)}
          </ul>
        </section>
      ))}
      <section className="stack g12" aria-labelledby="ap-h-written">
        <h2 className="mcard-title" id="ap-h-written">Written English</h2>
        <Link className="px-card" to="/me/practice/aptitude/essay" data-testid="ap-essay">
          <span className="row g8 small muted"><IcEdit size={16} />Essay writing · 100 topics</span>
          <strong className="px-card-title">Write an essay, get AI feedback</strong>
          <span className="small muted">200 to 300 words in 20 minutes, like the written-English round of campus tests. Scores for structure, grammar, vocabulary and relevance, with corrections, tips and an improved paragraph. 3 AI checks a day.</span>
        </Link>
      </section>
    </div>
  );
}
