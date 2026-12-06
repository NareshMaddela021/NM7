// "Your output" when the function returns nothing (Python None, JavaScript undefined): a plain message and a tip.
import { describe, expect, it } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import { DebugPanel, Result, returnedNothing } from './TestPanel';

const NOTHING = "Nothing (your function didn't return a value)";
const TIP = 'Did you forget return?';
const text = (el) => renderToStaticMarkup(el).replace(/&#x27;/g, "'");
const row = (o) => ({ ok: false, input: 'nums = [1,2]', expected: '3', got: 'null', out: '', error: '', ...o });
const res = (kind, cases) => ({ status: 'ok', kind, at: 1, cases });

describe('a function that returns nothing', () => {
  it('is spotted only when the expected answer is not itself null', () => {
    expect(returnedNothing(row())).toBe(true);
    expect(returnedNothing(row({ got: '' }))).toBe(true);
    expect(returnedNothing(row({ ok: null, expected: '' }))).toBe(true); // your own case
    expect(returnedNothing(row({ expected: 'null', ok: true }))).toBe(false);
    expect(returnedNothing(row({ got: '0' }))).toBe(false);
    expect(returnedNothing(row({ got: '', error: 'NameError: x' }))).toBe(false);
  });

  it('Run and Submit show the message and the tip instead of "null"', () => {
    for (const kind of ['run', 'submit']) {
      const out = text(<Result res={res(kind, [row()])} />);
      expect(out).toContain(NOTHING);
      expect(out).toContain(TIP);
      expect(out).not.toContain('>null<');
    }
  });

  it('Debug shows it under the case', () => {
    const out = text(<DebugPanel res={res('run', [row()])} />);
    expect(out).toContain(NOTHING);
    expect(out).toContain(TIP);
  });

  it('a null answer that is expected still shows null', () => {
    const out = text(<Result res={res('run', [row({ expected: 'null', ok: true })])} />);
    expect(out).not.toContain(NOTHING);
    expect(out).toContain('>null<');
    expect(text(<DebugPanel res={res('run', [row({ expected: 'null', ok: true })])} />)).not.toContain(NOTHING);
  });
});
