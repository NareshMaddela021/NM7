// Placement aptitude (/me/practice/aptitude): timed tests, then the 20 topics in four groups (Quantitative aptitude,
// Logical reasoning, Verbal ability, Data interpretation), each with how many of its 100 questions I solved. Topics
// whose questions are not live yet say Coming soon.
import { Link } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcArrowRight, IcClock } from '../../../components/icons';
import { PER_TOPIC, TEST_KINDS, aptLive, aptTopics, topicsByGroup } from '../../../lib/aptitude';
import { useAptitude } from '../../../lib/aptitude/store';
import '../../../styles/practice.css';

function TopicCard({ t, solved }) {
  const pct = Math.round((solved / PER_TOPIC) * 100);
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
          <span className="xs muted">{solved}/{PER_TOPIC} solved</span>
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
  const total = aptTopics().length * PER_TOPIC;
  return (
    <div className="stack g20">
      <Link className="px-back" to="/me/practice"><IcArrowLeft size={16} />Practice</Link>
      <MeHead title="Placement aptitude" sub={`${total.toLocaleString('en-IN')} questions planned in ${aptTopics().length} topics: numbers, reasoning, English and data, like the ones in campus placement tests. Every question has hints, the solution, a shortcut and the common mistake.`} />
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
    </div>
  );
}
