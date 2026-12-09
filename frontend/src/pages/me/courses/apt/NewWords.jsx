// nm7 Courses, Aptitude visually: the New words list at the top of a lesson. The course is from zero: these are the
// only methods and terms the lesson uses that no earlier lesson taught (lib/lessons/apt/fromZero.test.js checks that).
import { IcBook } from '../../../../components/icons';

export default function NewWords({ words, t }) {
  if (!words?.length) return null;
  return (
    <section className="ax-words" aria-labelledby="ax-words-h" data-testid="ax-newwords">
      <h2 className="ax-words-h" id="ax-words-h"><IcBook size={16} />{t('ax.newWords')}</h2>
      <dl>{words.map((w) => <div key={w.word} className="ax-word"><dt>{w.word}</dt><dd>{w.means}</dd></div>)}</dl>
    </section>
  );
}
