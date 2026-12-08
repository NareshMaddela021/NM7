// Placement aptitude: my answers per question (solved = right at least once) and my timed tests, saved to the account
// (/api/me/aptitude, like coding practice); the preview build (no API) keeps them in this browser.
import { useCallback, useEffect, useState } from 'react';
import { LIVE, http } from '../../services/http';
import { topicOfId } from './index';

const KEY = 'nm7-aptitude-v1';
const KEEP_TESTS = 100;
const local = {
  get: () => { try { const v = JSON.parse(localStorage.getItem(KEY) || '{}'); return v && typeof v === 'object' ? v : {}; } catch { return {}; } },
  set: (v) => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch { /* private mode: not kept */ } },
};

const summary = (t) => ({ id: t.id, kind: t.kind, topic: t.topic || null, total: t.total, right: t.right, wrong: t.wrong, skipped: t.skipped, usedSeconds: t.usedSeconds, limitSeconds: t.limitSeconds, at: t.at });

function localMine() {
  const l = local.get();
  const topics = {};
  for (const [qid, a] of Object.entries(l.answers || {})) {
    const t = topicOfId(qid);
    const row = topics[t] || (topics[t] = { solved: 0, tried: 0 });
    row.tried += 1;
    if (a.solved) row.solved += 1;
  }
  return { topics, tests: (l.tests || []).map(summary).reverse() };
}

/** { loading, topics: { topic: { solved, tried } }, tests: [newest first], error } */
export function useAptitude() {
  const [state, setState] = useState({ loading: true, topics: {}, tests: [], error: '' });
  useEffect(() => {
    if (!LIVE) { setState({ loading: false, error: '', ...localMine() }); return undefined; }
    let on = true;
    http('/api/me/aptitude').then((r) => on && setState({ loading: false, error: '', topics: r.topics || {}, tests: r.tests || [] }),
      (e) => on && setState((s) => ({ ...s, loading: false, error: e.message })));
    return () => { on = false; };
  }, []);
  return state;
}

/** One answer: the last choice, right or not, solved (right at least once), tries, time and hints of the last try. */
function nextAnswer(was, body) {
  return {
    choice: body.choice,
    right: !!body.right,
    solved: !!(was?.solved || body.right),
    tries: (was?.tries || 0) + 1,
    seconds: body.seconds || 0,
    hints: body.hints || 0,
    at: Date.now(),
  };
}

/** One topic's answers: { answers: { qid: answer }, record(qid, { choice, right, seconds, hints }), error, share }.
 *  `share` is the latest right answer's share block from the server ({ qid, panel, note, firstSolve, streak, points };
 *  components/PracticeShare.jsx), live only. */
export function useTopicAnswers(topic) {
  const [answers, setAnswers] = useState({});
  const [error, setError] = useState('');
  const [share, setShare] = useState(null);
  useEffect(() => {
    setAnswers({}); setError('');
    if (!topic) return undefined;
    if (!LIVE) {
      const all = local.get().answers || {};
      setAnswers(Object.fromEntries(Object.entries(all).filter(([qid]) => topicOfId(qid) === topic)));
      return undefined;
    }
    let on = true;
    http(`/api/me/aptitude/topics/${topic}`).then((r) => on && setAnswers(r.answers || {}), (e) => on && setError(e.message));
    return () => { on = false; };
  }, [topic]);
  const record = useCallback(async (qid, body) => {
    setAnswers((a) => ({ ...a, [qid]: nextAnswer(a[qid], body) }));
    if (!LIVE) {
      const l = local.get();
      local.set({ ...l, answers: { ...(l.answers || {}), [qid]: nextAnswer((l.answers || {})[qid], body) } });
      return;
    }
    setShare(null); // never a stale Share button while the server answers
    try {
      const { share: sh, ...saved } = await http(`/api/me/aptitude/answers/${qid}`, { method: 'PUT', body });
      setAnswers((a) => ({ ...a, [qid]: saved })); setError('');
      if (sh) setShare({ ...sh, qid });
    } catch (e) { setError(e.message); }
  }, []);
  return { answers, record, error, share };
}

/** Saves a finished test: { kind, topic, limitSeconds, usedSeconds, items: [{ qid, choice, right, seconds, flagged }] }. */
export async function saveTest(body) {
  if (LIVE) return http('/api/me/aptitude/tests', { method: 'POST', body });
  const l = local.get();
  const right = body.items.filter((x) => x.right).length;
  const skipped = body.items.filter((x) => x.choice === null || x.choice === undefined).length;
  const t = { ...body, id: `local-${Date.now()}`, total: body.items.length, right, skipped, wrong: body.items.length - right - skipped, at: Date.now() };
  local.set({ ...l, tests: [...(l.tests || []), t].slice(-KEEP_TESTS) });
  return t;
}

/** One saved test with its items, or null. */
export async function loadTest(id) {
  if (LIVE) return http(`/api/me/aptitude/tests/${encodeURIComponent(id)}`);
  return (local.get().tests || []).find((t) => t.id === id) || null;
}
