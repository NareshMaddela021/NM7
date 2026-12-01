// The parts every official page has (rounds G1/G2): the direct answer, "How it works" as numbered steps, the safety
// facts, the questions (also FAQPage JSON-LD) and "Last updated". Words from src/content/featurePages.js.
import { BRAND_LINE, SAFETY, UPDATED, UPDATED_ISO, shownFacts, shownFaq, shownSteps, statusNote } from '../../content/featurePages';
import { pageJsonLd } from '../../lib/featurePages';
import { useJsonLd } from './featureHooks';

export function LastUpdated() {
  return <span className="kicker" data-testid="last-updated">{BRAND_LINE} · Last updated · <time dateTime={UPDATED_ISO}>{UPDATED}</time></span>;
}

export function Answer({ page }) {
  return <p className="lead" style={{ margin: 0 }} data-testid="feature-answer">{page.answer}</p>;
}

export function StatusNote({ page, live }) {
  const note = statusNote(page, live);
  return note ? <p className="card-sm small" role="note" data-testid="feature-status">{note}</p> : null;
}

const H2 = { fontSize: 20 };

/** How it works, safety, the page's own facts, questions. `live`: /api/public/about's `live` (null: not known). */
export default function FeatureSections({ page, live, children }) {
  useJsonLd(pageJsonLd(page, { live }));
  const id = (s) => `${page.path.slice(1)}-${s}`;
  return (
    <>
      <section className="stack g8" aria-labelledby={id('how')}>
        <h2 id={id('how')} style={H2}>How it works</h2>
        <ol className="stack g4" style={{ margin: 0 }}>{shownSteps(page, live).map((s) => <li key={s}>{s}</li>)}</ol>
      </section>
      {children}
      <section className="stack g8" aria-labelledby={id('safety')}>
        <h2 id={id('safety')} style={H2}>Safety and your data</h2>
        <ul className="stack g4" style={{ margin: 0 }}>
          {SAFETY.map((s) => <li key={s}>{s}</li>)}
          {shownFacts(page, live).map((f) => <li key={f.text} id={f.id}>{f.text}</li>)}
        </ul>
      </section>
      <section className="stack g8" aria-labelledby={id('faq')}>
        <h2 id={id('faq')} style={H2}>Questions</h2>
        {shownFaq(page, live).map(([q, a]) => (
          <div key={q} className="stack g4">
            <h3 style={{ fontSize: 16, margin: 0 }}>{q}</h3>
            <p style={{ margin: 0 }}>{a}</p>
          </div>
        ))}
      </section>
    </>
  );
}
