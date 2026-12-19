// nm7 Courses, the DSA course's extras loaders (one per lesson, 109 when every chapter is written). They are a chunk of
// their own, loaded with the first DSA lesson's extras (index.js loadExtras), so the lesson page of every course does
// not carry them (scripts/simple-budget.mjs, the lesson page budget).
export const DSA_FILES = import.meta.glob('../../../content/courses/dsa/extras/*.json', { import: 'default' });
