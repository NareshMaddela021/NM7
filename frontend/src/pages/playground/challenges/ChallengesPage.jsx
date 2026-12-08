// Code playground STEP C: the daily coding challenge by role, /playground/challenges (?problem=<id> opens a practice
// problem instead). Pick a role (the skill-check roles that code); today's problem is the same for everyone with that
// role (backend app/playground/daily_challenges.py). "Run samples" runs the visible samples here in the browser; "Submit"
// checks the code against the hidden tests on the server's sandbox and keeps the streak. The AI tutor gives a hint
// (never the answer) or explains an error. Its own lazy chunk.
import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useLang } from '../../../lib/i18n';
import { LIVE, useAuth } from '../../../lib/auth';
import { runWorker } from '../../../lib/playground/run';
import { ENGINES, PYODIDE_BASE } from '../../../lib/playground/engines';
import { jsTests, pyTests, readResults } from '../../../lib/playground/project/testrun';
import * as api from '../../../lib/playground/project/api';
import PG from '../../../i18n/playground.json';
import CodeEditor from '../CodeEditor';
import ModeNav, { learnT } from '../ModeNav';
import TutorPanel from '../tutor/TutorPanel';
import '../../../styles/playground.css';
import '../../../styles/playground-learn.css';
import { PgHeader, PgMain } from '../PgChrome';
import { usePgPath } from '../pgBase';

const ROLE_KEY = 'nm7-playground-role';
const FILE = { python: 'main.py', javascript: 'main.js' };
const readRole = () => { try { return localStorage.getItem(ROLE_KEY) || ''; } catch { return ''; } };
const writeRole = (r) => { try { localStorage.setItem(ROLE_KEY, r); } catch { /* private mode */ } };
let sucrase;
const commonJs = () => (sucrase ||= import('sucrase').then(({ transform }) => (code) => transform(code, { transforms: ['imports'], disableESTransforms: true }).code));

