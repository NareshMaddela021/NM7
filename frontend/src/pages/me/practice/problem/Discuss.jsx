// The coding layout's Discuss tab: one simple thread per question (lib/discuss.js). Signed-in students post a question
// or reply to one; questions show newest first with their replies under them, oldest first. Any post but your own has
// a Report button. Without the discussion server (the preview build, or the server says it is not there) the tab says
// that the discussion opens soon.
import { useCallback, useEffect, useState } from 'react';
import { currentUser } from '../../../../lib/auth';
import { MAX_TEXT, discussLive, loadThread, reportPost, sendPost } from '../../../../lib/discuss';

const when = (ms) => { try { return new Date(ms).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }); } catch { return ''; } };

export const SOON_TEXT = 'Discussion opens soon. You will be able to ask about this question and help others here.';

function Box({ onSend, label, testid, small = false, onCancel }) {
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const send = async (e) => {
    e.preventDefault();
    const t = text.trim();
    if (!t || busy) return;
    setBusy(true); setErr('');
    try { await onSend(t); setText(''); } catch (x) { setErr(x?.message || 'It was not posted. Please try again.'); }
    setBusy(false);
  };
  return (
    <form className={`cl-dbox ${small ? 'cl-dbox-sm' : ''}`} onSubmit={send} data-testid={testid}>
      <textarea className="input" rows={small ? 2 : 3} maxLength={MAX_TEXT} value={text} onChange={(e) => setText(e.target.value)} placeholder={label} aria-label={label} />
      {err && <p className="px-note bad" role="alert">{err}</p>}
      <div className="row g8">
        <button type="submit" className="btn btn-ink btn-sm" disabled={busy || !text.trim()}>{busy ? 'Posting...' : small ? 'Reply' : 'Post'}</button>
        {onCancel && <button type="button" className="btn btn-outline btn-sm" onClick={onCancel}>Cancel</button>}
      </div>
    </form>
  );
}

function Post({ p, onReport }) {
  return (
    <div className="cl-dpost" data-testid={`cl-dpost-${p.id}`}>
      <div className="cl-dmeta"><b>{p.name || 'Student'}</b><span className="muted small">{when(p.at)}</span></div>
      <p className="cl-dtext">{p.text}</p>
      {!p.mine && (p.reported
        ? <span className="muted small" data-testid={`cl-dreported-${p.id}`}>Reported. Thank you.</span>
        : <button type="button" className="cl-link small" onClick={() => onReport(p.id)} data-testid={`cl-dreport-${p.id}`}>Report</button>)}
    </div>
  );
}

/** qid: the thread's id (lib/discuss threadId). */
export default function Discuss({ qid }) {
  const signedIn = !!currentUser();
  const [posts, setPosts] = useState(null); // null: loading; 'soon': no server
  const [replyTo, setReplyTo] = useState(null);
  const load = useCallback(() => {
    if (!discussLive()) { setPosts('soon'); return () => {}; }
    let on = true;
    loadThread(qid).then((r) => on && setPosts(r?.posts || []), (e) => on && setPosts(e?.status === 404 || e?.status === 0 ? 'soon' : 'error'));
    return () => { on = false; };
  }, [qid]);
  useEffect(() => load(), [load]);
  if (posts === 'soon') return <p className="muted" data-testid="cl-discuss-soon">{SOON_TEXT}</p>;
  if (!signedIn) return <p className="muted" data-testid="cl-discuss-signin">Sign in to read and join the discussion.</p>;
  if (posts === null) return <p className="muted" role="status">Loading the discussion...</p>;
  if (posts === 'error') return <p className="px-note bad" role="alert" data-testid="cl-discuss-error">The discussion did not load. <button type="button" className="cl-link" onClick={load}>Try again</button></p>;
  const add = async (text, parent = null) => {
    const r = await sendPost(qid, text, parent);
    const post = { ...r.post, replies: [] };
    setPosts((list) => (parent ? list.map((x) => (x.id === parent ? { ...x, replies: [...(x.replies || []), post] } : x)) : [post, ...list]));
    setReplyTo(null);
  };
  const report = async (id) => {
    if (!window.confirm('Report this post to the Nm7 team?')) return;
    try { await reportPost(id); } catch { return; }
    const mark = (x) => (x.id === id ? { ...x, reported: true } : x);
    setPosts((list) => list.map((x) => ({ ...mark(x), replies: (x.replies || []).map(mark) })));
  };
  return (
    <div className="stack g12" data-testid="cl-discuss">
      <Box onSend={(t) => add(t)} label="Ask a question or share a tip (no full answers, please)" testid="cl-dnew" />
      {!posts.length && <p className="muted" data-testid="cl-discuss-empty">No posts yet. Be the first to ask.</p>}
      <ul className="cl-dlist">
        {posts.map((p) => (
          <li key={p.id} className="cl-dthread">
            <Post p={p} onReport={report} />
            {(p.replies || []).length > 0 && <ul className="cl-dreplies">{p.replies.map((r) => <li key={r.id}><Post p={r} onReport={report} /></li>)}</ul>}
            {replyTo === p.id
              ? <Box small onSend={(t) => add(t, p.id)} label="Write a reply" testid={`cl-dreplybox-${p.id}`} onCancel={() => setReplyTo(null)} />
              : <button type="button" className="cl-link small" onClick={() => setReplyTo(p.id)} data-testid={`cl-dreply-${p.id}`}>Reply</button>}
          </li>
        ))}
      </ul>
    </div>
  );
}
