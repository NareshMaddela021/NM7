// The playground's modes (STEP C): the snippet playground, project mode and, as they arrive, the notebook, the SQL
// lab and the daily challenges. Each mode is its own lazy page under /playground/...; this bar only links them.
import { NavLink } from 'react-router-dom';
import { translate } from '../../lib/i18n';
import PGL from '../../i18n/playground-learn.json';

export const MODES = [
  { to: '/playground', key: 'pgl.mode.snippet', end: true },
  { to: '/playground/project', key: 'pgl.mode.project' },
  { to: '/playground/notebook', key: 'pgl.mode.notebook' },
  { to: '/playground/sql', key: 'pgl.mode.sql' },
  { to: '/playground/debug', key: 'pgl.mode.debug' },
  { to: '/playground/challenges', key: 'pgl.mode.challenges' },
];

/** The STEP C strings (src/i18n/playground-learn.json), with the playground's own as the fallback table. */
export const learnT = (lang, base) => (k, v) => translate(lang, k, v, k.startsWith('pgl.') ? PGL : base);

export default function ModeNav({ lang }) {
  const t = learnT(lang);
  return (
    <nav className="row g4 pgl-modes" aria-label={t('pgl.modes')} data-testid="pg-modes">
      {MODES.map((m) => (
        <NavLink key={m.to} to={m.to} end={m.end} className={({ isActive }) => `pg-tab${isActive ? ' on' : ''}`}>{t(m.key)}</NavLink>
      ))}
    </nav>
  );
}
