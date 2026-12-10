// Campus hiring drives on Home (PR H): drives my college runs that match my batch, department and readiness. Opt in
// per drive, with plain words on what the company will see; withdraw at any time (the company stops seeing me at
// once). Nothing shows when there is no drive for me. The server decides who is eligible.
import { useEffect, useState } from 'react';
import { useToast } from '../../components/ui';
import { IcBriefcase, IcCalendar, IcPin, IcShield } from '../../components/icons';
import { http } from '../../services/http';
import { driveDay, ht } from '../org/hiringDriveStrings';
import { Chip, MeCard } from './kit';
import '../../styles/hiring-drives.css';

/** One drive (pure). onOptIn / onWithdraw: callbacks. */
export function DriveItem({ t, d, sees, busy, onOptIn, onWithdraw }) {
  return (
    <li className="hd-me-item" data-testid="hd-me-drive">
      <div className="hd-card-head">
        <span className="hd-card-title"><strong>{d.company}</strong><span className="small muted">{d.role} · {d.college}</span></span>
        {d.optedIn && <Chip tone={d.shared ? 'ok' : 'info'}>{d.shared ? (d.stageName || t('hd.me.optedIn')) : t('hd.me.optedIn')}</Chip>}
      </div>
      <ul className="hd-facts">
        {d.salary && <li><span>{t('hd.post.salary')}</span> {d.salary}</li>}
        {d.city && <li><IcPin size={14} /> {d.city}</li>}
        {d.driveDate && <li><IcCalendar size={14} /> {driveDay(d.driveDate)}</li>}
      </ul>
      {d.about && <p className="small">{d.about}</p>}
      {d.rounds.length > 0 && <ul className="hd-rounds">{d.rounds.map((r, i) => <li key={i}>{t('hd.me.round', { name: r.name, date: driveDay(r.date) })}{r.time ? ` · ${r.time}` : ''}{r.place ? ` · ${r.place}` : ''}</li>)}</ul>}
      {d.optedIn ? (
        <div className="stack g6">
          <p className="xs muted">{d.shared ? t('hd.me.shared', { company: d.company }) : t('hd.me.waitShare')}</p>
          <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start' }} disabled={busy} onClick={() => onWithdraw(d)} data-testid="hd-me-withdraw">{t('hd.me.withdraw')}</button>
        </div>
      ) : d.eligible ? (
        <div className="stack g6">
          <p className="xs muted hd-sees"><IcShield size={14} /> {sees}</p>
          <button type="button" className="btn btn-signal" style={{ alignSelf: 'flex-start' }} disabled={busy} onClick={() => onOptIn(d)} data-testid="hd-me-optin">{t('hd.me.optIn')}</button>
        </div>
      ) : <p className="xs muted">{t('hd.me.notEligible')}</p>}
    </li>
  );
}

/** The card (pure): nothing when there are no drives. */
export function HiringDrivesView({ t, data, busy, onOptIn, onWithdraw }) {
  if (!data?.drives?.length) return null;
  return (
    <MeCard title={t('hd.me.title')} sub={t('hd.me.sub')} icon={<IcBriefcase />} testid="hd-me">
      <ul className="hd-me-list">
        {data.drives.map((d) => <DriveItem key={d.id} t={t} d={d} sees={data.companySees} busy={busy} onOptIn={onOptIn} onWithdraw={onWithdraw} />)}
      </ul>
    </MeCard>
  );
}

export default function HiringDrivesCard() {
  const t = ht();
  const toast = useToast();
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { let off = false; http('/api/me/hiring-drives').then((d) => !off && setData(d), () => {}); return () => { off = true; }; }, []);
  const act = async (d, what) => {
    setBusy(true);
    try {
      const one = await http(`/api/me/hiring-drives/${encodeURIComponent(d.id)}/${what}`, { method: 'POST' });
      setData((x) => ({ ...x, drives: x.drives.map((y) => (y.id === d.id ? one : y)) }));
      toast(what === 'opt-in' ? t('hd.me.ok') : t('hd.me.withdrawn'));
    } catch (e) { toast(e.message); } finally { setBusy(false); }
  };
  return <HiringDrivesView t={t} data={data} busy={busy} onOptIn={(d) => act(d, 'opt-in')} onWithdraw={(d) => act(d, 'withdraw')} />;
}
