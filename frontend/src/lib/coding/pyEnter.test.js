import { describe, expect, it } from 'vitest';
import { pythonEnter } from './pyEnter';

describe('Python Enter after a line ending in ":"', () => {
  it('indents one level deeper after any block line, at any depth', () => {
    expect(pythonEnter('def f(nums):', '')).toEqual({ text: '\n    ', drop: 0 });
    expect(pythonEnter('    while True:', '')).toEqual({ text: '\n        ', drop: 0 });
    expect(pythonEnter('        if x:', '')).toEqual({ text: '\n            ', drop: 0 });
    expect(pythonEnter('    else:  ', '')).toEqual({ text: '\n        ', drop: 0 });
    expect(pythonEnter('    for a in b:  # each one', '')).toEqual({ text: '\n        ', drop: 0 });
    expect(pythonEnter('    d = {1:', '}')).toEqual({ text: '\n        ', drop: 0 });
  });
  it('drops spaces right after the caret', () => {
    expect(pythonEnter('    if x:', '   y = 1')).toEqual({ text: '\n        ', drop: 3 });
  });
  it('leaves other lines to the editor', () => {
    expect(pythonEnter('    y = 1', '')).toBeNull();
    expect(pythonEnter('    s = "a:"', '')).toBeNull();
    expect(pythonEnter('    y = 1  # note:', '')).toBeNull();
    expect(pythonEnter('    s = "#"', '')).toBeNull();
  });
  it('uses the editor indent size', () => {
    expect(pythonEnter('if x:', '', 2)).toEqual({ text: '\n  ', drop: 0 });
  });
});
