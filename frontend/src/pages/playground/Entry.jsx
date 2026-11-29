// /playground/* (one lazy chunk from App.jsx, so the main bundle and the Easy dashboard do not grow): the playground
// itself and its shared links (STEP A), and the timed coding rounds (STEP D): the mock interview, one round and My coding tests.
import { Suspense, lazy } from 'react';
import { Route, Routes } from 'react-router-dom';

const Playground = lazy(() => import('./Playground'));
const MockInterview = lazy(() => import('./interview/MockInterview'));
const TimedRound = lazy(() => import('./interview/TimedRound'));
const MyTests = lazy(() => import('./interview/MyTests'));

export default function Entry() {
  return (
    <Suspense fallback={null}>
      <Routes>
        <Route index element={<Playground />} />
        <Route path="s/:token" element={<Playground />} />
        <Route path="interview" element={<MockInterview />} />
        <Route path="round/:id" element={<TimedRound />} />
        <Route path="tests" element={<MyTests />} />
        <Route path="*" element={<Playground />} />
      </Routes>
    </Suspense>
  );
}
