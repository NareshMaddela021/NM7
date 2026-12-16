// PR D1 (one menu item per page): a page's tabs as links. Each tab has its own address (?tab= or the page's own query),
// so Back, a bookmark and an old address (lib/movedPages.js) open the right tab, and the menu lights the page on all of
// them. The caller leaves out a tab whose page Admin switched Off (MeLayout usePageOff).
import { Link } from 'react-router-dom';

/** tabs: [{ id, to, text }]; value: the id shown now. */
export default function PageTabs({ label, tabs, value, testid = 'page-tabs' }) {
  if (tabs.length < 2) return null;
  return (
    <nav className="me-ptabs" aria-label={label} data-testid={testid}>
      {tabs.map(({ id, to, text }) => (
        <Link key={id} to={to} aria-current={value === id ? 'page' : undefined} data-testid={`${testid}-${id}`}>{text}</Link>
      ))}
    </nav>
  );
}

/** The tab to show: `asked` when it is one of `tabs`, else the first. */
export const pickTab = (tabs, asked) => (tabs.some((t) => t.id === asked) ? asked : tabs[0]?.id);
