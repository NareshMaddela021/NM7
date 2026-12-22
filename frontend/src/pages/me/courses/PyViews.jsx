// Python course (PLAN PY), Chapter 0 (Before you code, no Python yet): two picture views for the step-through and the
// exercises, next to the DSA scene's views (DsaScene.jsx VIEWS):
//   cards  { kind, name?, items: [text, ...] (numbered steps, in order), cur?: index (lit), missing?: index (shown as
//          a gap with ?), done?: [indexes] (ticked) }
//   flow   { kind, name?, nodes: [{ id, shape: start | end | step | io | decision, text }], edges: [{ from, to,
//          label? }], cur?: node id (lit) }: a flowchart drawn top to bottom in the nodes' order; a decision lists
//          where its Yes and No arrows go. A node with text null is a blank (shown as ?), for Finish the flowchart.
const SHAPE = { start: 'Start or end', end: 'Start or end', step: 'Step', io: 'Input or output', decision: 'Decision' };

export function CardsView({ v }) {
  return (
    <figure className="dx-view py-cards" data-testid="py-cards">
      {v.name && <figcaption className="dx-name">{v.name}</figcaption>}
      <ol className="py-card-list">
        {v.items.map((t, k) => (
          <li key={k} className="py-card" data-cur={k === v.cur || undefined} data-gap={k === v.missing || undefined} data-done={v.done?.includes(k) || undefined}>
            <span className="py-card-n" aria-hidden="true">{k + 1}</span>
            <span>{k === v.missing ? '?' : t}</span>
          </li>
        ))}
      </ol>
    </figure>
  );
}

const textOf = (nodes, id) => { const n = nodes.find((x) => x.id === id); return n ? (n.text ?? '?') : id; };

export function FlowView({ v }) {
  const nodes = v.nodes || [];
  const edges = v.edges || [];
  return (
    <figure className="dx-view py-flow" data-testid="py-flow">
      {v.name && <figcaption className="dx-name">{v.name}</figcaption>}
      <ol className="py-flow-list">
        {nodes.map((n, k) => {
          const out = edges.filter((e) => e.from === n.id);
          const labelled = out.filter((e) => e.label);
          const plain = out.length === 1 && !out[0].label && nodes[k + 1]?.id === out[0].to;
          return (
            <li key={n.id} className="py-flow-item">
              <div className={`py-node py-${n.shape}`} data-cur={n.id === v.cur || undefined} data-blank={n.text == null || undefined} data-testid={`py-node-${n.id}`}>
                <span className="sr-only">{SHAPE[n.shape]}: </span>{n.text ?? '?'}
              </div>
              {labelled.length > 0 && (
                <ul className="py-branches">
                  {labelled.map((e) => <li key={`${e.label}-${e.to}`}><b>{e.label}</b> goes to: {textOf(nodes, e.to)}</li>)}
                </ul>
              )}
              {!labelled.length && out.length === 1 && !plain && <div className="py-branches">then: {textOf(nodes, out[0].to)}</div>}
              {plain && <div className="py-arrow" aria-hidden="true" />}
            </li>
          );
        })}
      </ol>
    </figure>
  );
}
