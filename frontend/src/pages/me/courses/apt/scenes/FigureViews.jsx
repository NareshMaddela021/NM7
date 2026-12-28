// Aptitude scenes drawn (course part 2): fig (a figure, the figure after a change such as a mirror, and answer
// figures labelled (a), (b), ...) and sentence (an English sentence in parts, the part with the error lit and the
// right sentence below). Values come from compute() (lib/lessons/apt/scenes/figure.js).
import Figure from '../Figure';
import { LETTERS } from '../../../../../lib/lessons/apt/scenes/figure';

function Fig({ d }) {
  return (
    <div className="ax-stack" data-testid="ax-fig">
      <div className="apt-visuals" style={{ gridAutoFlow: 'column', alignItems: 'center' }}>
        <Figure fig={d.fig} size={d.after ? 150 : 220} testid="ax-fig-main" />
        {d.after && <Figure fig={d.after} size={150} label="After the change" testid="ax-fig-after" />}
      </div>
      {d.choices.length > 0 && (
        <div className="apt-figopts" data-testid="ax-fig-choices">
          {d.choices.map((c, k) => (
            <div key={LETTERS[k]} className="cm-mcq-opt" data-state={d.showAnswer && d.answer === LETTERS[k] ? 'right' : undefined}>
              <span>{LETTERS[k]}</span>
              <span className="apt-figopt"><Figure fig={c} label={LETTERS[k]} inline testid={`ax-fig-choice-${k}`} /></span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function Sentence({ d }) {
  return (
    <div className="ax-stack" data-testid="ax-sentence">
      <p className="apt-sentence">{d.parts.map((p, k) => <span key={LETTERS[k]} data-on={k === d.at || undefined}><b>{LETTERS[k]}</b>{p}</span>)}</p>
      {d.fix && <p className="apt-sentence-fix" data-testid="ax-sentence-fix">Correct: {d.fix}</p>}
    </div>
  );
}

export const VIEWS = { fig: Fig, sentence: Sentence };
