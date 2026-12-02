import { describe, expect, it } from 'vitest';
import { fromJsx, fromTypeScript } from './transpile';
import { TEMPLATES } from './templates';

describe('transpile', () => {
  it('TypeScript: the types go, the code stays', () => {
    const js = fromTypeScript('type A = { n: number };\nconst f = (a: A): number => a.n * 2;\nconsole.log(f({ n: 2 }));');
    expect(js).not.toMatch(/type A|: number/);
    expect(js).toContain('a.n * 2');
  });
  it('React: JSX becomes createElement calls and react imports become require()', () => {
    const js = fromJsx(TEMPLATES.react[0].text);
    expect(js).toContain('React.createElement');
    expect(js).toMatch(/require\('react'\)|require\("react"\)/);
    expect(js).not.toMatch(/<main/);
  });
  it('a syntax error is thrown with its line', () => {
    expect(() => fromJsx('const x = <div>;')).toThrow(/\d/);
  });
  it('the starter TypeScript compiles', () => {
    expect(() => fromTypeScript(TEMPLATES.typescript[0].text)).not.toThrow();
  });
});
