// A task proof as saved: the link (opens in a new tab), the file (saved through the API, owner or shared viewer only)
// or the written answer. Used on a learning path task and in "Projects from learning paths" on the Job Profile.
import { useState } from 'react';
import { IcFile, IcLink } from './icons';
import { downloadProofFile } from '../lib/roadmapStore';
import { fileSize } from '../lib/taskProof';
import '../styles/learn2.css';

/** The saved proof: the link, the file (opens for the owner) or the start of the answer. */
export default function ProofShown({ proof, filePath, compact = false }) {
  const [err, setErr] = useState('');
  if (!proof) return null;
  if (proof.type === 'text') return <p className={`small lp-proof-answer${compact ? ' lp-proof-clamp' : ''}`}>{proof.text}</p>;
  if (proof.type === 'file') {
    const f = proof.file || {};
    const open = async () => { setErr(''); try { await downloadProofFile(filePath(f.id), f.name); } catch (e) { setErr(e.message); } };
    return (
      <span className="row g8 small lp-proof-file">
        <IcFile size={16} />
        {f.id && filePath ? <button type="button" className="btn btn-ghost btn-sm lp-proof-filebtn" onClick={open}>{f.name || 'Your file'}</button> : <span>{f.name || 'Your file'}</span>}
        {f.size ? <span className="xs muted">{fileSize(f.size)}</span> : null}
        {err && <span className="xs error" role="alert">{err}</span>}
      </span>
    );
  }
  if (!/^https:\/\//.test(proof.url || '')) return <span className="small lp-proof-link">{proof.url}</span>;
  return <a className="small lp-proof-link" href={proof.url} target="_blank" rel="noopener noreferrer nofollow ugc"><IcLink size={16} /><span>{proof.url}</span></a>;
}

