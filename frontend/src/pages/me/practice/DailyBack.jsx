// "Back to today's set": shown on a practice page (aptitude, SQL, coding) opened from Daily practice (?from=daily).
import { Link, useSearchParams } from 'react-router-dom';
import { IcArrowLeft } from '../../../components/icons';
import { DAILY_PATH } from '../../../lib/daily';

export default function DailyBack() {
  const [params] = useSearchParams();
  if (params.get('from') !== 'daily') return null;
  return <Link className="px-back" to={DAILY_PATH} data-testid="dp-back"><IcArrowLeft size={16} />Back to today’s set</Link>;
}
