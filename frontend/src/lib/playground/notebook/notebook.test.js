import { describe, expect, it } from 'vitest';
import { STARTER, cellError, fromFile, fromIpynb, importsOf, newCell, starterCells, toFile, toIpynb } from './notebook';
import { startKernel } from './kernel';

/** A pretend worker: answers init with ready, and each run with what `reply` says. */
function fakeWorker(reply) {
  const w = { sent: [], terminated: false, terminate() { this.terminated = true; } };
  w.postMessage = (m) => {
    w.sent.push(m);
    queueMicrotask(() => {
      if (m.type === 'init') w.onmessage({ data: { type: 'ready' } });
      else for (const r of reply(m)) w.onmessage({ data: { id: m.id, ...r } });
    });
  };
  return w;
}

describe('notebook files', () => {
  it('cells round trip through notebook.json and .ipynb (no outputs)', () => {
    const cells = starterCells();
    expect(fromFile(toFile(cells)).map(({ type, src }) => ({ type, src }))).toEqual(STARTER);
    const nb = JSON.parse(toIpynb(cells));
    expect(nb.nbformat).toBe(4);
    expect(nb.cells.map((c) => c.cell_type)).toEqual(['markdown', 'code', 'code', 'code']);
    expect(nb.cells[1].outputs).toEqual([]);
    expect(fromIpynb(toIpynb(cells)).map(({ type, src }) => ({ type, src }))).toEqual(STARTER);
  });
  it('odd files give no cells', () => {
    expect(fromFile('not json')).toEqual([]);
    expect(fromFile(JSON.stringify({ cells: [{ type: 'evil', src: 1 }] }))).toEqual([]);
    expect(fromIpynb('{')).toEqual([]);
  });
  it('the imports of every code cell are loaded at the start', () => {
    const s = importsOf([newCell('code', 'import pandas'), newCell('text', 'import nothing'), newCell('code', 'from sklearn import tree')]);
    expect(s).toContain('import pandas');
    expect(s).toContain('sklearn');
    expect(s).not.toContain('nothing');
  });
  it('a cell error starts at the cell', () => {
    const msg = 'Traceback (most recent call last):\n  File "/lib/pyodide/_base.py", line 1\n  File "<cell>", line 2, in <module>\nNameError: name x is not defined';
    expect(cellError(msg)).toBe('Traceback (most recent call last):\n  File "<cell>", line 2, in <module>\nNameError: name x is not defined');
  });
});

describe('the kernel', () => {
  it('keeps one worker for every cell and passes outputs on', async () => {
    const w = fakeWorker((m) => (m.code === 'boom' ? [{ type: 'error', text: 'NameError' }]
      : [{ type: 'out', stream: 'stdout', text: 'hi' }, { type: 'table', columns: ['a'], rows: [[1]], total: 1 }, { type: 'text', text: '42' }, { type: 'image', src: 'data:image/png;base64,AAAA' }, { type: 'image', src: 'javascript:alert(1)' }, { type: 'done' }]));
    let made = 0;
    const k = startKernel(() => { made += 1; return w; }, { base: '/x/', imports: 'import pandas', datasets: { 'a.csv': '1' } });
    await k.ready;
    const got = [];
    expect((await k.run('c1', 'x', { onOut: (m) => got.push(m) })).status).toBe('ok');
    expect(got).toEqual([{ stream: 'stdout', text: 'hi' }, { kind: 'table', columns: ['a'], rows: [[1]], total: 1 }, { kind: 'value', text: '42' }, { kind: 'image', src: 'data:image/png;base64,AAAA' }]);
    expect((await k.run('c2', 'boom')).error).toBe('NameError');
    expect(made).toBe(1);
    expect(w.sent[0]).toMatchObject({ type: 'init', imports: 'import pandas', datasets: { 'a.csv': '1' } });
  });
  it('the time limit ends the worker (variables are gone)', async () => {
    const w = fakeWorker(() => []);
    const k = startKernel(() => w, { base: '/' });
    await k.ready;
    const r = await k.run('c1', 'while True: pass', { timeoutMs: 10 });
    expect(r.status).toBe('timeout');
    expect(w.terminated).toBe(true);
    expect(k.dead).toBe(true);
    expect((await k.run('c2', '1')).status).toBe('dead');
  });
  it('asks for a restart when a cell needs a package that was not loaded', async () => {
    const k = startKernel(() => fakeWorker(() => [{ type: 'restart', packages: ['sklearn'] }]), { base: '/' });
    await k.ready;
    expect(await k.run('c1', 'import sklearn')).toMatchObject({ status: 'restart', packages: ['sklearn'] });
  });
});
