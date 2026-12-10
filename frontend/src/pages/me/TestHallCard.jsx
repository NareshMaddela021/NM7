// Home: tests from my college's test hall (PR T). The server lists a published test from a day before it opens until
// two weeks after it closes, only while I share with that college. My own score shows when the college shows it.
import { Link } from 'react-router-dom';
import { IcClock } from '../../components/icons';
import { useApi } from '../admin/live/common';
import { tt } from '../org/testHallStrings';

const t = tt();

export function TestHallList({ tests }) {
  if (!tests?.length) return null;
  return (
    <section className="mcard stack g8" aria-labelledby="th-home-title" data-testid="th-home">
      <h2 className="h5" id="th-home-title">{t('th.me.card')}</h2>
      <ul className="stack g8">
        {tests.map((x) => (
          <li key={x.id} className="row between g8" style={{ flexWrap: 'wrap' }} data-testid="th-home-row">
            <span className="stack g2">
              <strong className="small">{x.name}</strong>
              <span className="xs muted"><IcClock size={12} /> {x.college} · {x.phase === 'scheduled' ? t('th.me.opensIn', { when: x.when }) : x.phase === 'open' ? t('th.me.openNow', { when: x.when }) : t('th.me.closed')}</span>
              {x.result && <span className="xs" data-testid="th-home-score">{t('th.me.score', x.result)}</span>}
            </span>
            {x.status === 'submitted' ? <span className="mchip mchip-neutral">{t('th.me.done')}</span>
              : x.phase !== 'closed' && <Link to={`/me/test-hall/${encodeURIComponent(x.id)}`} className="btn btn-outline og-btn-sm" data-testid="th-home-open">{t('th.me.take')}</Link>}
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function TestHallCard() {
  const st = useApi('/api/me/college-tests');
  return <TestHallList tests={st.data?.tests} />;
}
