// SQL course mode (PR CM1), screen b) Cheat sheet and readings, in a centred reading card:
//   Cheat sheet          the lesson's cheat sheet as a reading card (Download notes is on the lesson's Video)
//   Introduction         the chapter's topic intro (Intros.jsx TopicIntroBody); a chapter without one shows its
//                        lessons, its database and what it ends with
//   SQL in real life     the Start here reading (CM3 may give its words as item.sections; these stand in until then)
//   Course syllabus      every chapter and lesson in the course order, with New / Moved badges, each chapter's
//                        database and the exam rules (worked out from the order, so it follows CM3's order.json)
// Mark as complete is in the bottom bar (CourseMode.jsx). Plan SQL-COURSE-FIX (A2): it waits until the reading is
// scrolled to its end (EndMark, a mark at the end of the card seen by an IntersectionObserver); a reading shorter than
// the panel shows its end at once, and so does a browser without IntersectionObserver.
import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useStepT } from '../../../../lib/lessons/stepStrings';
import { loadIntro } from '../../../../lib/lessons/extras/intros';
import { TopicIntroBody, useTopicPdf } from '../Intros';
import { DB_NAMES } from './sources';
import { cellText, realColumns } from '../../../../lib/lessons/engine';
import LESSON_DB from '../../../../content/sqlcourse/db/lessons.json';
import { nextItem } from './items';
import { markIntro } from './localStore';

const BADGE = { new: 'New', moved: 'Moved' };

/** The end of a reading: tells markGate(true) once it has been on screen (scrolled to, or the reading is short). */
export function EndMark({ markGate }) {
  const ref = useRef(null);
  useEffect(() => {
    if (!markGate) return undefined;
    const el = ref.current;
    if (!el || typeof IntersectionObserver !== 'function') { markGate(true); return undefined; }
    markGate(false);
    const io = new IntersectionObserver((es) => { if (es.some((e) => e.isIntersecting)) { markGate(true); io.disconnect(); } });
    io.observe(el);
    return () => io.disconnect();
  }, [markGate]);
  return <div ref={ref} className="cm-endmark" aria-hidden="true" data-testid="cm-endmark" />;
}
const dbNames = (ids) => (ids || []).map((d) => DB_NAMES[d] || d).join(', ');

/** The Start here reading, "SQL in real life" (the approved mock's words; CM3 may give its own as item.sections). */
export const REAL_LIFE = {
  apps: [
    ['Order food on an app', 'Saves your order, finds nearby restaurants'],
    ['Check your bank balance', 'Reads your account row'],
    ['Book a train ticket', 'Finds free seats, saves your booking'],
    ['Post on social media', 'Adds your post, counts likes'],
    ['See your semester results', 'Joins students with their marks'],
  ],
  dbs: [
    ['college', 'The college database stores students, their departments, the courses they take and their marks.', 'students, marks, departments, courses'],
    ['company', 'Employees, their departments and managers, salaries and projects.', 'employees, departments, salaries, projects'],
    ['shop', 'Customers, products, orders and the items in each order, with prices and dates.', 'customers, products, orders, order_items'],
    ['hospital', 'Patients, doctors, appointments and admissions. Some patients are not discharged yet (NULL).', 'patients, doctors, appointments, admissions'],
    ['bank', 'Customers, accounts, transactions and loans.', 'customers, accounts, transactions, loans'],
    ['food', 'Restaurants, menu items, delivery orders and riders, with times and ratings.', 'restaurants, menu_items, deliveries, riders'],
    ['cricket', 'Teams, players, matches and every player\'s runs and wickets per match.', 'teams, players, matches, scores'],
  ],
};

const Badge = ({ b }) => (b ? <span className={`cm-badge cm-badge-${b}`}> {BADGE[b]}</span> : null);

