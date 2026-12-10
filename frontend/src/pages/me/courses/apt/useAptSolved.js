// nm7 Courses, Aptitude visually: which of a lesson's 3 Practise questions I have answered right. They are Placement
// aptitude questions, so the answers are the ones Placement aptitude practice saves (GET /api/me/aptitude/topics/<topic>,
// backend app/seek/aptitude.py); the preview build reads this browser's copy (lib/aptitude/store.js). The server checks
// the same records before it marks the lesson done (app/lessons/router.py).
import { useEffect, useState } from 'react';
import { LIVE, http } from '../../../../services/http';

const KEY = 'nm7-aptitude-v1';
const localAnswers = () => { try { return JSON.parse(localStorage.getItem(KEY) || '{}').answers || {}; } catch { return {}; } };

/** The solved ids among `ids` ([] while loading, or for null). */
export default function useAptSolved(ids) {
  const [solved, setSolved] = useState([]);
  const key = (ids || []).join(',');
  useEffect(() => {
    const list = key ? key.split(',') : [];
    if (!list.length) { setSolved([]); return undefined; }
    if (!LIVE) {
      const a = localAnswers();
      setSolved(list.filter((id) => a[id]?.solved));
      return undefined;
    }
    let on = true;
    import('../../../../lib/aptitude') // Placement aptitude's question bank loads only when answers are read
      .then(({ topicOfId }) => [...new Set(list.map(topicOfId).filter(Boolean))], () => [])
      .then((topics) => Promise.all(topics.map((tp) => http(`/api/me/aptitude/topics/${tp}`).then((r) => r.answers || {}, () => ({})))))
      .then((all) => {
        const a = Object.assign({}, ...all);
        if (on) setSolved(list.filter((id) => a[id]?.solved));
      });
    return () => { on = false; };
  }, [key]);
  return solved;
}
