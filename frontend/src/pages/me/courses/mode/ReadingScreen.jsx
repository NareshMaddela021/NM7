// SQL course mode (PR CM1), screen b) Cheat sheet and readings, in a centred reading card:
//   Cheat sheet          the lesson's cheat sheet (CheatSheet.jsx, with Download PDF)
//   Introduction         the chapter's topic intro (Intros.jsx TopicIntroBody); a chapter without one shows its
//                        lessons, its database and what it ends with
//   SQL in real life     the Start here reading (CM3 may give its words as item.sections; these stand in until then)
//   Course syllabus      every chapter and lesson in the course order, with New / Moved badges, each chapter's
//                        database and the exam rules (worked out from the order, so it follows CM3's order.json)
// Mark as complete is in the bottom bar (CourseMode.jsx).
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useStepT } from '../../../../lib/lessons/stepStrings';
import { loadIntro } from '../../../../lib/lessons/extras/intros';
import CheatSheet from '../CheatSheet';
import { TopicIntroBody, useTopicPdf } from '../Intros';
import { DB_NAMES } from './sources';
import { nextItem } from './items';
import { markIntro } from './localStore';

const BADGE = { new: 'New', moved: 'Moved' };
const dbNames = (ids) => (ids || []).map((d) => DB_NAMES[d] || d).join(', ');

/** The Start here reading, "SQL in real life". */
export const REAL_LIFE = {
  what: 'SQL (Structured Query Language) is how you ask a database a question. A database keeps information in tables, like a sheet with rows and columns, and SQL picks out exactly the rows and columns you need.',
  apps: [
    ['Food delivery', 'Restaurants, menu items, your orders and the rider on the way'],
    ['Bank', 'Your accounts, every transaction and your loans'],
    ['Train tickets', 'Trains, seats, bookings and waiting lists'],
    ['Social media', 'Users, posts, likes and followers'],
    ['College results', 'Students, subjects and marks'],
  ],
  why: [
    'Almost every company keeps its data in a database, so SQL is asked for in jobs from data analyst to software developer.',
    'Placement tests and interviews often have SQL questions.',
    'It is short and readable: a few words like SELECT, FROM and WHERE already answer real questions.',
  ],
  dbs: [
    ['College', 'students, marks, departments, courses'],
    ['Hospital', 'patients, doctors, appointments, admissions'],
    ['Company', 'employees and their managers, departments, salaries, projects'],
    ['Online shop', 'customers, products, orders, order items'],
    ['Bank', 'customers, accounts, transactions, loans'],
    ['Food delivery', 'restaurants, menu items, deliveries, riders'],
    ['Cricket league', 'teams, players, matches, scores'],
  ],
};

function RealLife({ item, order }) {
  if (Array.isArray(item.sections) && item.sections.length) {
    return (
      <article className="cm-card cm-reading" data-testid="cm-real-life">
        {item.sections.map((s) => (
          <section key={s.title} className="cm-sec">
            <h2 className="cm-h2">{s.title}</h2>
            {(Array.isArray(s.text) ? s.text : [s.text]).filter(Boolean).map((p) => <p key={p}>{p}</p>)}
          </section>
        ))}
      </article>
    );
  }
  return (
    <article className="cm-card cm-reading" data-testid="cm-real-life">
      <section className="cm-sec"><h2 className="cm-h2">What SQL is</h2><p>{REAL_LIFE.what}</p></section>
      <section className="cm-sec">
        <h2 className="cm-h2">SQL in the apps you use every day</h2>
        <div className="cm-table-wrap"><table className="cm-table"><thead><tr><th scope="col">App</th><th scope="col">What its database keeps</th></tr></thead>
          <tbody>{REAL_LIFE.apps.map(([a, b]) => <tr key={a}><td>{a}</td><td>{b}</td></tr>)}</tbody></table></div>
      </section>
      <section className="cm-sec"><h2 className="cm-h2">Why learn it</h2><ul>{REAL_LIFE.why.map((w) => <li key={w}>{w}</li>)}</ul></section>
      <section className="cm-sec">
        <h2 className="cm-h2">The databases you will practise on</h2>
        <div className="cm-table-wrap"><table className="cm-table"><thead><tr><th scope="col">Database</th><th scope="col">Its tables</th></tr></thead>
          <tbody>{REAL_LIFE.dbs.map(([a, b]) => <tr key={a}><td>{a}</td><td>{b}</td></tr>)}</tbody></table></div>
      </section>
      <section className="cm-sec">
        <h2 className="cm-h2">The chapters</h2>
        <ol className="cm-chapters">{order.chapters.map((c) => <li key={c.n}>Chapter {c.n}: {c.title}</li>)}</ol>
      </section>
    </article>
  );
}