function RealLife({ item, order, markGate }) {
  if (Array.isArray(item.sections) && item.sections.length) {
    return (
      <article className="cm-card cm-read" data-testid="cm-real-life">
        <h1>SQL in real life</h1>
        {item.sections.map((s) => (
          <section key={s.title}>
            <h2>{s.title}</h2>
            {(Array.isArray(s.text) ? s.text : [s.text]).filter(Boolean).map((x) => <p key={x}>{x}</p>)}
          </section>
        ))}
        <EndMark markGate={markGate} />
      </article>
    );
  }
  const chaptersOf = (id) => order.chapters.filter((c) => (c.db || []).includes(id)).map((c) => c.n).join(', ');
  return (
    <article className="cm-card cm-read" data-testid="cm-real-life">
      <h1>SQL in real life</h1>
      <h2>What is SQL?</h2>
      <p><b>SQL</b> (Structured Query Language) is how we talk to a <b>database</b>. A database keeps data in <b>tables</b>, like Excel sheets with rows and columns. With SQL you can <b>see</b>, <b>add</b>, <b>change</b> and <b>remove</b> that data.</p>
      <pre>SELECT name FROM students WHERE dept = &apos;CSE&apos;;</pre>
      <p>In plain words: &quot;show me the names of students in CSE&quot;.</p>
      <h2>Where is it used?</h2>
      <div className="cm-table-wrap"><table className="cm-tbl"><thead><tr><th scope="col">When you...</th><th scope="col">SQL behind it</th></tr></thead>
        <tbody>{REAL_LIFE.apps.map(([a, b]) => <tr key={a}><td>{a}</td><td>{b}</td></tr>)}</tbody></table></div>
      <h2>Why learn it?</h2>
      <ul className="cm-read-list">
        <li><b>Jobs:</b> data analyst, backend developer, software tester, data scientist and business analyst roles ask for SQL.</li>
        <li><b>Placements:</b> SQL questions appear in most company tests and interviews.</li>
        <li><b>Easy to start:</b> it reads almost like English. You write your first query today.</li>
      </ul>
      <h2>The databases you will practise on</h2>
      <p>Every question uses one of seven ready databases, so you practise on data that looks like real work, not the same table again and again.</p>
      <div className="cm-table-wrap"><table className="cm-tbl"><thead><tr><th scope="col">Database</th><th scope="col">Tables</th><th scope="col">Chapters</th></tr></thead>
        <tbody>{REAL_LIFE.dbs.map(([id, desc, tables]) => <tr key={id}><td><b>{DB_NAMES[id] || id}</b><div className="cm-mut cm-xs">{desc}</div></td><td>{tables}</td><td>{chaptersOf(id)}</td></tr>)}</tbody></table></div>
      <div className="cm-callout"><b>What you will learn in this course</b><br />{order.chapters.map((c) => `Chapter ${c.n}: ${c.title}`).join(' · ')}</div>
      <EndMark markGate={markGate} />
    </article>
  );
}

function Syllabus({ order, markGate }) {
  const lessons = order.chapters.reduce((n, c) => n + c.lessons.length, 0);
  return (
    <article className="cm-card cm-read cm-syllabus" data-testid="cm-syllabus">
      <h1>Course syllabus</h1>
      <p>{order.chapters.length} chapters, {lessons} lessons, then the course exam. Each lesson has a video, cheat sheet, MCQ practice, coding practice and an assignment. Each chapter ends with a grand assignment and a chapter quiz.</p>
      <p className="cm-mut cm-small"><span className="cm-badge cm-badge-new">New</span> new lesson &nbsp; <span className="cm-badge cm-badge-moved">Moved</span> moved from another chapter so nothing is used before it is taught</p>
      {order.chapters.map((c) => (
        <section key={c.n} data-testid={`cm-syl-ch-${c.n}`}>
          <h2>Chapter {c.n}: {c.title} <span className="cm-mut cm-syl-db">· {dbNames(c.db) || 'database to be added'}</span></h2>
          <ol className="cm-syl-lessons">
            {c.lessons.map((l) => <li key={l.id}><span className="cm-syl-n">{l.display}</span>{l.title}<Badge b={l.badge} /></li>)}
          </ol>
        </section>
      ))}
      <section data-testid="cm-syl-exam">
        <h2>Course exam</h2>
        <p>A timed paper, pass mark 85%, 3 tries with a 24-hour wait. Opens only after every chapter is done. Pass it to get your certificate.</p>
      </section>
      <EndMark markGate={markGate} />
    </article>
  );
}

/** A small table of rows by the course's number rule (9.0 in a REAL column, NULL for no value). */
function Rows({ columns, rows, label }) {
  const real = realColumns(columns, rows);
  return (
    <table className="cm-tbl" aria-label={label}><thead><tr>{columns.map((n, j) => <th key={`${n}${j}`} scope="col">{n}</th>)}</tr></thead>
      <tbody>{rows.map((r, k) => <tr key={k}>{r.map((v, j) => <td key={j}>{cellText(v, real[j])}</td>)}</tr>)}</tbody></table>
  );
}

/** What a cheat sheet query returns on the lesson's database (written by scripts/sqlcourse-cheats.mjs, checked by
 *  lib/sqlcourse/content.test.js): every row, in the order SQLite gives them. */
