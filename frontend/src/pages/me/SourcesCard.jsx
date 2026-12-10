// Integrations card "Job sources" (step D, I6): Nm7 reads the public job lists that companies publish on their own
// hiring systems (Greenhouse, Lever, Ashby, SmartRecruiters, Workday), only for companies Nm7's team approved, and
// only India jobs. The card shows the live numbers from GET /api/me/integrations (jobs, companies). Nothing to turn
// on: there is no personal data here.
import { Link } from 'react-router-dom';
import { IcBriefcase } from '../../components/icons';
import { Chip, MeCard } from './kit';

const num = (n) => Number(n || 0).toLocaleString('en-IN');

export default function SourcesCard({ c }) {
  return (
    <MeCard icon={<IcBriefcase />} title={c.title} sub={c.line} testid="int-card-sources" data-status={c.status}
      actions={<Chip tone="ok" testid="int-sources-state">On</Chip>}>
      <div className="stack g8">
        <p className="small" style={{ margin: 0 }} data-testid="int-sources-count">
          <strong>{num(c.jobs)}</strong> {c.jobs === 1 ? 'job' : 'jobs'} from the public job lists of <strong>{num(c.companies)}</strong> {c.companies === 1 ? 'company' : 'companies'}.
        </p>
        <span className="xs muted">Nm7 reads the lists companies publish on their own hiring systems. India jobs only. Never Naukri, LinkedIn or other job boards. You apply on the company&apos;s own page.</span>
        <Link to="/me/find-jobs" className="link-btn small" style={{ alignSelf: 'flex-start' }} data-testid="int-sources-jobs">See jobs</Link>
      </div>
    </MeCard>
  );
}
