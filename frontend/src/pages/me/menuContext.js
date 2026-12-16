// PR D1: what Admin switched Off (Admin > Setup > Dashboard menu), for the cards and pages inside the dashboard, so no
// link opens a page that is Off. MeLayout provides it; a card shown outside the dashboard (an expert's view, a
// college page) gets nothing Off. Kept apart from MeLayout so those cards don't pull the whole dashboard frame in.
import { createContext, createElement, useContext } from 'react';
import { Link } from 'react-router-dom';

export const OffContext = createContext(null);
const NONE = () => false;

/** (key) => is that page Off (itself, its section, or the page that now holds it)? */
export const usePageOff = () => useContext(OffContext)?.pageOff || NONE;
/** (to) => would this link open a page that is Off? */
export const useLinkOff = () => useContext(OffContext)?.linkOff || NONE;

/** A link that becomes plain text while the page it opens is Off (the same class and content, nothing to click). */
export function OffLink({ to, children, ...rest }) {
  const off = useLinkOff();
  if (off(to)) {
    const { className, style } = rest;
    return createElement('span', { className, style, 'data-off': 'true' }, children);
  }
  return createElement(Link, { to, ...rest }, children);
}
