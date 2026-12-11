// nm7 Courses, Git and GitHub basics: the simulated Git (model.js), its diffs (diff.js), the practice GitHub (hub.js),
// the graph layout (graph.js) and the task checks (tasks.js). Pure data, no real Git and no network.
import { describe, expect, it } from 'vitest';
import { diff3, lineDiff } from './diff';
import { layout } from './graph';
import { HUB_ADDRESS, createRepo, canMerge, hubCommit, hubRepo, hubUrl, liveSite, mergePr, newHub, openPr, parseHubUrl, reviewPr, reviewStatus } from './hub';
import { currentBranch, headId, history, newWorld, run, runAll, status, words } from './model';
import { ask, check, hintFor, playTask, setupWorld, trackerOf } from './tasks';

const go = (world, lines) => runAll(world, lines).world;
const last = (world, line) => run(world, line);
const PAGE = '<h1>Asha</h1>\n<p>Student</p>';

describe('the shell', () => {
  it('splits words with quotes and redirects', () => {
    expect(words('git commit -m "Add the page"')).toEqual(['git', 'commit', '-m', 'Add the page']);
    expect(words("echo 'hi there' >> notes.txt")).toEqual(['echo', 'hi there', '>>', 'notes.txt']);
    expect(words('echo "x">a.txt')).toEqual(['echo', 'x', '>', 'a.txt']);
    expect(words('echo "open')).toBeNull();
  });
  it('lists, writes and reads files', () => {
    let w = newWorld({ files: { 'a.txt': 'one' } });
    w = go(w, ['echo "two" >> a.txt', 'echo "<h1>Hi</h1>" > index.html', 'touch b.txt']);
    expect(w.repo.files).toEqual({ 'a.txt': 'one\ntwo', 'index.html': '<h1>Hi</h1>', 'b.txt': '' });
    expect(last(w, 'ls').lines[0]).toBe('a.txt  b.txt  index.html');
    expect(last(w, 'cat a.txt').lines).toEqual(['one', 'two']);
    expect(last(w, 'cat nope.txt').tone).toBe('err');
    expect(last(w, 'python').code).toBe('unknown');
  });
});

describe('a first repository', () => {
  it('git needs git init first, with a helpful error', () => {
    const r = last(newWorld(), 'git status');
    expect(r.tone).toBe('err');
    expect(r.code).toBe('no-repo');
    expect(r.lines[0]).toContain('git init');
  });
  it('init, add, commit, status and log', () => {
    let w = go(newWorld({ files: { 'index.html': PAGE } }), ['git init']);
    expect(status(w.repo).untracked).toEqual(['index.html']);
    expect(last(w, 'git commit -m "x"').code).toBe('nothing-staged');
    w = go(w, ['git add index.html']);
    expect(status(w.repo).staged).toEqual([{ path: 'index.html', kind: 'new file' }]);
    expect(last(w, 'git commit').code).toBe('no-message');
    const r = last(w, 'git commit -m "Add home page"');
    expect(r.tone).toBe('ok');
    expect(r.lines[0]).toMatch(/^\[main \(root-commit\) [0-9a-f]{7}\] Add home page$/);
    w = r.world;
    expect(last(w, 'git status').lines).toContain('nothing to commit, working tree clean');
    expect(last(w, 'git log --oneline').lines[0]).toMatch(/^[0-9a-f]{7} \(HEAD -> main\) Add home page$/);
    expect(last(w, 'git commit -m "again"').code).toBe('nothing-to-commit');
  });
  it('the same commands always make the same commit ids', () => {
    const a = go(newWorld({ files: { 'a.txt': '1' } }), ['git init', 'git add .', 'git commit -m "One"']);
    const b = go(newWorld({ files: { 'a.txt': '1' } }), ['git init', 'git add .', 'git commit -m "One"']);
    expect(headId(a.repo)).toBe(headId(b.repo));
  });
  it('diff shows added and removed lines, staged or not', () => {
    let w = go(newWorld({ files: { 'index.html': PAGE } }), ['git init', 'git add .', 'git commit -m "One"', 'echo "<p>Python</p>" >> index.html']);
    expect(last(w, 'git diff').lines).toEqual(['diff --git a/index.html b/index.html', '+<p>Python</p>']);
    w = go(w, ['git add index.html']);
    expect(last(w, 'git diff').lines[0]).toContain('no unstaged changes');
    expect(last(w, 'git diff --staged').lines).toContain('+<p>Python</p>');
  });
  it('restore and reset --soft go back', () => {
    let w = go(newWorld({ files: { 'a.txt': 'one' } }), ['git init', 'git add .', 'git commit -m "One"', 'echo "oops" > a.txt']);
    w = go(w, ['git restore a.txt']);
    expect(w.repo.files['a.txt']).toBe('one');
    w = go(w, ['echo "two" >> a.txt', 'git add a.txt', 'git restore --staged a.txt']);
    expect(status(w.repo).changed).toHaveLength(1);
    w = go(w, ['git add .', 'git commit -m "Two"', 'git reset --soft HEAD~1']);
    expect(history(w.repo)).toHaveLength(1);
    expect(status(w.repo).staged).toEqual([{ path: 'a.txt', kind: 'modified' }]);
    expect(w.repo.files['a.txt']).toBe('one\ntwo');
  });
});