function QueryResult({ result, db }) {
  const n = result.total;
  const head = `Result on the ${db ? `${db} database` : 'lesson database'}: ${n} ${n === 1 ? 'row' : 'rows'}`;
  return (
    <div className="cm-cheat-res" data-testid="cm-cheat-result">
      <div className="cm-mut cm-small">{head}{n > result.rows.length ? ` (the first ${result.rows.length} shown)` : ''}</div>
      {result.rows.length > 0 && <div className="cm-read-table" tabIndex={0} role="region" aria-label={head}><Rows columns={result.columns} rows={result.rows} label={head} /></div>}
    </div>
  );
}

/** A lesson's Cheat sheet as a reading card: the lesson's name, its key points, the syntax with a note and the rows it
 *  returns under each, a few sample rows of the lesson's tables and the common mistakes with what to do instead. */
function Cheat({ lesson, sheet, markGate }) {
  const tables = (lesson.tables || []).slice(0, 3);
  const db = DB_NAMES[LESSON_DB[lesson.id]] || '';
  return (
    <article className="cm-card cm-read" data-testid="cm-cheat">
      <h1>{lesson.title}</h1>
      {(sheet.keyPoints || []).length > 0 && <ul className="cm-read-list">{sheet.keyPoints.map((x) => <li key={x}>{x}</li>)}</ul>}
      {(sheet.syntax || []).map((x) => (
        <div key={x.code}><pre>{x.code}</pre>{x.note && <p className="cm-mut cm-small">{x.note}</p>}{x.result && <QueryResult result={x.result} db={db} />}</div>
      ))}
      {tables.length > 0 && (
        <div className="cm-read-tables" data-testid="cm-cheat-samples">
          {tables.map((tb) => (
            <div key={tb.name} className="cm-read-table">
              <div className="cm-mut cm-mono">{tb.name}: sample rows</div>
              <Rows columns={tb.columns.map(([n]) => n)} rows={tb.rows.slice(0, 6)} label={`Sample rows of ${tb.name}`} />
            </div>
          ))}
        </div>
      )}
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

function Introduction({ item, items, order, course, lr, markGate }) {
  const t = useStepT();
  const navigate = useNavigate();
  const [intro, setIntro] = useState(undefined);
  useEffect(() => { let on = true; loadIntro(course.id, item.chapterId).then((x) => on && setIntro(x || null), () => on && setIntro(null)); return () => { on = false; }; }, [course.id, item.chapterId]);
  const ch = order.chapters.find((c) => c.n === item.chapter);
  const chapter = { id: item.chapterId, n: item.chapter, title: ch?.title || '', quiz: null, lessons: (ch?.lessons || []).map((l, k) => ({ id: l.id, n: k + 1, title: l.title, live: true })) };
  const [pdf, download] = useTopicPdf(intro, course, chapter);
  if (intro === undefined) return <div className="cm-wait" aria-busy="true" />;
  const start = async () => {
    markIntro(item.chapter);
    await lr?.markRead?.(['topic']);
    const next = nextItem(items, item.key);
    if (next) navigate(next.path);
  };
  if (intro) {
    return (
      <article className="cm-card cm-read cm-read-wide" data-testid="cm-intro">
        <h1>{intro.name}</h1>
        <TopicIntroBody intro={intro} chapter={chapter} onStart={start} onPdf={download} pdf={pdf} quiz t={t} />
        <EndMark markGate={markGate} />
      </article>
    );
  }
  return (
    <article className="cm-card cm-read" data-testid="cm-intro">
      <h1>{item.title}</h1>
      <section>
        <h2 className="cm-h2">In this chapter</h2>
        <ol className="cm-syl-lessons">{(ch?.lessons || []).map((l) => <li key={l.id}><span className="cm-syl-n">{l.display}</span><span>{l.title}</span>{l.badge && <span className={`cm-badge cm-badge-${l.badge}`}>{BADGE[l.badge]}</span>}</li>)}</ol>
        <p className="small muted">Database: {dbNames(ch?.db) || 'to be added'}. The chapter ends with a Grand assignment and a Chapter quiz.</p>
      </section>
      <EndMark markGate={markGate} />
    </article>
  );
}

export default function ReadingScreen(props) {
  const { item, order, lr, markGate } = props;
  if (item.screen === 'syllabus') return <Syllabus order={order} markGate={markGate} />;
  if (item.screen === 'intro') return <Introduction {...props} />;
  if (item.kind === 'start') return <RealLife item={item} order={order} markGate={markGate} />;
  // a lesson's Cheat sheet
  if (lr?.data === undefined) return <div className="cm-wait" aria-busy="true" />;
  const sheet = lr.data?.extras?.cheatSheet;
  if (!lr.data?.lesson || !sheet) return <div className="cm-card cm-reading" role="status" data-testid="cm-soon">The cheat sheet for this lesson is coming soon.</div>;
  return <Cheat lesson={lr.data.lesson} sheet={sheet} markGate={markGate} />;
}
