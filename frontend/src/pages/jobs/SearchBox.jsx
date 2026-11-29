// PR C: the /jobs search box with suggestions (roles, skills, companies, cities) as an accessible combobox (the ARIA
// 1.2 pattern): the input has role="combobox", the list role="listbox"; Up / Down move through the suggestions (the
// input keeps the focus, aria-activedescendant points at the one picked), Enter takes it, Escape closes the list (a
// second Escape clears the box). The number of suggestions is announced. A suggestion is fetched only while the
// person types (never for a value the page put there), at most every DEBOUNCE ms, and a late answer never replaces a
// newer one.
import { useEffect, useRef, useState } from 'react';
import { suggestWords } from '../../lib/jobSearch';

export const DEBOUNCE = 150;

export default function SearchBox({ id = 'job-q', label, placeholder, value, onChange, onPick, s, fetcher = suggestWords }) {
  const [items, setItems] = useState([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const typed = useRef(false);
  const seq = useRef(0);
  const listId = `${id}-list`;

  useEffect(() => {
    if (!typed.current) return undefined;
    const text = (value || '').trim();
    const n = ++seq.current;
    if (text.length < 2) { setItems([]); setOpen(false); return undefined; }
    const timer = setTimeout(() => {
      fetcher(text).then((r) => {
        if (n !== seq.current) return;
        setItems(r.items || []);
        setActive(-1);
        setOpen((r.items || []).length > 0);
      }, () => { if (n === seq.current) { setItems([]); setOpen(false); } });
    }, DEBOUNCE);
    return () => clearTimeout(timer);
  }, [value, fetcher]);

  const close = () => { setOpen(false); setActive(-1); };
  const pick = (it) => { typed.current = false; seq.current += 1; close(); onPick(it); };
  const shown = open && items.length > 0;

  const onKeyDown = (e) => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      if (!items.length) return;
      e.preventDefault();
      setOpen(true);
      const step = e.key === 'ArrowDown' ? 1 : -1;
      setActive((a) => (a + step + items.length + (a < 0 && step < 0 ? 1 : 0)) % items.length);
    } else if (e.key === 'Enter' && shown && active >= 0) {
      e.preventDefault(); // take the suggestion instead of sending the form
      pick(items[active]);
    } else if (e.key === 'Escape') {
      if (shown) { e.preventDefault(); close(); } else if (value) { e.preventDefault(); typed.current = false; onChange(''); }
    } else if (e.key === 'Tab') {
      close();
    }
  };

  const kindText = (it) => (it.count != null ? s('js.kindCount', { kind: s(`js.kind.${it.kind}`), n: it.count.toLocaleString('en-IN') }) : s(`js.kind.${it.kind}`));

  return (
    <div className="field js-combo">
      <label className="label" htmlFor={id}>{label}</label>
      <input
        id={id} className="input" type="search" autoComplete="off" spellCheck="false" maxLength={80}
        role="combobox" aria-autocomplete="list" aria-expanded={shown} aria-controls={listId}
        aria-activedescendant={shown && active >= 0 ? `${id}-opt-${active}` : undefined}
        placeholder={placeholder} value={value}
        onChange={(e) => { typed.current = true; onChange(e.target.value); }}
        onKeyDown={onKeyDown}
        onBlur={() => setTimeout(close, 120)}
      />
      <ul id={listId} role="listbox" aria-label={s('js.suggestions')} className="js-suggest" hidden={!shown} data-testid="job-suggest">
        {shown && items.map((it, i) => (
          <li key={`${it.kind}:${it.label}`} id={`${id}-opt-${i}`} role="option" aria-selected={i === active}
            className={i === active ? 'is-active' : undefined}
            onMouseDown={(e) => e.preventDefault()} onClick={() => pick(it)}>
            <span className="js-suggest-label">{it.label}</span>
            <span className="xs muted">{kindText(it)}</span>
          </li>
        ))}
      </ul>
      <span className="sr-only" aria-live="polite">{shown ? s('js.suggestCount', { n: items.length }) : ''}</span>
    </div>
  );
}
