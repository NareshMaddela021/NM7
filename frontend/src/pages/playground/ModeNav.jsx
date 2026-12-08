// The playground's modes (STEP C): the snippet playground, project mode and, as they arrive, the notebook, the SQL
// lab and the daily challenges. Each mode is its own lazy page under /playground/... (or /me/playground/... inside the
// dashboard: pgBase.js); this bar only links them.
import { NavLink } from 'react-router-dom';
import { usePgPath } from './pgBase';
import { translate } from '../../lib/i18n';
import PGL from '../../i18n/playground-learn.json';

/** Each mode's path below the playground's base ('' is the snippet playground). */
export const MODES = [
  { sub: '', key: 'pgl.mode.snippet', end: true },
  { sub: '/project', key: 'pgl.mode.project' },
  { sub: '/notebook', key: 'pgl.mode.notebook' },
  { sub: '/sql', key: 'pgl.mode.sql' },
  { sub: '/debug', key: 'pgl.mode.debug' },
  { sub: '/challenges', key: 'pgl.mode.challenges' },
];

/** The STEP C strings (src/i18n/playground-learn.json), with the playground's own as the fallback table. */
export const learnT = (lang, base) => (k, v) => translate(lang, k, v, k.startsWith('pgl.') ? PGL : base);

export default function ModeNav({ lang }) {
  const t = learnT(lang);
  const pg = usePgPath();
  return (
    <nav className="row g4 pgl-modes" aria-label={t('pgl.modes')} data-testid="pg-modes">
      {MODES.map((m) => (
        <NavLink key={m.sub} to={pg(m.sub)} end={m.end} className={({ isActive }) => `pg-tab${isActive ? ' on' : ''}`}>{t(m.key)}</NavLink>
      ))}
    </nav>
  );
}
