// Messages: Friends (FriendsPanel: cards, challenges, reactions and short notes). The expert chats left with Expert
// rewrite (23 Dec 2026); old ?tab=friends links still open the same page.
import { Suspense, lazy } from 'react';
import { MeHead } from './MeLayout';
import '../../styles/me-account.css';

const FriendsPanel = lazy(() => import('./FriendsPanel'));

export default function MeMessages() {
  return (
    <>
      <MeHead title="Messages" sub="Friends: share cards, challenges, reactions and short notes." />
      <Suspense fallback={null}><FriendsPanel /></Suspense>
    </>
  );
}
