import { describe, expect, it } from 'vitest';
import { loadingNames } from './engine-py-load';

describe('loadingNames', () => {
  it('main packages by the names learners know, helpers left out', () => {
    expect(loadingNames('Loading joblib, numpy, scikit-learn, scipy, threadpoolctl')).toEqual(['NumPy', 'SciPy', 'scikit-learn']);
    expect(loadingNames('Loading contourpy, cycler, fonttools, kiwisolver, matplotlib, numpy, packaging, pandas, pillow, pyparsing, python-dateutil, pytz'))
      .toEqual(['NumPy', 'pandas', 'Matplotlib']);
    expect(loadingNames('Loading numpy')).toEqual(['NumPy']);
  });
  it('other packages by their own names; other messages are not loading lines', () => {
    expect(loadingNames('Loading mpmath, sympy')).toEqual(['mpmath', 'sympy']);
    expect(loadingNames('Loaded numpy')).toBeNull();
    expect(loadingNames('No new packages to load')).toBeNull();
    expect(loadingNames('Loading ')).toBeNull();
    expect(loadingNames(undefined)).toBeNull();
  });
});