describe('branches and merges', () => {
  const base = () => go(newWorld({ files: { 'index.html': PAGE } }), ['git init', 'git add .', 'git commit -m "Home page"']);
  it('a branch needs a first commit; switch and checkout -b move HEAD', () => {
    const empty = go(newWorld({ files: { 'a.txt': '1' } }), ['git init']);
    expect(last(empty, 'git branch feature').lines[0]).toContain('first commit');
    let w = go(base(), ['git switch -c contact']);
    expect(currentBranch(w.repo)).toBe('contact');
    w = go(w, ['git switch main', 'git checkout -b about']);
    expect(currentBranch(w.repo)).toBe('about');
    expect(last(w, 'git branch').lines).toEqual(['* about', '  contact', '  main']);
    expect(last(w, 'git switch nope').code).toBe('no-branch');
  });
  it('switching refuses to throw away uncommitted work it would overwrite', () => {
    let w = go(base(), ['git switch -c contact', 'echo "<p>Mail</p>" >> index.html', 'git commit -am "Contact"', 'echo "x" >> index.html']);
    expect(last(w, 'git switch main').code).toBe('dirty');
    w = go(w, ['git restore index.html', 'git switch main']);
    expect(w.repo.files['index.html']).toBe(PAGE);
  });
  it('fast-forward, merge commit and conflict with markers', () => {
    let w = go(base(), ['git switch -c contact', 'echo "<p>Mail</p>" >> index.html', 'git commit -am "Add contact"', 'git switch main', 'git merge contact']);
    expect(w.repo.branches.main).toBe(w.repo.branches.contact);
    expect(w.repo.files['index.html']).toContain('Mail');
    // two sides, different lines: a merge commit
    w = go(base(), ['git switch -c contact', 'echo "<p>Mail</p>" >> index.html', 'git commit -am "Add contact"', 'git switch main', 'echo "<h2>Hello</h2>" > top.txt', 'git add .', 'git commit -m "Top"', 'git merge contact']);
    expect(w.repo.commits[headId(w.repo)].parents).toHaveLength(2);
    expect(ask(w, 'merge')).toBe('yes');
    // the same line on both sides: a conflict
    w = go(base(), ['git switch -c blue', 'echo "<h1>Asha K</h1>\n<p>Student</p>" > index.html', 'git commit -am "Full name"', 'git switch main', 'echo "<h1>Asha Rao</h1>\n<p>Student</p>" > index.html', 'git commit -am "Surname"']);
    const r = last(w, 'git merge blue');
    expect(r.code).toBe('conflict');
    w = r.world;
    expect(w.repo.files['index.html']).toBe('<<<<<<< main\n<h1>Asha Rao</h1>\n=======\n<h1>Asha K</h1>\n>>>>>>> blue\n<p>Student</p>');
    expect(last(w, 'git commit -m "x"').code).toBe('unmerged');
    expect(last(w, 'git add index.html').code).toBe('markers');
    w = go(w, ['echo "<h1>Asha K Rao</h1>\n<p>Student</p>" > index.html', 'git add index.html', 'git commit -m "Merge blue"']);
    expect(w.repo.merging).toBeNull();
    expect(w.repo.commits[headId(w.repo)].parents).toHaveLength(2);
    expect(last(base(), 'git merge main').code).toBe('self-merge');
  });
  it('merge --abort puts things back', () => {
    let w = go(base(), ['git switch -c b', 'echo "B" > index.html', 'git commit -am "B"', 'git switch main', 'echo "A" > index.html', 'git commit -am "A"', 'git merge b']);
    w = go(w, ['git merge --abort']);
    expect(w.repo.merging).toBeNull();
    expect(w.repo.files['index.html']).toBe('A');
  });
  it('committing on main warns when the task says branch first (the common mistake)', () => {
    const w = go(base(), ['echo "x" >> index.html', 'git add .']);
    const r = run(w, 'git commit -m "Quick fix"', { branchFirst: true });
    expect(r.code).toBe('main-commit');
    expect(r.lines.join(' ')).toContain('common mistake');
  });
  it('the graph puts commits in their branch lane, with the HEAD tag and merge lines', () => {
    const w = go(base(), ['git switch -c contact', 'echo "<p>Mail</p>" >> index.html', 'git commit -am "Add contact"', 'git switch main', 'echo "t" > top.txt', 'git add .', 'git commit -m "Top"', 'git merge contact']);
    const g = layout(w.repo);
    expect(g.lanes.map((l) => l.name)).toEqual(['main', 'contact']);
    expect(g.nodes).toHaveLength(4);
    expect(g.nodes[1].lane).toBe('contact');
    const m = g.nodes[3];
    expect(m.merge && m.head).toBe(true);
    expect(m.refs[0]).toMatchObject({ name: 'main', current: true });
    expect(g.edges.filter((e) => e.merge)).toHaveLength(1);
  });
});

