// Admin > Daily report > Site health: the nightly database backup (.github/workflows/backup.yml). Shows the last
// run's date, status and size from the GitHub API (app/admin/daily_report.py backup_status), and "No backup yet" in
// red when no run has ever succeeded with an archive.
import { backupWord, bytesText } from './dailyReportText';

export default function BackupTile({ gh, when }) {
  const b = gh && gh.backup;
  const last = b && b.last;
  const good = b && b.lastGood;
  let body;
  if (!gh || !gh.connected) {
    body = <><span className="dr-tile-v dr-tile-none">Not connected</span><span className="xs muted">Set GITHUB_STATUS_TOKEN on the server to show it.</span></>;
  } else if (!b || b.error) {
    body = <span className="small muted">Could not read the backup runs from GitHub.</span>;
  } else if (!good) {
    body = (
      <>
        <span className="dr-tile-v dr-backup-none" data-testid="dr-backup-none">No backup yet</span>
        {last && <span className="mchip mchip-bad dr-backup-chip">Last run {when(last.at)}: {backupWord(last)}</span>}
      </>
    );
  } else if (last && last.backedUp) {
    body = <span className="mchip mchip-ok dr-backup-chip">Backed up · {when(last.at)} · {bytesText(last.bytes)}</span>;
  } else {
    body = (
      <>
        <span className="mchip mchip-bad dr-backup-chip">Last run {when(last.at)}: {backupWord(last)}</span>
        <span className="xs muted">Last good backup {when(good.at)} · {bytesText(good.bytes)}</span>
      </>
    );
  }
  return (
    <div className="dr-tile" data-testid="dr-backup">
      <span className="dr-tile-l">Database backup</span>
      {body}
    </div>
  );
}
