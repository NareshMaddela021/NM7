// nm7 Courses, PR L2: the words of the lesson page's side playground (PlaygroundPanel.jsx usePgT, pg/). They load with
// the lesson page only, not with every Courses page. Telugu and Hindi are drafts for the main labels only (the rest falls back to
// English) and NEED NATIVE REVIEW; like the rest of the Courses pages they show only while Admin -> Settings -> "Show
// Telugu and Hindi" is on (off by default).
export const PLAYGROUND_STRINGS = {
  en: {
    'pg.title': 'Playground',
    'pg.lesson': 'Lesson',
    'pg.show': 'Show playground',
    'pg.hide': 'Hide playground',
    'pg.tabs': 'Lesson or playground',
    'pg.resize': 'Drag to change the playground width',
    'pg.sql': 'SQL editor on this lesson\'s tables. Try anything: nothing here is checked or saved.',
    'pg.code': 'Write and run Python or JavaScript in this browser. Nothing here is checked or saved.',
    'pg.excel': 'This lesson\'s sheet. Click a cell, type a value or a formula, press Enter. Nothing here is checked or saved.',
    'pg.web': 'Send any request to nm7\'s practice API. Nothing here is checked.',
    'pg.git': 'A safe practice terminal, starting where this lesson\'s Try it starts. Nothing here is checked or saved.',
    'pg.run': 'Run',
    'pg.lang': 'Language',
    'pg.output': 'Output',
    'pg.noOutput': 'Run your code to see what it prints.',
    'pg.printedNothing': '(nothing was printed)',
    'pg.input': 'Input (optional)',
    'pg.tables': 'This lesson\'s tables',
    'pg.result': 'Result',
    'pg.resultEmpty': 'Run a query to see its rows here.',
    'pg.reset': 'Start again',
    'pg.cell': 'Cell {c}',
    'pg.enter': 'Enter',
    'pg.value': 'Value or formula for {c}',
  },
  te: {
    'pg.title': 'ప్లేగ్రౌండ్',
    'pg.lesson': 'పాఠం',
    'pg.show': 'ప్లేగ్రౌండ్ చూపించండి',
    'pg.hide': 'ప్లేగ్రౌండ్ దాచండి',
  },
  hi: {
    'pg.title': 'प्लेग्राउंड',
    'pg.lesson': 'पाठ',
    'pg.show': 'प्लेग्राउंड दिखाएं',
    'pg.hide': 'प्लेग्राउंड छिपाएं',
  },
};