describe('diff3', () => {
  it('takes each side\'s own change and marks a clash', () => {
    expect(diff3('a\nb\nc', 'A\nb\nc', 'a\nb\nC').text).toBe('A\nb\nC');
    expect(lineDiff('a\nb', 'a\nc')).toEqual([{ t: 'a', s: 'same' }, { t: 'b', s: 'del' }, { t: 'c', s: 'add' }]);
    const r = diff3('a', 'x', 'y', 'main', 'b');
    expect(r).toEqual({ conflict: true, text: '<<<<<<< main\nx\n=======\ny\n>>>>>>> b' });
  });
});

describe('the practice GitHub', () => {
  const hubWorld = () => {
    const hub = newHub({ user: 'you' });
    createRepo(hub, { name: 'portfolio', site: true });
    return go(newWorld({ files: { 'index.html': PAGE }, hub }), ['git init', 'git add .', 'git commit -m "Home page"']);
  };
  it('reads only practice addresses', () => {
    expect(parseHubUrl(hubUrl('you', 'portfolio'))).toEqual({ owner: 'you', repo: 'portfolio' });
    expect(parseHubUrl('https://example.org/you/portfolio.git')).toBeNull();
    expect(last(hubWorld(), 'git remote add origin https://example.org/x.git').code).toBe('bad-url');
  });
  it('push, live site, pull a teammate\'s commit, reject a stale push', () => {
    let w = go(hubWorld(), [`git remote add origin ${hubUrl('you', 'portfolio')}`]);
    expect(last(w, 'git push').code).toBe('no-upstream');
    w = go(w, ['git push -u origin main']);
    const r0 = hubRepo(w.hub, 'you', 'portfolio');
    expect(r0.branches.main).toBe(w.repo.branches.main);
    expect(liveSite(r0)).toBe('Asha\nStudent');
    expect(check(w, { pushed: 'main' })).toBe(true);
    expect(ask(w, 'hubcommits')).toBe(ask(w, 'commits'));
    hubCommit(w.hub, 'you', 'portfolio', 'main', { by: 'Ravi', msg: 'Add footer', files: { 'footer.txt': 'Made in Hyderabad' } });
    w = go(w, ['echo "<p>New</p>" >> index.html', 'git commit -am "More"']);
    expect(last(w, 'git push').code).toBe('rejected');
    w = go(w, ['git pull', 'git push']);
    expect(w.repo.files['footer.txt']).toBe('Made in Hyderabad');
    expect(check(w, { pushed: 'main' })).toBe(true);
    expect(last(w, 'git status').lines[1]).toContain('up to date');
  });
  it('clone, pull request with review, merge on the hub', () => {
    const hub = newHub({ user: 'you', repos: [{ name: 'notes', files: { 'README.md': '# Notes' }, script: [{ on: 'pr-open', review: { by: 'Ravi', state: 'changes', text: 'Add a title' } }, { on: 'pr-update', review: { by: 'Ravi', state: 'approve', text: 'Looks good' } }] }] });
    let w = go(newWorld({ hub }), [`git clone ${hubUrl('you', 'notes')}`]);
    expect(w.repo.files['README.md']).toBe('# Notes');
    w = go(w, ['git switch -c day1', 'echo "Day 1" > day1.txt', 'git add .', 'git commit -m "Day 1"', 'git push -u origin day1']);
    const res = openPr(w.hub, 'you', 'notes', { from: 'day1', title: 'Day 1 notes' });
    expect(res.ok).toBe(true);
    expect(reviewStatus(res.pr)).toBe('changes');
    expect(reviewPr(w.hub, 'you', 'notes', 1, { state: 'approve' }).error).toBe('own-pr');
    w = go(w, ['echo "Title" >> day1.txt', 'git commit -am "Title"', 'git push']);
    expect(reviewStatus(hubRepo(w.hub, 'you', 'notes').prs[0])).toBe('approved');
    expect(canMerge(hubRepo(w.hub, 'you', 'notes'), res.pr).ok).toBe(true);
    expect(mergePr(w.hub, 'you', 'notes', 1).ok).toBe(true);
    expect(check(w, { pr: { state: 'merged' } })).toBe(true);
    w = go(w, ['git switch main', 'git pull']);
    expect(w.repo.files['day1.txt']).toBe('Day 1\nTitle');
  });
});

