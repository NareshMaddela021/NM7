// nm7 Courses, Git and GitHub basics: the practice GitHub as a lesson scene shows it (a step's `show` with "hub"): the
// repository the lesson works with, its branches with their newest commit, and its pull requests with their review
// and comments. Read only: the scene's commands and practice GitHub events (lib/lessons/git/play.js) change it.
import { taskHubRepo } from '../../../../lib/lessons/git/tasks';
import { hubHistory, reviewStatus } from '../../../../lib/lessons/git/hub';

const REVIEW = { approved: 'gx.hubBox.approved', changes: 'gx.hubBox.changes' };

export default function HubBox({ world, t }) {
  const repo = taskHubRepo(world);
  if (!repo) return null;
  const branches = Object.keys(repo.branches).sort((a, b) => (a === repo.main ? -1 : b === repo.main ? 1 : a.localeCompare(b)));
  return (
    <dl className="gx-tracker" data-testid="gx-hubbox">
      <div><dt>{t('gx.hub.repo')}</dt><dd>{repo.owner}/{repo.name}</dd></div>
      {!branches.length && <div><dt>{t('gx.trk.branches')}</dt><dd className="muted">{t('gx.hubBox.empty')}</dd></div>}
      {branches.map((b) => (
        <div key={b} data-testid={`gx-hubbox-branch-${b}`}>
          <dt>{b}</dt>
          <dd>{t('gx.hubBox.commits', { n: hubHistory(repo, b).length })}</dd>
        </div>
      ))}
      {repo.prs.map((p) => {
        const rv = REVIEW[reviewStatus(p)];
        return (
          <div key={p.n} data-testid={`gx-hubbox-pr-${p.n}`}>
            <dt>#{p.n} {p.title}</dt>
            <dd>{t(`gx.hub.pr.${p.state}`)}{rv ? `, ${t(rv)}` : ''}{p.comments.length ? `, ${t('gx.hubBox.comments', { n: p.comments.length })}` : ''}</dd>
          </div>
        );
      })}
    </dl>
  );
}
