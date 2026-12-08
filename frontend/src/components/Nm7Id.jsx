// The permanent nm7 ID (NM7-YY-NNNNNN) with a Copy button. Shown to the person on Profile & settings, the Job
// Profile, certificates and support, and at the top of the admin user page. It is never a sign-in name and no
// public page looks anyone up by it.
import { useState } from 'react';
import { useAuth } from '../lib/auth';
import { IcCheck, IcCopy } from './icons';

/** id: the ID to show (default: the signed-in person's). label: the words before it. Renders nothing without an ID. */
export default function Nm7Id({ id, label = 'Your nm7 ID', compact = false, className = '' }) {
  const { user } = useAuth() || {};
  const value = id === undefined ? user?.nm7Id : id;
  const [copied, setCopied] = useState(false);
  if (!value) return null;
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch { setCopied(false); }
  };
  return (
    <span className={`nm7id row g8 ${className}`.trim()} data-testid="nm7-id" style={{ alignItems: 'center', flexWrap: 'wrap' }}>
      {label && <span className={compact ? 'xs muted' : 'small muted'}>{label}</span>}
      <code className="mono small" style={{ userSelect: 'all' }}>{value}</code>
      <button type="button" className="btn btn-ghost" style={{ minHeight: 32, padding: '0 8px' }} onClick={copy} aria-label={`Copy ${value}`}>
        <span aria-hidden="true">{copied ? <IcCheck /> : <IcCopy />}</span>
        <span className="xs">{copied ? 'Copied' : 'Copy'}</span>
      </button>
      <span className="sr-only" role="status" aria-live="polite">{copied ? 'Copied' : ''}</span>
    </span>
  );
}