describe('tasks', () => {
  const task = {
    start: { files: { 'index.html': PAGE }, run: ['git init'] },
    goals: [{ text: 'Stage the page', check: { tracked: 'index.html' } }, { text: 'Save it', check: { commits: 1 } }],
    hints: [{ when: { code: 'nothing-staged' }, text: 'Stage first' }, { when: { code: 'no-message' }, text: 'Add -m' }],
    hint: 'Look at git status',
  };
  it('judges goals and gives the hint for the last mistake', () => {
    let p = playTask(task, ['git commit -m "x"']);
    expect(hintFor(task, p.world, p.ctx)).toBe('Stage first');
    p = playTask(task, ['git add .', 'git commit -m "Add page"']);
    expect(check(p.world, task.goals[1].check, p.ctx)).toBe(true);
    expect(trackerOf(p.world, { site: true })).toMatchObject({ head: 'main', commits: 1, site: 'Asha\nStudent' });
  });
});

describe('practice GitHub events in lessons', () => {
  it('a teammate commit, a pull request and its merge run as items', async () => {
    const { hubDo, runItem } = await import('./model');
    const hub = newHub({ user: 'you', repos: [{ name: 'site', files: { 'index.html': '<h1>Hi</h1>' } }] });
    let w = newWorld({ hub });
    w = runItem(w, { hub: { do: 'commit', repo: 'you/site', branch: 'footer', by: 'Ravi', msg: 'Add footer', files: { 'f.txt': 'x' } } }).world;
    w = hubDo(w, { do: 'openPr', repo: 'you/site', from: 'footer', title: 'Footer', by: 'Ravi' }).world;
    expect(hubDo(w, { do: 'review', repo: 'you/site', n: 1, by: 'you', state: 'approve' }).ok).toBe(true);
    const r = runItem(w, { hub: { do: 'merge', repo: 'you/site', n: 1 } });
    expect(r.code).toBe('hub');
    expect(hubRepo(r.world.hub, 'you', 'site').prs[0].state).toBe('merged');
    expect(runItem(w, { hub: { do: 'merge', repo: 'nobody/x', n: 1 } }).code).toBe('hub-failed');
  });
});

