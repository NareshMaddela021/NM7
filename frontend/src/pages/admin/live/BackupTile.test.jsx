// Admin > Daily report > Site health: the database backup line (date, status, size) and the red "No backup yet".
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import BackupTile from './BackupTile';
import { backupWord, bytesText } from './dailyReportText';

const when = (v) => (v ? `at ${v}` : '-');
const run = (over = {}) => ({ at: '9 Dec', conclusion: 'success', url: '', bytes: 5242880, backedUp: true, ...over });
const html = (gh) => renderToStaticMarkup(<BackupTile gh={gh} when={when} />);

describe('BackupTile', () => {
  it('shows the date, status and size of a good backup', () => {
    const h = html({ connected: true, runs: [], backup: { last: run(), lastGood: run(), error: false } });
    expect(h).toContain('Database backup');
    expect(h).toContain('Backed up · at 9 Dec · 5.0 MB');
    expect(h).toContain('mchip-ok');
    expect(h).not.toContain('No backup yet');
  });

  it('shows "No backup yet" in red when no run ever backed up', () => {
    const failed = run({ conclusion: 'failure', bytes: null, backedUp: false });
    const h = html({ connected: true, runs: [], backup: { last: failed, lastGood: null, error: false } });
    expect(h).toContain('class="dr-tile-v dr-backup-none"');
    expect(h).toContain('No backup yet');
    expect(h).toContain('Last run at 9 Dec: failed');
    const none = html({ connected: true, runs: [], backup: { last: null, lastGood: null, error: false } });
    expect(none).toContain('dr-backup-none');
    expect(none).not.toContain('Last run');
  });

  it('flags a failed last run but keeps the last good backup', () => {
    const last = run({ at: '9 Dec', conclusion: 'failure', bytes: null, backedUp: false });
    const h = html({ connected: true, runs: [], backup: { last, lastGood: run({ at: '8 Dec', bytes: 307200 }), error: false } });
    expect(h).toContain('mchip-bad');
    expect(h).toContain('Last good backup at 8 Dec · 300.0 KB');
    expect(h).not.toContain('No backup yet');
  });

  it('says "Not connected" without the token, and when GitHub did not answer', () => {
    expect(html({ connected: false, runs: [] })).toContain('Not connected');
    expect(html(undefined)).toContain('Not connected');
    expect(html({ connected: true, runs: [], backup: { last: null, lastGood: null, error: true } })).toContain('Could not read the backup runs');
  });

  it('words sizes and run statuses', () => {
    expect(bytesText(null)).toBe('—');
    expect(bytesText(512)).toBe('512 B');
    expect(bytesText(102400)).toBe('100.0 KB');
    expect(bytesText(3 * 1024 ** 3)).toBe('3.0 GB');
    expect(backupWord(run({ backedUp: false, bytes: null }))).toBe('skipped, no archive');
    expect(backupWord(run({ conclusion: 'in_progress', backedUp: false }))).toBe('in progress');
    expect(backupWord(null)).toBe('no runs');
  });
});
