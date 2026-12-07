// The drag handle between two practice panels, shared by the coding and SQL problem pages: drag it with the pointer,
// move it with the arrow keys (Left / Right for a side-by-side split, Up / Down for a stacked one), double-click to put
// it back where it started. The caller keeps the value (remembered in lib/practicePrefs) and says how a pointer
// position maps to it.

/** n kept between min and max, rounded; anything that is not a number gives def. */
export const clampTo = (min, max, def) => (n) => {
  const v = Number(n);
  return Math.min(max, Math.max(min, Math.round(Number.isFinite(v) && n !== null && n !== '' ? v : def)));
};

/** Side by side: the pointer's x as a % of the box's width. */
export const percentX = (ev, box) => ((ev.clientX - box.left) / box.width) * 100;
/** Stacked: the pointer's distance in px from the box's top. */
export const pixelsY = (ev, box) => ev.clientY - box.top;

/**
 * axis 'x': a vertical bar between left and right panels; axis 'y': a horizontal bar between top and bottom ones.
 * boxRef: the element the pointer is measured against (read when the drag starts); measure(ev, rect) gives the value.
 */
export default function Divider({ axis = 'x', value, min, max, def, step = 2, set, boxRef, measure = axis === 'x' ? percentX : pixelsY, clamp, label, testid }) {
  const fit = clamp || clampTo(min, max, def);
  const down = (e) => {
    const box = boxRef?.current?.getBoundingClientRect();
    if (!box) return;
    e.preventDefault();
    const move = (ev) => set(fit(measure(ev, box)));
    const up = () => { window.removeEventListener('pointermove', move); window.removeEventListener('pointerup', up); };
    window.addEventListener('pointermove', move);
    window.addEventListener('pointerup', up);
  };
  const [less, more] = axis === 'x' ? ['ArrowLeft', 'ArrowRight'] : ['ArrowUp', 'ArrowDown'];
  const key = (e) => {
    if (e.key === less) { e.preventDefault(); set(fit(value - step)); }
    if (e.key === more) { e.preventDefault(); set(fit(value + step)); }
  };
  return (
    <div className={`pp-divider ${axis === 'y' ? 'pp-divider-y' : ''}`} role="separator" aria-orientation={axis === 'x' ? 'vertical' : 'horizontal'} aria-label={label}
      aria-valuenow={value} aria-valuemin={min} aria-valuemax={max} tabIndex={0} title="Drag to resize. Double-click to reset."
      onPointerDown={down} onKeyDown={key} onDoubleClick={() => set(fit(def))} data-testid={testid} />
  );
}
