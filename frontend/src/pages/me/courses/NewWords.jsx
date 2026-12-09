// nm7 Courses: the New words list at the top of a lesson (How the web works and APIs goes from zero: each lesson
// lists the words it teaches, with their meanings from the course glossary, lib/lessons/web/glossary.js).
import { IcBook } from '../../../components/icons';
import { termInfo } from '../../../lib/lessons/web/glossary';

export default function NewWords({ words, t }) {
  if (!words?.length) return null;
  return (
    <section className="mcard mcard-tight wx-words" aria-labelledby="wx-words-h" data-testid="wx-new-words">
      <h2 className="wx-words-h" id="wx-words-h"><IcBook size={16} />{t('wx.newWords')}</h2>
      <p className="xs muted">{t('wx.newWordsSub')}</p>
      <dl className="wx-words-list">
        {words.map((w) => (
          <div key={w} className="wx-word">
            <dt>{w}</dt>
            <dd>{termInfo(w)?.meaning || ''}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
