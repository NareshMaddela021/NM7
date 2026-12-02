// Project mode: the project's test cases. The owner adds tests (input -> expected output) and marks some hidden:
// hidden tests are never sent to people who open the published project. "Run tests" runs the owner's tests here in
// the browser. On someone else's project (a copy of a published one), "Check hidden tests" asks the server, which
// runs the code on the sandbox and answers only with the score.

function ResultLine({ r, t }) {
  return (
    <li className={`pgl-result ${r.passed ? 'ok' : 'bad'}`}>
      <strong>{r.passed ? t('pgl.tests.pass') : t('pgl.tests.fail')}</strong> {r.name}
      {!r.passed && (
        <div className="xs pgl-diff">
          {r.error ? <pre>{r.error}</pre> : (
            <>
              <span className="muted">{t('pgl.tests.expected')}</span><pre>{r.expected || ' '}</pre>
              <span className="muted">{t('pgl.tests.got')}</span><pre>{r.got || ' '}</pre>
            </>
          )}
        </div>
      )}
    </li>
  );
}

export default function TestsPanel({ tests, onChange, results, running, onRun, readOnly, hiddenCount, canCheckHidden, onCheckHidden, hiddenResult, t }) {
  const set = (i, k, v) => onChange(tests.map((x, j) => (j === i ? { ...x, [k]: v } : x)));
  const passed = results ? results.filter((r) => r.passed).length : 0;
  return (
    <section className="pg-pane stack g8" aria-label={t('pgl.tests.title')} data-testid="pgl-tests">
      <div className="row between g8">
        <h2 className="pg-pane-title">{t('pgl.tests.title')}</h2>
        <button type="button" className="btn btn-outline pg-small" onClick={onRun} disabled={running || !tests.length} data-testid="pgl-run-tests">{t('pgl.tests.run')}</button>
      </div>
      {!tests.length && <p className="xs muted">{readOnly ? t('pgl.tests.noneHere') : t('pgl.tests.none')}</p>}
      {tests.map((x, i) => (
        <div key={i} className="pgl-test stack g4">
          {readOnly ? <strong className="xs">{x.name}</strong> : (
            <div className="row g8">
              <input className="input pg-small pgl-test-name" value={x.name} maxLength={60} onChange={(e) => set(i, 'name', e.target.value)} aria-label={t('pgl.tests.name')} />
              <label className="row g4 xs"><input type="checkbox" checked={!!x.hidden} onChange={(e) => set(i, 'hidden', e.target.checked)} />{t('pgl.tests.hidden')}</label>
              <button type="button" className="btn btn-ghost pg-small" onClick={() => onChange(tests.filter((_, j) => j !== i))} aria-label={t('pgl.tests.removeName', { name: x.name })}>{t('pgl.tests.remove')}</button>
            </div>
          )}
          <div className="pgl-test-io">
            <label className="stack g4 xs">{t('pgl.tests.input')}
              <textarea className="input pg-stdin" rows={2} value={x.stdin} readOnly={readOnly} maxLength={5000} onChange={(e) => set(i, 'stdin', e.target.value)} spellCheck={false} />
            </label>
            <label className="stack g4 xs">{t('pgl.tests.expected')}
              <textarea className="input pg-stdin" rows={2} value={x.expected} readOnly={readOnly} maxLength={5000} onChange={(e) => set(i, 'expected', e.target.value)} spellCheck={false} />
            </label>
          </div>
        </div>
      ))}
      {!readOnly && tests.length < 20 && (
        <button type="button" className="btn btn-ghost pg-small" onClick={() => onChange([...tests, { name: t('pgl.tests.nameN', { n: tests.length + 1 }), stdin: '', expected: '', hidden: false }])} data-testid="pgl-add-test">{t('pgl.tests.add')}</button>
      )}
      {!readOnly && <p className="xs muted">{t('pgl.tests.hiddenNote')}</p>}
      {results && (
        <div role="status" className="stack g4" data-testid="pgl-test-results">
          <p className="xs"><strong>{t('pgl.tests.summary', { passed, n: results.length })}</strong></p>
          <ul className="pgl-results">{results.map((r, i) => <ResultLine key={i} r={r} t={t} />)}</ul>
        </div>
      )}
      {(hiddenCount > 0 || canCheckHidden) && (
        <div className="stack g4 pgl-hidden">
          <p className="xs">{hiddenCount > 0 ? t('pgl.tests.hiddenCount', { n: hiddenCount }) : t('pgl.tests.hiddenFromSource')}</p>
          {canCheckHidden
            ? <button type="button" className="btn btn-ink pg-small" onClick={onCheckHidden} disabled={running} data-testid="pgl-check-hidden">{t('pgl.tests.checkHidden')}</button>
            : <p className="xs muted">{t('pgl.tests.copyToCheck')}</p>}
          {hiddenResult && (
            <p className={`xs ${hiddenResult.error ? 'error' : ''}`} role="status" data-testid="pgl-hidden-result">
              {hiddenResult.error || t('pgl.tests.hiddenScore', { passed: hiddenResult.passed, n: hiddenResult.total, score: hiddenResult.score, best: hiddenResult.best })}
            </p>
          )}
        </div>
      )}
    </section>
  );
}
