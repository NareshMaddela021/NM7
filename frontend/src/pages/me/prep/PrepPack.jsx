// One company prep pack (/me/prep/:id): my progress, "Take the full mock test" and five tabs (?tab=):
//  - Test pattern: section, questions, time, topics (each opens its nm7 aptitude topic), a Practise button per section
//    to the matching nm7 practice, the rounds after the test and "Pattern checked by the nm7 team in <month>".
//  - 4-week plan: Basics, Speed, Full practice, Final; every task opens an nm7 page; done is worked out by the server
//    from existing practice (last 28 days) and this pack's own mocks.
//  - Mock tests: 2 full mocks with the pattern's sections and timing and one test per section, run by the mock
//    company test engine with nm7's own questions (mock 2 leaves out mock 1's questions).
//  - Interview questions: technical, SQL and HR with nm7's model answers.
//  - Checklist: my own ticks (careers portal, documents, device, rules; nm7 never touches company accounts) and two
//    items nm7 works out (ATS 70+, 2 full mocks).
// Letter badge only, no logos; the not-affiliated note. Learning never links to outside practice sites.
import { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom';
import { Bar, Skel } from '../kit';
import { IcArrowLeft, IcArrowRight, IcCheckCircle, IcClock, IcInfo, IcPlay } from '../../../components/icons';
import { useLang } from '../../../lib/i18n';
import { PREP_TABS, getPack, minutesText, prepAvailable, tabOf, tickItem } from '../../../lib/prep';
import { startAttempt } from '../../../lib/mock/api';
import { Letter } from './PrepHome';
import { pt } from './prepStrings';
import '../../../styles/prep.css';

export function PatternTab({ d, t }) {
  return (
    <div className="stack g12" data-testid="pp-pattern">
      <p className="small pp-checked-line" data-testid="pp-checked-line"><IcInfo size={16} />{d.checkedLine}</p>
      <div className="pp-wrap" role="region" aria-label={t('pp.tab.pattern')} tabIndex={0}>
        {/* Below 640px each row is a stacked card (prep.css); the explicit roles keep the table semantics for screen
            readers that drop them once a table is no longer display: table, and data-label names each value. */}
        <table className="pp-table" role="table">
          <thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader">{t('pp.col.section')}</th><th scope="col" role="columnheader">{t('pp.col.questions')}</th><th scope="col" role="columnheader">{t('pp.col.time')}</th><th scope="col" role="columnheader">{t('pp.col.topics')}</th><th scope="col" role="columnheader"><span className="sr-only">{t('pp.practise')}</span></th></tr></thead>
          <tbody role="rowgroup">
            {d.pattern.map((s) => (
              <tr key={s.id} role="row" data-testid={`pp-sec-${s.id}`}>
                <th scope="row" role="rowheader" className="pp-sec-name" data-label={t('pp.col.section')}>{s.name}{!s.inMock && <span className="xs muted pp-sub">{t('pp.notInMock')}</span>}{s.hardOnly && <span className="xs muted pp-sub">{t('pp.hardOnly')}</span>}</th>
                <td role="cell" className="pp-q-n" data-label={t('pp.col.questions')}>{s.questions}{s.sql > 0 && s.sql < s.questions && <span className="xs muted pp-sub">{t('pp.sqlPart', { n: s.sql })}</span>}</td>
                <td role="cell" className="pp-time" data-label={t('pp.col.time')}>{t('pp.minutes', { n: s.minutes })}</td>
                <td role="cell" className="pp-topics-cell" data-label={t('pp.col.topics')}>
                  <span className="pp-topics">
                    {s.topics.map((x) => (x.link ? <Link key={x.id} className="pp-topic" to={x.link}>{x.name}</Link> : <span key={x.id} className="pp-topic pp-topic-plain">{x.name}</span>))}
                  </span>
                </td>
                <td role="cell" className="pp-act" data-label={t('pp.practise')}>
                  {s.practice && <Link className="btn btn-outline btn-sm" to={s.practice} data-testid={`pp-practise-${s.id}`}>{t('pp.practise')}</Link>}
                  {s.sqlPractice && <Link className="btn btn-outline btn-sm" to={s.sqlPractice}>{t('pp.practiseSql')}</Link>}
                </td>
              </tr>
            ))}
          </tbody>
          <tfoot role="rowgroup"><tr role="row"><th scope="row" role="rowheader" className="pp-sec-name" data-label={t('pp.col.section')}>{t('pp.total')}</th><td role="cell" className="pp-q-n" data-label={t('pp.col.questions')}>{d.pattern.filter((s) => s.inMock).reduce((n, s) => n + s.questions, 0)}</td><td role="cell" className="pp-time" data-label={t('pp.col.time')} data-testid="pp-total">{minutesText(d.totalMinutes)}</td><td role="cell" className="pp-foot-empty" colSpan={2} /></tr></tfoot>
        </table>
      </div>
      {d.notes.map((n) => <p key={n} className="small muted">{n}</p>)}
      {d.rounds.length > 0 && (
        <section className="stack g4" aria-label={t('pp.rounds')}>
          <strong className="small">{t('pp.rounds')}</strong>
          <ol className="pp-rounds" data-testid="pp-rounds">{d.rounds.map((r) => <li key={r} className="small">{r}</li>)}</ol>
        </section>
      )}
      {d.notInMock.length > 0 && <p className="xs muted">{t('pp.notRun', { list: d.notInMock.join(', ') })}</p>}
    </div>
  );
}

export function PlanTab({ d, t }) {
  return (
    <div className="stack g12" data-testid="pp-plan">
      <p className="small muted">{t('pp.planSub')}</p>
      <ol className="pp-weeks">
        {d.plan.map((w, i) => (
          <li key={w.key} className="pp-week" data-testid={`pp-week-${w.key}`}>
            <span className="row between g8"><strong>{`${i + 1}. ${w.title}`}</strong><span className="xs muted">{w.tasks.filter((x) => x.done).length}/{w.tasks.length}</span></span>
            <ul className="pp-tasks">
              {w.tasks.map((x) => (
                <li key={x.id} data-done={x.done || undefined} data-testid={`pp-task-${x.id}`}>
                  <span className="pp-tick" aria-hidden="true">{x.done ? <IcCheckCircle size={18} /> : <span className="pp-dot" />}</span>
                  <Link to={x.link} className="pp-task-t">{x.title}</Link>
                  <span className="xs muted pp-task-m">{t('pp.minutes', { n: x.minutes })} · {x.done ? t('pp.done') : t('pp.todo')}</span>
                </li>
              ))}
            </ul>
          </li>
        ))}
      </ol>
    </div>
  );
}

export function MocksTab({ d, t, onStart, busy }) {
  const m = d.mocks;
  const running = m.running;
  return (
    <div className="stack g16" data-testid="pp-mocks">
      <p className="small muted">{t('pp.mocksSub')}</p>
      {!prepAvailable() && <p className="small muted">{t('pp.mockPreview')}</p>}
      <ul className="pp-mock-list">
        {m.full.map((f) => {
          const locked = f.n > 1 && !m.full[f.n - 2].done;
          return (
            <li key={f.n} className="mcard pp-mock" data-testid={`pp-mock-${f.n}`}>
              <span className="stack g2"><strong>{t('pp.mockN', { n: f.n })}</strong><span className="xs muted row g4"><IcClock size={14} />{minutesText(m.minutes)}</span></span>
              {f.attempt ? (
                <span className="row g8 wrap">
                  <Link className="small" to={`/me/practice/mock/report/${encodeURIComponent(f.attempt.id)}`}>{t('pp.report')}{f.attempt.pct != null ? ` · ${t('pp.score', { pct: f.attempt.pct })}` : ''}</Link>
                  {f.n === m.full.length && <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={() => onStart(m.testId, true)}>{t('pp.retake')}</button>}
                </span>
              ) : locked ? <span className="xs muted">{t('pp.lockedMock2')}</span>
                : <button type="button" className="btn btn-signal btn-sm" disabled={busy || !m.testId} onClick={() => onStart(m.testId, f.n > 1)} data-testid={`pp-mock-start-${f.n}`}>{running?.testId === m.testId ? t('pp.continueMock') : t('pp.start')}</button>}
            </li>
          );
        })}
      </ul>
      {m.notIncluded.length > 0 && <p className="xs muted">{t('pp.mockNotIncluded', { list: m.notIncluded.join(', ') })}</p>}
      <section className="stack g8" aria-label={t('pp.sectionTests')}>
        <span className="stack g2"><strong className="small">{t('pp.sectionTests')}</strong><span className="xs muted">{t('pp.sectionSub')}</span></span>
        <ul className="px-list" data-testid="pp-section-tests">
          {m.sections.map((s) => (
            <li key={s.id} className="px-row pp-sec-test" data-testid={`pp-st-${s.id}`}>
              <span className="pp-tick" aria-hidden="true">{s.done ? <IcCheckCircle size={18} /> : <span className="pp-dot" />}</span>
              <span style={{ minWidth: 0 }}>{s.name}<span className="xs muted"> · {s.questions} · {t('pp.minutes', { n: s.minutes })}</span></span>
              {s.best != null && <span className="xs muted">{t('pp.best', { pct: s.best })}</span>}
              <button type="button" className="btn btn-outline btn-sm" disabled={busy} onClick={() => onStart(s.testId, false)} data-testid={`pp-st-start-${s.id}`}>{running?.testId === s.testId ? t('pp.continueMock') : t('pp.start')}</button>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

export function InterviewTab({ d, t }) {
  return (
    <div className="stack g16" data-testid="pp-interview">
      <p className="small muted">{t('pp.ivSub')}</p>
      {['technical', 'sql', 'hr'].filter((k) => d.interview[k]?.length).map((k) => (
        <section key={k} className="stack g8" aria-label={t(`pp.iv.${k}`)} data-testid={`pp-iv-${k}`}>
          <strong>{t(`pp.iv.${k}`)}</strong>
          {d.interview[k].map((q) => (
            <details key={q.id} className="mcard pp-q">
              <summary className="pp-q-s">{q.q}</summary>
              <span className="xs muted">{t('pp.showAnswer')}</span>
              <p className="small pp-a">{q.a}</p>
            </details>
          ))}
        </section>
      ))}
    </div>
  );
}

export function ChecklistTab({ d, t, onTick, busy }) {
  return (
    <div className="stack g12" data-testid="pp-checklist">
      <p className="small muted">{t('pp.clSub')}</p>
      <ul className="pp-checks">
        {d.checklist.map((c) => (
          <li key={c.key} data-done={c.done || undefined} data-testid={`pp-cl-${c.key}`}>
            {c.auto ? (
              <span className="row g8 pp-check-auto">
                <span className="pp-tick" aria-hidden="true">{c.done ? <IcCheckCircle size={18} /> : <span className="pp-dot" />}</span>
                <span className="stack g2"><span className="small">{c.text}</span><span className="xs muted">{t('pp.auto')}{c.note ? ` · ${c.note}` : ''}</span></span>
                {!c.done && c.key === 'ats' && <Link className="small" to="/me/ats">{t('pp.runAts')}</Link>}
                {!c.done && c.key === 'mocks' && <Link className="small" to={`/me/prep/${encodeURIComponent(d.id)}?tab=mocks`}>{t('pp.toMocks')}</Link>}
              </span>
            ) : (
              <label className="row g8 pp-check">
                <input type="checkbox" checked={c.done} disabled={busy} onChange={(e) => onTick(c.key, e.target.checked)} data-testid={`pp-tick-${c.key}`} />
                <span className="small">{c.text}</span>
              </label>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

/** The page body from the pack answer `d` (pure, for tests). */
export function PackView({ d, t, tab, onTab, onStart, onTick, busy, err }) {
  const running = d.mocks.running?.testId === d.mocks.testId;
  return (
    <div className="stack g16">
      <Link className="px-back" to="/me/prep"><IcArrowLeft size={16} />{t('pp.back')}</Link>
      <section className="mcard pp-head" data-testid="pp-head">
        <span className="row g12">
          <Letter p={d} />
          <span className="stack g2" style={{ minWidth: 0 }}>
            <h1 className="display me-h1 pp-h1">{d.name}</h1>
            <span className="small muted">{d.role} · {t('pp.sections', { n: d.sections })} · {minutesText(d.totalMinutes)}</span>
          </span>
        </span>
        <Bar value={d.progress.pct} label={`${t('pp.progress')}: ${t('pp.doneOf', { n: d.progress.done, of: d.progress.total })}`} testid="pp-progress" />
        <span className="row g8 wrap">
          <button type="button" className="btn btn-signal" disabled={busy || !d.mocks.testId} onClick={() => onStart(d.mocks.testId, d.mocks.full[0]?.done)} data-testid="pp-full-mock"><IcPlay size={16} />{running ? t('pp.continueMock') : t('pp.fullMock')}<IcArrowRight size={16} /></button>
        </span>
        {err && <p className="px-note bad" role="alert">{err}</p>}
        <p className="xs muted" data-testid="pp-affiliation">{d.note}</p>
      </section>
      <div className="segmented pp-tabs" role="tablist" aria-label={t('pp.tabs')}>
        {PREP_TABS.map((k) => <button key={k} type="button" role="tab" aria-selected={tab === k} onClick={() => onTab(k)} data-testid={`pp-tab-${k}`}>{t(`pp.tab.${k}`)}</button>)}
      </div>
      <section className="mcard pp-panel" role="tabpanel" aria-label={t(`pp.tab.${tab}`)}>
        {tab === 'pattern' && <PatternTab d={d} t={t} />}
        {tab === 'plan' && <PlanTab d={d} t={t} />}
        {tab === 'mocks' && <MocksTab d={d} t={t} onStart={onStart} busy={busy} />}
        {tab === 'interview' && <InterviewTab d={d} t={t} />}
        {tab === 'checklist' && <ChecklistTab d={d} t={t} onTick={onTick} busy={busy} />}
      </section>
    </div>
  );
}

export default function PrepPack() {
  const t = pt(useLang());
  const { id } = useParams();
  const { search } = useLocation();
  const navigate = useNavigate();
  const tab = tabOf(search);
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (!prepAvailable()) return undefined;
    let on = true;
    setD(null); setErr('');
    getPack(id).then((x) => on && setD(x), (e) => on && setErr(e.message || t('pp.loadError')));
    return () => { on = false; };
  }, [id]); // eslint-disable-line react-hooks/exhaustive-deps
  const onStart = async (testId, avoidLast) => {
    setBusy(true); setErr('');
    try {
      const a = await startAttempt(testId, avoidLast ? { avoidLast: true } : {});
      navigate(`/me/practice/mock/attempt/${encodeURIComponent(a.id)}`);
    } catch (e) { setErr(e.message || 'The test did not start. Try again.'); } finally { setBusy(false); }
  };
  const onTick = async (key, done) => {
    setBusy(true); setErr('');
    try {
      const r = await tickItem(id, key, done);
      setD((x) => ({ ...x, checklist: r.checklist }));
    } catch (e) { setErr(e.message || 'Not saved. Try again.'); } finally { setBusy(false); }
  };
  if (!prepAvailable()) return <div className="stack g16"><Link className="px-back" to="/me/prep"><IcArrowLeft size={16} />{t('pp.back')}</Link><p className="small muted">{t('pp.preview')}</p></div>;
  if (!d) return err ? <p className="px-note bad" role="alert">{t('pp.loadError')} {err}</p> : <Skel cards={2} />;
  return <PackView d={d} t={t} tab={tab} onTab={(k) => navigate(`/me/prep/${encodeURIComponent(id)}?tab=${k}`, { replace: true })} onStart={onStart} onTick={onTick} busy={busy} err={err} />;
}
