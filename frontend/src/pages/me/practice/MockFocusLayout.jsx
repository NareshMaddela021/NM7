// The focused layout for a mock company test while it runs (/me/practice/mock/attempt/:id): no dashboard menu, top
// bar, builder link, status pills or other links, so nothing on the screen navigates away by accident. App.jsx keeps
// the sign-in guard (RequireAuth) and the app's providers around it; the page itself shows the test name, the timer,
// the Saved status, the section steps, the section and the test controls. The report keeps the dashboard layout.
import { Outlet, useLocation } from 'react-router-dom';
import { metaFor, usePageMeta } from '../../../lib/meta';

export default function MockFocusLayout() {
  const { pathname } = useLocation();
  usePageMeta(metaFor(pathname));
  return (
    <main id="main" className="mk-focus" data-testid="mk-focus">
      <Outlet />
    </main>
  );
}