export default function ChallengesPage() {
  const pg = usePgPath();
  const [t0, lang] = useLang();
  const t = useMemo(() => learnT(lang, PG), [lang]);
  const [search] = useSearchParams();
  const practice = search.get('problem');
  const { user } = useAuth();
  const canCheck = LIVE && !!user;
  const [role, setRole] = useState(readRole);
  const [data, setData] = useState(null); // { date, role, roles, problem }
  const [list, setList] = useState(null);
  const [language, setLanguage] = useState('python');
  const [code, setCode] = useState('');
  const [docKey, setDocKey] = useState(0);
  const [results, setResults] = useState(null);
  const [error, setError] = useState('');
  const [running, setRunning] = useState(false);
  const [hidden, setHidden] = useState(null);
  const [streak, setStreak] = useState(null);
  const [failed, setFailed] = useState(false);
  const shown = useRef('');
  const problem = data?.problem;

  useEffect(() => {
    let off = false;
    setFailed(false);
    const load = practice ? api.problem(practice, lang).then((p) => ({ problem: p })) : api.todayChallenge(role, lang);
    load.then((d) => {
      if (off) return;
      if (shown.current !== d.problem.id) { // a new problem: its starter code
        shown.current = d.problem.id;
        setCode(d.problem.starters[language] || ''); setDocKey((k) => k + 1); setResults(null); setHidden(null); setError('');
      }
      setData((was) => ({ ...(practice ? {} : was), ...d }));
      if (d.role && d.role !== role) setRole(d.role);
    }, () => { if (!off) setFailed(true); });
    return () => { off = true; };
  }, [role, lang, practice]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { if (canCheck && !practice) api.myStreak().then(setStreak, () => {}); }, [canCheck, practice]);
  useEffect(() => { api.problems(lang).then(setList, () => {}); }, [lang]);

  const pickRole = (r) => { writeRole(r); setRole(r); };
  const pickLanguage = (l) => {
    if (code !== (problem?.starters[language] || '') && !window.confirm(t('pgl.ch.switch'))) return;
    setLanguage(l); setCode(problem?.starters[l] || ''); setDocKey((k) => k + 1); setResults(null); setHidden(null); setError('');
  };

  const runSamples = async () => {
    if (!problem || running) return;
    setRunning(true); setResults(null); setError('');
    const files = [{ path: FILE[language], text: code }];
    const tests = problem.samples.map((s) => ({ name: s.name, stdin: s.stdin, expected: s.expected }));
    try {
      const prog = language === 'python' ? pyTests(files, tests) : jsTests(files, tests, await commonJs());
      const eng = ENGINES[language];
      const lines = [];
      const r = await runWorker(eng.make, { code: prog, stdin: '', base: PYODIDE_BASE }, { timeoutMs: eng.timeoutMs, loadTimeoutMs: eng.loadTimeoutMs, onOut: (m) => lines.push(m) }).done;
      const res = readResults(lines, tests);
      setResults(res);
      const err = res.find((x) => x.error)?.error || (r.status !== 'ok' ? r.error || r.status : '');
      setError(err || '');
    } catch (e) {
      setError(String(e?.message || e));
    } finally {
      setRunning(false);
    }
  };

  const submit = async () => {
    if (!problem || running || !canCheck) return;
    setRunning(true); setHidden(null);
    try {
      const r = practice ? await api.checkHidden({ problem: problem.id, language, source: code }) : await api.checkChallenge({ role, language, source: code });
      setHidden(r);
      if (!practice) setStreak({ streak: r.streak, solvedToday: r.solvedToday, days: r.days });
    } catch (e) {
      setHidden({ error: e?.message || t('pgl.tests.checkFailed') });
    } finally {
      setRunning(false);
    }
  };

  const files = useMemo(() => [{ name: FILE[language], text: code }], [docKey, language]); // eslint-disable-line react-hooks/exhaustive-deps
  const passed = results?.filter((r) => r.passed).length ?? 0;

  return (
    <>
      <PgHeader t0={t0} lang={lang} />
      <PgMain id="main" className="pg-page" data-testid="playground-challenges">
        <div className="pg-shell">
          <div className="pg-top row g12">
            <div className="stack g4 pg-head">
              <h1 className="pg-title">{practice ? t('pgl.ch.practiceTitle') : t('pgl.ch.title')}</h1>
              <p className="muted xs pg-intro">{practice ? t('pgl.ch.practiceIntro') : t('pgl.ch.intro')}</p>
              <ModeNav lang={lang} />
            </div>
            {!practice && data?.roles && (
              <label className="pg-field">
                <span className="xs muted">{t('pgl.ch.role')}</span>
                <select className="input pg-select" value={role || data.role} onChange={(e) => pickRole(e.target.value)} data-testid="pgl-ch-role">
                  {data.roles.map((r) => <option key={r.slug} value={r.slug}>{r.role}</option>)}
                </select>
              </label>
            )}
            <label className="pg-field">
              <span className="xs muted">{t('pg.language')}</span>
              <select className="input pg-select" value={language} onChange={(e) => pickLanguage(e.target.value)}>
                <option value="python">Python</option>
                <option value="javascript">JavaScript</option>
              </select>
            </label>
          </div>
          {failed && <p className="error" role="alert">{t('pgl.ch.failed')}</p>}
          {streak && !practice && (
            <p className="xs" data-testid="pgl-ch-streak">
              <strong>{t('pgl.ch.streak', { n: streak.streak })}</strong> {streak.solvedToday ? t('pgl.ch.doneToday') : t('pgl.ch.notYet')}
            </p>
          )}

          {problem && (
            <div className="pg-body">
              <div className="stack g8">
                <section className="pg-pane stack g4" aria-label={problem.title} data-testid="pgl-ch-problem">
                  <h2 className="pg-pane-title">{problem.title} <span className="xs muted">· {t(`pgl.ch.level.${problem.level}`)}{data?.date && !practice ? ` · ${data.date}` : ''}</span></h2>
                  <p className="pgl-ch-text">{problem.text}</p>
                  {problem.samples.map((s) => (
                    <div key={s.name} className="pgl-test-io xs">
                      <div><span className="muted">{s.name} · {t('pgl.tests.input')}</span><pre>{s.stdin || ' '}</pre></div>
                      <div><span className="muted">{t('pgl.tests.expected')}</span><pre>{s.expected || ' '}</pre></div>
                    </div>
                  ))}
                  <p className="xs muted">{t('pgl.tests.hiddenCount', { n: problem.hiddenCount })}</p>
                </section>
                <CodeEditor files={files} active={FILE[language]} onChange={(_, x) => setCode(x)} dark={false} fontSize={14} readOnly={false}
                  docKey={docKey} label={problem.title} loadingText={t('pg.loadingEditor')} failedText={t('pg.editorFailed')} />
              </div>
              <div className="pg-side stack g8">
                <div className="row g8">
                  <button type="button" className="btn btn-outline" onClick={runSamples} disabled={running} data-testid="pgl-ch-run">{t('pgl.ch.runSamples')}</button>
                  {canCheck
                    ? <button type="button" className="btn btn-ink" onClick={submit} disabled={running} data-testid="pgl-ch-submit">{t('pgl.ch.submit')}</button>
                    : LIVE && <Link className="btn btn-outline" to={`/login?next=${encodeURIComponent('/playground/challenges')}`}>{t('pgl.ch.signIn')}</Link>}
                </div>
                {running && <p className="xs muted" role="status">{t('pg.running')}</p>}
                {results && (
                  <div role="status" className="stack g4">
                    <p className="xs"><strong>{t('pgl.tests.summary', { passed, n: results.length })}</strong></p>
                    <ul className="pgl-results">{results.map((r) => (
                      <li key={r.name} className={`pgl-result ${r.passed ? 'ok' : 'bad'}`}><strong>{r.passed ? t('pgl.tests.pass') : t('pgl.tests.fail')}</strong> {r.name}
                        {!r.passed && !r.error && <div className="xs pgl-diff"><span className="muted">{t('pgl.tests.got')}</span><pre>{r.got || ' '}</pre></div>}
                      </li>
                    ))}</ul>
                  </div>
                )}
                {error && <pre className="pg-out pg-err" data-testid="pg-err">{error}</pre>}
                {hidden && (
                  <p className={`xs ${hidden.error ? 'error' : ''}`} role="status" data-testid="pgl-ch-result">
                    {hidden.error || (hidden.score === 100 ? t('pgl.ch.solved') : t('pgl.tests.hiddenScore', { passed: hidden.passed, n: hidden.total, score: hidden.score, best: hidden.best }))}
                  </p>
                )}
                <TutorPanel language={language} code={code} error={error} problem={problem.id} lang={lang} t={t} />
              </div>
            </div>
          )}

          {list && (
            <section className="card-sm stack g8 pg-panel" aria-label={t('pgl.ch.all')}>
              <h2 className="pg-pane-title">{t('pgl.ch.all')}</h2>
              <ul className="row g8 pgl-ch-list">
                {list.map((p) => <li key={p.id}><Link to={pg(`/challenges?problem=${encodeURIComponent(p.id)}`)}>{p.title}</Link> <span className="xs muted">{t(`pgl.ch.level.${p.level}`)}</span></li>)}
              </ul>
              {practice && <Link className="xs" to={pg('/challenges')}>{t('pgl.ch.backToday')}</Link>}
            </section>
          )}
          <p className="xs muted pg-foot">{t('pgl.ch.privacy')} <Link to="/privacy#playground">{t('pg.privacyLink')}</Link></p>
        </div>
      </PgMain>
    </>
  );
}
