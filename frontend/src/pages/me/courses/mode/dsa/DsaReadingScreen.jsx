// DSA course mode (PLAN DSA-BEGINNER), screen b) readings, in the centred reading card:
//   Cheat sheet         the lesson's key points, each line of code with what it does and what it shows, the common
//                       mistakes with what to do instead, and Download PDF (lib/lessons/extras/cheatPdf.js, loaded
//                       only when pressed)
// (How to learn, content/dsacourse/start/dsa-start-how.json, is a Start here video with this text under it:
//  StartText, shown by DsaVideoScreen.)
// Mark as complete waits until the reading is scrolled to its end (EndMark), as on SQL.
import { useEffect, useState } from 'react';
import { useStepT } from '../../../../../lib/lessons/stepStrings';
import { loadStartItem } from '../../../../../lib/dsacourse/load';
import { EndMark } from '../EndMark';
import { Soon } from './shared';

function Section({ s }) {
  return (
    <section>
      <h2 className="cm-h2">{s.heading}</h2>
      {(s.paragraphs || []).map((p) => <p key={p}>{p}</p>)}
      {s.bullets?.length > 0 && <ul className="cm-read-list">{s.bullets.map((b) => <li key={b}>{b}</li>)}</ul>}
      {s.table && (
        <div className="cm-table-wrap">
          <table className="cm-tbl">
            <thead><tr>{s.table.columns.map((c) => <th key={c} scope="col">{c}</th>)}</tr></thead>
            <tbody>{s.table.rows.map((r) => <tr key={r.join('|')}>{r.map((c, k) => <td key={k}>{c}</td>)}</tr>)}</tbody>
          </table>
        </div>
      )}
    </section>
  );
}

/** A Start here text page: headings with paragraphs, bullets or a table (How to learn, under its video). */
export function StartText({ file, children = null, testid = 'cm-start-reading' }) {
  return (
    <article className="cm-card cm-read" data-testid={testid}>
      <h1>{file.title}</h1>
      {(file.sections || []).map((s) => <Section key={s.heading} s={s} />)}
      {children}
    </article>
  );
}

function StartReading({ item, markGate }) {
  const [file, setFile] = useState(undefined);
  useEffect(() => { let on = true; loadStartItem(item.startId).then((x) => on && setFile(x || null)); return () => { on = false; }; }, [item.startId]);
  if (file === undefined) return <div className="cm-wait" aria-busy="true" />;
  if (!file) return <Soon>This part is coming soon.</Soon>;
  return (
    <StartText file={file}><EndMark markGate={markGate} /></StartText>
  );
}

function Cheat({ lesson, sheet, markGate }) {
  const t = useStepT();
  const [pdf, setPdf] = useState(''); // '' | 'making' | 'failed'
  const download = async () => {
    setPdf('making');
    try {
      const { downloadCheatSheet } = await import('../../../../../lib/lessons/extras/cheatPdf');
      await downloadCheatSheet({ title: lesson.title, course: 'DSA, visually', sheet,
        words: { cheat: t('ls.cheatH'), key: t('ls.cheatKey'), syntax: t('ls.cheatSyntax'), mistakes: t('ls.cheatMistakes'), fix: t('ls.cheatFix') } }, lesson.id);
      setPdf('');
    } catch { setPdf('failed'); }
  };
  return (
    <article className="cm-card cm-read" data-testid="cm-cheat">
      <h1>{lesson.title}</h1>
      <div className="cm-vbar"><button type="button" className="cm-textbtn" onClick={download} disabled={pdf === 'making'} data-testid="cm-sheet-pdf">{pdf === 'making' ? 'Making the PDF...' : 'Download cheat sheet (PDF)'}</button></div>
      {pdf === 'failed' && <p className="cm-no" role="alert">The PDF could not be made. Please try again.</p>}
      {(sheet.keyPoints || []).length > 0 && <ul className="cm-read-list">{sheet.keyPoints.map((x) => <li key={x}>{x}</li>)}</ul>}
      {(sheet.syntax || []).map((x) => (
        <div key={x.code} data-testid="cm-cheat-line">
          <pre>{x.code}</pre>
          {x.note && <p className="cm-mut cm-small">{x.note}</p>}
          {x.output != null && <><div className="cm-mut cm-small">It shows:</div><pre className="dx-screen">{x.output}</pre></>}
        </div>
      ))}
      {(sheet.mistakes || []).length > 0 && (
        <div className="cm-callout" data-testid="cm-mistakes">
          <b>Common mistakes</b>
          {sheet.mistakes.map((m) => <div key={m.mistake}>{m.mistake} <b>Do this instead:</b> {m.fix}</div>)}
        </div>
      )}
      <EndMark markGate={markGate} />
    </article>
  );
}

export default function DsaReadingScreen({ item, lr, markGate }) {
  if (item.kind === 'start') return <StartReading item={item} markGate={markGate} />;
  if (lr?.data === undefined) return <div className="cm-wait" aria-busy="true" />;
  const sheet = lr.data?.extras?.cheatSheet;
  if (!lr.data?.lesson || !sheet) return <Soon>The cheat sheet for this lesson is coming soon.</Soon>;
  return <Cheat lesson={lr.data.lesson} sheet={sheet} markGate={markGate} />;
}
