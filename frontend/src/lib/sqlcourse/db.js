// SQL course (course mode, PR CM2): the 7 sample databases. Each one is content/sqlcourse/db/<id>.sql (CREATE TABLE +
// INSERT, SQLite) and <id>.meta.json (title, description, plain rules, tables with their columns and keys, and the
// links between tables), built by scripts/sqlcourse/build_dbs.py. The files load only when a page asks for them, so
// no page carries a database it does not show. chapters.json says which databases each chapter practises on.
import CHAPTERS from '../../content/sqlcourse/db/chapters.json';

const SQL_FILES = import.meta.glob('../../content/sqlcourse/db/*.sql', { query: '?raw', import: 'default' });
const META_FILES = import.meta.glob('../../content/sqlcourse/db/*.meta.json', { import: 'default' });

export const DB_IDS = ['college', 'hospital', 'company', 'shop', 'bank', 'food', 'cricket'];
export const isDbId = (id) => DB_IDS.includes(id);
/** The databases' titles (the same as each meta's title), for labels shown before a meta loads. */
export const DB_TITLES = { college: 'College', hospital: 'Hospital', company: 'Company', shop: 'Online shop', bank: 'Bank', food: 'Food delivery', cricket: 'Cricket league' };

const cache = new Map();
function load(files, path, key) {
  if (!files[path]) return Promise.reject(new Error(`No sample database called ${key.split(':')[1]}`));
  if (!cache.has(key)) cache.set(key, files[path]().catch((e) => { cache.delete(key); throw e; }));
  return cache.get(key);
}

/** The meta of one database (no rows): { id, title, description, rules, tables, links }. */
export const loadMeta = (dbId) => load(META_FILES, `../../content/sqlcourse/db/${dbId}.meta.json`, `meta:${dbId}`);

/** The SQL that builds one database with its sample rows: run it on an empty SQLite database. */
export const loadSql = (dbId) => load(SQL_FILES, `../../content/sqlcourse/db/${dbId}.sql`, `sql:${dbId}`);

/** One database: { sql, meta }. */
export async function loadDb(dbId) {
  const [sql, meta] = await Promise.all([loadSql(dbId), loadMeta(dbId)]);
  return { sql, meta };
}

/** The database ids a chapter (1-10) practises on, in order; [] for anything else. */
export const dbsForChapter = (n) => [...(CHAPTERS[String(n)] || [])];

/** Reset DB: a fresh copy of the sample data. The sample .sql is never changed, so the fresh copy is simply the
 *  original file; every run builds a new in-memory database from it. */
export const freshSql = (dbId) => loadSql(dbId);

/** A practice database that keeps the student's own changes (INSERT, UPDATE, CREATE TABLE ...) between runs, until
 *  Reset DB. setup() is the SQL to build it now: the sample data, then every kept change in order.
 *    const box = makeSandbox('company'); box.keep('DELETE FROM salaries;'); await box.setup(); box.reset();
 *  onChange(fn) is told after each keep and reset (for a Show tables panel to reload its rows). */
export function makeSandbox(dbId) {
  let changes = [];
  const subs = new Set();
  const tell = () => subs.forEach((fn) => fn(changes.length));
  return {
    dbId,
    get changed() { return changes.length > 0; },
    get version() { return changes.length; },
    async setup() {
      const sql = await loadSql(dbId);
      return changes.length ? `${sql}\n${changes.join('\n')}` : sql;
    },
    keep(sql) {
      const text = String(sql || '').trim();
      if (!text) return;
      changes = [...changes, /;\s*$/.test(text) ? text : `${text};`];
      tell();
    },
    reset() {
      changes = [];
      tell();
    },
    onChange(fn) { subs.add(fn); return () => subs.delete(fn); },
  };
}

/** The links of a database grouped by the pair of tables they join: [{ from, to, cols:[[fromCol, toCol]], self }].
 *  from is the table holding the foreign key (the "many" side), to the table it points at (the "one" side). */
export function tableLinks(meta) {
  const out = new Map();
  for (const l of meta?.links || []) {
    const [ft, fc] = l.from.split('.');
    const [tt, tc] = l.to.split('.');
    const key = `${ft}>${tt}`;
    if (!out.has(key)) out.set(key, { from: ft, to: tt, cols: [], self: ft === tt });
    out.get(key).cols.push([fc, tc]);
  }
  return [...out.values()];
}
