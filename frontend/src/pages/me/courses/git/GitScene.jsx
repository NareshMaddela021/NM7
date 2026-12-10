// nm7 Courses, Git and GitHub basics: one frame of a Git lesson (lib/lessons/git/play.js runs the step's commands on the
// simulated Git and hands over the world after each one). The command bar on top, then the commit graph beside the
// repository tracker, and the file box under them; a step's `show` picks the panels (cmd, graph, files, tracker).
// Side by side on wide screens, stacked on phones (styles/gitcourse.css). Also the lesson's New words list. G3: the
// panel `profile` shows the practice GitHub profile (GitProfile.jsx, read only) for the Show your work chapter.
import { CommandBar, FileBox, Graph, Tracker } from './GitParts';
import GitProfile from './GitProfile';

export { NewWords } from './GitParts';

export default function GitScene({ frame, t }) {
  if (!frame?.world) return null;
  const show = new Set(frame.show || ['cmd', 'graph', 'files', 'tracker']);
  const repo = frame.world.repo;
  return (
    <div className="gx-scene" data-testid="gx-scene">
      {show.has('cmd') && <CommandBar cmd={frame.cmd} t={t} prompt={`${repo.folder} $`} />}
      <div className="gx-stage">
        {show.has('graph') && (
          <section className="gx-panel gx-panel-graph" aria-label={t('gx.graph')}>
            <h3 className="gx-cap">{t('gx.graph')}</h3>
            <Graph repo={repo} t={t} />
          </section>
        )}
        {show.has('tracker') && (
          <section className="gx-panel gx-panel-trk" aria-label={t('gx.tracker')}>
            <h3 className="gx-cap">{t('gx.tracker')}</h3>
            <Tracker world={frame.world} t={t} site={frame.site} />
          </section>
        )}
      </div>
      {show.has('profile') && frame.world.hub && (
        <section className="gx-panel" aria-label={t('gx.pf.title')}>
          <h3 className="gx-cap">{t('gx.pf.title')}</h3>
          <GitProfile hub={frame.world.hub} t={t} />
        </section>
      )}
      {show.has('files') && (
        <section className="gx-panel" aria-label={t('gx.files')}>
          <h3 className="gx-cap">{t('gx.files')}</h3>
          <FileBox repo={repo} focus={frame.focus} t={t} />
        </section>
      )}
    </div>
  );
}
