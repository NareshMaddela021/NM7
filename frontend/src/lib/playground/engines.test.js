import { describe, expect, it } from 'vitest';
import { ENGINES } from './engines';
import { TIMEOUT_MS } from './run';

describe('ENGINES', () => {
  it('every engine stops endless code after the same 10 seconds (the stop message is built from timeoutMs)', () => {
    expect(TIMEOUT_MS).toBe(10_000);
    for (const [name, e] of Object.entries(ENGINES)) expect([name, e.timeoutMs]).toEqual([name, TIMEOUT_MS]);
  });
});