describe('G2: a start inside a merge conflict, and the practice GitHub asks', () => {
  const files = { 'index.html': '<h1>Asha</h1>\n<p>Bio</p>' };
  const run2 = ['git init', 'git add .', 'git commit -m "Add page"', 'git switch -c bio', 'echo "<h1>Asha</h1>\\n<p>Bio, Hyderabad</p>" > index.html',
    'git commit -am "City"', 'git switch main', 'echo "<h1>Asha</h1>\\n<p>Bio, 8.4 CGPA</p>" > index.html', 'git commit -am "CGPA"'];
  it('start.merge stops on the conflict, and refuses a merge that does not', () => {
    const w = setupWorld({ files, run: run2, merge: 'bio' });
    expect(w.repo.merging.conflicts).toEqual(['index.html']);
    expect(ask(w, 'conflicts')).toBe('1');
    expect(w.repo.last).toBe(null);
    expect(() => setupWorld({ files, run: run2.slice(0, 6), merge: 'main' })).toThrow(/did not stop on a conflict/);
  });
  it('hubcommits, pr, review and prComments read the task\'s repository', () => {
    const hub = { user: 'asha', repos: [{ name: 'site' }] };
    const base = ['git init', 'git add .', 'git commit -m "Add page"', `git remote add origin ${HUB_ADDRESS}asha/site.git`];
    let w = setupWorld({ files, hub, run: base });
    expect([ask(w, 'hubcommits'), ask(w, 'pr'), ask(w, 'review'), ask(w, 'prComments')]).toEqual(['0', 'none', 'no review', '0']);
    w = setupWorld({ files, hub, run: [...base, 'git push -u origin main', 'git switch -c bio', 'echo "x" >> index.html', 'git commit -am "More"',
      'git push -u origin bio', { hub: { do: 'openPr', repo: 'asha/site', from: 'bio', title: 'More' } },
      { hub: { do: 'review', repo: 'asha/site', n: 1, by: 'Ravi', state: 'changes', text: 'Add a line' } },
      { hub: { do: 'comment', repo: 'asha/site', n: 1, by: 'Ravi', text: 'Which year?' } }] });
    expect([ask(w, 'hubcommits'), ask(w, 'pr'), ask(w, 'review'), ask(w, 'prComments')]).toEqual(['1', 'open', 'changes requested', '1']);
    w = runAll(w, [{ hub: { do: 'review', repo: 'asha/site', n: 1, by: 'Ravi', state: 'approve' } }, { hub: { do: 'merge', repo: 'asha/site', n: 1 } }], { strict: true }).world;
    expect([ask(w, 'hubcommits'), ask(w, 'pr'), ask(w, 'review')]).toEqual(['3', 'merged', 'approved']);
  });
});

describe('G2: a check with a branch beside its key', () => {
  it('hubFile and mergeCommit read the named branch, not just whether it exists', () => {
    const hub = { user: 'asha', repos: [{ name: 'site' }] };
    const w = setupWorld({ files: { 'index.html': '<h1>Asha</h1>' }, hub, run: ['git init', 'git add .', 'git commit -m "Add page"',
      `git remote add origin ${HUB_ADDRESS}asha/site.git`, 'git push -u origin main', 'git switch -c bio', 'echo "<p>CGPA</p>" >> index.html',
      'git commit -am "CGPA"'] });
    expect(check(w, { branch: 'bio' })).toBe(true);
    expect(check(w, { hubFile: 'index.html', has: 'CGPA', branch: 'main' })).toBe(false);
    expect(check(w, { hubFile: 'index.html', has: 'Asha', branch: 'main' })).toBe(true);
    expect(check(w, { mergeCommit: true, branch: 'bio' })).toBe(false);
    expect(check(run(w, 'git push -u origin bio').world, { hubFile: 'index.html', has: 'CGPA', branch: 'bio' })).toBe(true);
  });
});
