// /me/auto-apply/*: there is one Auto Apply page, /me/auto-apply/v2. The first page (/me/auto-apply) was merged into
// it: any old URL (with ?tab=, a sub path, #needs / #ready) is sent on to the matching tab. People the Auto Apply 2.0
// launch switch doesn't let in yet see the first Auto Apply there (AutoApplyClassic: Applied, Rules, Resume score),
// never a dead end. 2.0 loads from this page's chunk, so the app's entry (and the Easy dashboard's budget) doesn't grow.
import { lazy, Suspense } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { autoApplyRedirect, isAaPage } from '../../lib/autoApplyPath';
import AutoApplyClassic from './AutoApplyClassic';
import { Skel } from './kit';

export { willHappen } from './AutoApplyClassic';

const AutoApplyV2 = lazy(() => import('./AutoApplyV2'));

export default function AutoApply() {
  const { pathname, search, hash } = useLocation();
  if (!isAaPage(pathname)) return <Navigate replace to={autoApplyRedirect(pathname, search, hash)} />;
  return <Suspense fallback={<Skel cards={2} />}><AutoApplyV2 fallback={<AutoApplyClassic />} /></Suspense>;
}
