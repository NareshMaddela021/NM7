// Dashboard Home: a small "Today's set: N/5" chip that opens Daily practice. Nothing while loading, on an error or in
// the preview build (the daily set lives on the server).
import { OffLink as Link } from '../menuContext'; // PR D1: a link to a page Admin switched Off is plain text
import { IcCheck, IcTarget } from '../../../components/icons';
import { DAILY_PATH, useDaily } from '../../../lib/daily';

const STYLE = { display: 'inline-flex', alignItems: 'center', gap: 6, minHeight: 44, alignSelf: 'flex-start', textDecoration: 'none', fontWeight: 600 };

export function DailyChipView({ d }) {
  if (!d || !d.total) return null;
  const all = d.done >= d.total;
  return (
    <Link className="chip" style={all ? { ...STYLE, color: '#15803D' } : STYLE} to={DAILY_PATH} data-testid="home-daily" data-done={all || undefined}>
      {all ? <IcCheck size={14} /> : <IcTarget size={14} />}Today’s set: {d.done}/{d.total}
    </Link>
  );
}

export default function DailyChip() {
  const { data } = useDaily();
  return <DailyChipView d={data} />;
}
