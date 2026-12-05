// The "how do you want to start?" cards: the builder's Start screen and the "New resume" chooser in My resumes.
// Strings: builder.start.<key>.title / .text in src/i18n/pages.json (English is the fallback for other languages).
import '../../styles/builder.css';
import { IcArrowRight, IcCamera, IcCap, IcCopy, IcEdit, IcFile, IcUser } from '../../components/icons';

export const START_ICONS = { profile: <IcUser size={20} />, scratch: <IcEdit size={20} />, linkedin: 'in', resume: <IcFile size={20} />, photos: <IcCamera size={20} />, copy: <IcCopy size={20} />, ready: <IcCap size={20} /> };

/** Where signed-in people find the ready resumes: the dashboard's Templates page, Ready resumes tab (guests: /ready-resumes). */
export const ME_READY_PATH = '/me/templates?tab=ready';

/** The options in order: [key, recommended]. "Ready resumes for freshers" opens /ready-resumes (signed in: ME_READY_PATH). "From my Job Profile" only with a profile (profilePct not null), "Copy
 * one of my resumes" only for people who have one. */
export function startOptions({ profilePct = null, canCopy = false } = {}) {
  const fromProfile = profilePct !== null;
  return [
    ...(fromProfile ? [['profile', profilePct >= 40]] : []),
    ['scratch', !fromProfile || profilePct < 40],
    ['ready'],
    ['linkedin'],
    ['resume'],
    ['photos'],
    ...(canCopy ? [['copy']] : []),
  ];
}

export default function StartCards({ t, opts, onPick, profilePct = null, customer = false, className = '' }) {
  return (
    <div className={`grid-auto g16 bld-start-grid ${className}`.trim()}>
      {opts.map(([k, rec]) => (
        <button key={k} type="button" className={`bld-start-card${k === 'photos' ? ' start-photos' : ''}`} data-rec={rec || undefined} data-testid={`start-${k}`} onClick={() => onPick(k)}>
          <span className="bld-start-ic" aria-hidden="true">{START_ICONS[k]}</span>
          {rec && <span className="badge b-signal">{t('builder.start.recommended')}</span>}
          <strong className="bld-start-title">{t(`builder.start.${k}.title`)}</strong>
          <span className="bld-start-text">{t(`builder.start.${k}.text`, { n: profilePct })}</span>
          {k === 'photos' && !customer && <span className="xs muted" data-testid="start-photos-signin">{t('builder.start.photos.signin')}</span>}
          <span className="bld-start-go"><IcArrowRight size={16} /></span>
        </button>
      ))}
    </div>
  );
}