function Syllabus({ order }) {
  return (
    <article className="cm-card cm-reading cm-syllabus" data-testid="cm-syllabus">
      <p className="small muted">Every chapter and lesson in order. New: a lesson added in this version. Moved: a lesson that now sits in a different chapter.</p>
      {order.chapters.map((c) => (
        <section key={c.n} className="cm-sec" data-testid={`cm-syl-ch-${c.n}`}>
          <h2 className="cm-h2">Chapter {c.n}: {c.title}</h2>
          <span className="small muted">Database: {dbNames(c.db) || 'to be added'}</span>
          <ol className="cm-syl-lessons">
            {c.lessons.map((l) => (
              <li key={l.id}><span className="cm-syl-n">{l.display}</span><span>{l.title}</span>{l.badge && <span className={`cm-badge cm-badge-${l.badge}`}>{BADGE[l.badge]}</span>}</li>
            ))}
            <li><span className="cm-syl-n" /><span>Grand assignment and Chapter quiz</span></li>
          </ol>
        </section>
      ))}
      <section className="cm-sec" data-testid="cm-syl-exam">
        <h2 className="cm-h2">Course exam</h2>
        <ul>
          <li>It opens once every chapter is complete.</li>
          <li>Multiple choice and practical SQL questions, with a time limit shown before you start.</li>
          <li>Pass with 85% or more to earn the course certificate. You get 3 tries, 24 hours apart.</li>
        </ul>
      </section>
    </article>
  );
}

function Introduction({ item, items, order, course, lr }) {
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
      <div className="cm-reading-wide" data-testid="cm-intro">
        <h2 className="cm-h2 cm-intro-name">{intro.name}</h2>
        <TopicIntroBody intro={intro} chapter={chapter} onStart={start} onPdf={download} pdf={pdf} quiz t={t} />
      </div>
    );
  }
  return (
    <article className="cm-card cm-reading" data-testid="cm-intro">
      <section className="cm-sec">
        <h2 className="cm-h2">In this chapter</h2>
        <ol className="cm-syl-lessons">{(ch?.lessons || []).map((l) => <li key={l.id}><span className="cm-syl-n">{l.display}</span><span>{l.title}</span>{l.badge && <span className={`cm-badge cm-badge-${l.badge}`}>{BADGE[l.badge]}</span>}</li>)}</ol>
        <p className="small muted">Database: {dbNames(ch?.db) || 'to be added'}. The chapter ends with a Grand assignment and a Chapter quiz.</p>
      </section>
    </article>
  );
}

export default function ReadingScreen(props) {
  const { item, order, course, lr } = props;
  const t = useStepT();
  if (item.screen === 'syllabus') return <Syllabus order={order} />;
  if (item.screen === 'intro') return <Introduction {...props} />;
  if (item.kind === 'start') return <RealLife item={item} order={order} />;
  // a lesson's Cheat sheet
  if (lr?.data === undefined) return <div className="cm-wait" aria-busy="true" />;
  const sheet = lr.data?.extras?.cheatSheet;
  if (!lr.data?.lesson || !sheet) return <div className="cm-card cm-reading" role="status" data-testid="cm-soon">The cheat sheet for this lesson is coming soon.</div>;
  return <div className="cm-reading-wide" data-testid="cm-cheat"><CheatSheet lesson={lr.data.lesson} course={course} sheet={sheet} t={t} /></div>;
}
