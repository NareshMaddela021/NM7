// Batch P1b: "What Nm7 understood", shown right after the job seeker's one-screen onboarding (the results page) and on
// the /me home until the person closes it: one sentence (current role, years, target role, city, join time), the
// skills grouped by the years the resume shows for them (a skill without dated use is shown without years: never made
// up), the target pay, and an Edit link back to the onboarding screen. Data: GET /api/me/setup/jobseeker/understood
// (backend app/setup/understood.py). Strings: src/i18n/setup.json ("und." keys, English / Telugu / Hindi).
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { translate, useLang } from '../../lib/i18n';
import { closeUnderstood, getUnderstood, startPath } from '../../lib/quickStart';
import SETUP from '../../i18n/setup.json';

export const tsFor = (lang) => (key, vars) => translate(lang, key, vars, SETUP);

/** "{n} years" / "1 year" / "less than a year"; '' when not known. */
export function yearsText(ts, n) {
  if (n == null) return '';
  return n < 1 ? ts('und.years.less') : ts('und.years', { n });
}

/** The one sentence, from the parts that are known (an unknown part is left out, never filled in). */
export function sentence(ts, c) {
  const years = yearsText(ts, c.years);
  const parts = [];
  if (c.role && years) parts.push(ts('und.with', { role: c.role, years }));
  else if (c.role) parts.push(c.role);
  else if (years) parts.push(ts('und.yearsOnly', { years }));
  const place = c.city ? ts(c.remote ? 'und.inOrRemote' : 'und.in', { city: c.city }) : c.remote ? ts('und.remote') : '';
  if (c.target) parts.push(ts('und.looking', { target: c.target }) + (place ? ` ${place}` : ''));
  else if (c.city) parts.push(place);
  else if (c.remote) parts.push(ts('und.remoteOnly'));
  if (c.notice === 'immediate') parts.push(ts('und.join.now'));
  else if (c.noticeDays) parts.push(ts('und.join.days', { n: c.noticeDays }));
  if (!parts.length) return '';
  const s = parts.join(', ');
  return `${s.charAt(0).toUpperCase()}${s.slice(1)}${/[.।]$/.test(s) ? '' : '.'}`;
}

export function payText(ts, pay) {
  if (!pay?.amount) return ts('und.pay.none');
  return pay.unit === 'lpa' ? ts('und.pay.lpa', { amount: pay.amount }) : ts('und.pay.month', { amount: Number(pay.amount).toLocaleString('en-IN') });
}

export function UnderstoodView({ c, ts, onClose }) {
  const line = sentence(ts, c);
  return (
    <section className="mcard mcard-accent stack g12 und" aria-labelledby="und-h" data-testid="understood">
      <header className="row between g8" style={{ alignItems: 'flex-start' }}>
        <span className="stack g4">
          <h2 id="und-h" className="mcard-title" style={{ margin: 0 }}>{ts('und.title')}</h2>
          <span className="xs muted">{ts('und.sub')}</span>
        </span>
        <span className="row g8">
          <Link to={startPath('jobseeker', true)} className="btn btn-outline btn-sm" data-testid="und-edit">{ts('und.edit')}</Link>
          {onClose && <button type="button" className="btn btn-ghost btn-sm" onClick={onClose} data-testid="und-close">{ts('und.close')}</button>}
        </span>
      </header>
      <p className="und-line" style={{ margin: 0, fontWeight: 600 }} data-testid="und-line">{line || ts('und.empty')}</p>
      {c.skills?.length > 0 && (
        <div className="stack g8">
          <h3 className="small" style={{ margin: 0 }}>{ts('und.skills')}</h3>
          <dl className="stack g8" style={{ margin: 0 }} data-testid="und-skills">
            {c.skills.map((g) => (
              <div key={g.years ?? 'none'} className="stack g4">
                <dt className="xs muted">{g.years == null ? ts('und.skills.unknown') : ts('und.skills.years', { years: yearsText(ts, g.years) })}</dt>
                <dd className="row g8" style={{ margin: 0, flexWrap: 'wrap' }}>{g.skills.map((s) => <span key={s} className="chip">{s}</span>)}</dd>
              </div>
            ))}
          </dl>
        </div>
      )}
      <p className="small" style={{ margin: 0 }} data-testid="und-pay"><span className="muted">{ts('und.pay')}: </span>{payText(ts, c.pay)}</p>
    </section>
  );
}

/** The card itself: loads, shows only while `show`, and closes for good on Close. */
export default function UnderstoodCard() {
  const [, lang] = useLang();
  const ts = tsFor(lang);
  const [c, setC] = useState(null);
  useEffect(() => { let dead = false; getUnderstood().then((x) => { if (!dead) setC(x); }, () => {}); return () => { dead = true; }; }, []);
  if (!c?.show) return null;
  const close = () => { setC({ ...c, show: false }); closeUnderstood().catch(() => {}); };
  return <UnderstoodView c={c} ts={ts} onClose={close} />;
}
