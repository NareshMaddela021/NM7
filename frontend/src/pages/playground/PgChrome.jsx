// The public playground pages' header and <main>, or neither inside the customer dashboard (pgBase.js).
import Header from '../../components/Header';
import { headerLabels } from '../../lib/i18n';
import { ME_PG, usePgBase } from './pgBase';

/** The site header on the public pages; inside the dashboard MeLayout already shows its own. */
export function PgHeader({ t0, lang }) {
  const base = usePgBase();
  return base === ME_PG ? null : <Header labels={headerLabels(t0)} lang={lang} />;
}

/** The page's <main> on the public pages; inside the dashboard a plain <div> (MeLayout's AppShell is the <main>). */
export function PgMain({ id, className = '', children, ...rest }) {
  const base = usePgBase();
  if (base === ME_PG) return <div className={`${className} pg-in-me`} {...rest}>{children}</div>;
  return <main id={id} className={className} {...rest}>{children}</main>;
}
