// nm7 Courses, Git and GitHub basics (G3): the model pieces chapters 8 to 10 need, on the same pure simulated Git:
// .gitignore (status, git add, the file box), git rm --cached, git stash, git rebase, and the practice GitHub profile
// (pinned repositories, bio, About line, profile README, contribution graph, fork). No real Git, no network.
import { describe, expect, it } from 'vitest';
import { PIN_MAX, activeDays, contributions, forkRepo, hubRepo, mdBlocks, newHub, pinRepo, profileReadme, setAbout, setBio, unpinRepo } from './hub';
import { fileState, hubDo, ignoredBy, newWorld, run, runAll, status } from './model';
import { ask, check } from './tasks';

const go = (world, lines) => runAll(world, lines, { strict: true }).world;
const PAGE = '<h1>Asha</h1>';

describe('.gitignore', () => {
  const base = () => go(newWorld({ files: { 'index.html': PAGE, '.env': 'KEY=fake', 'debug.log': 'x', 'node_modules/lib.js': 'y' } }), ['git init']);
  it('hides ignored new files from git status and git add .', () => {
    let w = go(base(), ['echo ".env\\n*.log\\nnode_modules/" > .gitignore']);
    expect(ignoredBy(w.repo, '.env')).toBe('.env');
    expect(ignoredBy(w.repo, 'debug.log')).toBe('*.log');
    expect(ignoredBy(w.repo, 'node_modules/lib.js')).toBe('node_modules/');
    expect(ignoredBy(w.repo, 'index.html')).toBeNull();
    expect(status(w.repo).untracked).toEqual(['.gitignore', 'index.html']);
    expect(fileState(w.repo, '.env')).toBe('ignored');
    w = go(w, ['git add .', 'git commit -m "Add page and ignore list"']);
    expect(Object.keys(w.repo.commits[w.repo.branches.main].tree).sort()).toEqual(['.gitignore', 'index.html']);
    expect(check(w, { ignored: ['.env', 'debug.log'] })).toBe(true);
    expect(ask(w, 'ignored')).toBe('3');
    expect(check(w, { clean: true })).toBe(true);
  });
  it('refuses to add an ignored file by name, with a helpful error', () => {
    const w = go(base(), ['echo ".env" > .gitignore']);
    const r = run(w, 'git add .env');
    expect(r.tone).toBe('err');
    expect(r.code).toBe('ignored');
    expect(r.lines.join(' ')).toContain('.gitignore');
  });
  it('does not untrack a file committed before: git rm --cached does', () => {
    let w = go(base(), ['git add .env index.html', 'git commit -m "Add page"', 'echo ".env" > .gitignore']);
    expect(ask(w, 'tracked:.env')).toBe('yes');
    expect(fileState(w.repo, '.env')).toBe('committed');
    w = go(w, ['git rm --cached .env']);
    expect(w.repo.files['.env']).toBe('KEY=fake');
    expect(status(w.repo).staged).toEqual([{ path: '.env', kind: 'deleted' }]);
    w = go(w, ['git add .gitignore', 'git commit -m "Stop tracking .env"']);
    expect(ask(w, 'tracked:.env')).toBe('no');
    expect(fileState(w.repo, '.env')).toBe('ignored');
    expect(run(w, 'git rm --cached nope.txt').code).toBe('no-path');
    expect(go(w, ['git rm index.html']).repo.files['index.html']).toBeUndefined();
  });
});

describe('git stash', () => {
  const start = () => go(newWorld({ files: { 'index.html': PAGE } }), ['git init', 'git add .', 'git commit -m "Add page"', 'git branch fix']);
  it('shelves changes so you can switch, then brings them back', () => {
    let w = go(start(), ['echo "<p>half done</p>" >> index.html']);
    expect(run(w, 'git switch fix').code).toBe('');
    w = go(w, ['echo "<p>Other</p>" > other.html', 'git add other.html']);
    expect(run(w, 'git stash list').lines).toEqual([]);
    w = go(w, ['git stash']);
    expect(check(w, { clean: true })).toBe(true);
    expect(ask(w, 'stash')).toBe('1');
    expect(run(w, 'git stash list').lines[0]).toBe('stash@{0}: WIP on main: Add page');
    w = go(w, ['git switch fix', 'git switch main', 'git stash pop']);
    expect(w.repo.files['index.html']).toContain('half done');
    expect(w.repo.index['other.html']).toBe('<p>Other</p>');
    expect(ask(w, 'stash')).toBe('0');
  });
  it('says so when there is nothing to save or pop', () => {
    expect(run(start(), 'git stash').code).toBe('no-changes');
    expect(run(start(), 'git stash pop').code).toBe('no-stash');
  });
  it('keeps the stash when popping would clash', () => {
    let w = go(start(), ['echo "<p>A</p>" >> index.html', 'git stash', 'echo "<p>B</p>" >> index.html']);
    const r = run(w, 'git stash pop');
    expect(r.code).toBe('stash-conflict');
    w = r.world;
    expect(ask(w, 'stash')).toBe('1');
  });
});

describe('git rebase', () => {
  const start = () => go(newWorld({ files: { 'index.html': PAGE, 'about.html': '<p>About</p>' } }), [
    'git init', 'git add .', 'git commit -m "Add pages"', 'git switch -c contact', 'echo "<p>Contact</p>" > contact.html',
    'git add .', 'git commit -m "Add contact page"', 'git switch main', 'echo "<p>Footer</p>" >> index.html', 'git commit -am "Add footer"', 'git switch contact',
  ]);
  it('copies your commits on top of main: one straight line, new ids, no merge commit', () => {
    const w0 = start();
    const old = w0.repo.branches.contact;
    const w = go(w0, ['git rebase main']);
    expect(w.repo.branches.contact).not.toBe(old);
    expect(check(w, { merged: 'main', into: 'contact' })).toBe(true);
    expect(check(w, { mergeCommit: false, branch: 'contact' })).toBe(true);
    expect(w.repo.files['index.html']).toContain('Footer');
    expect(w.repo.files['contact.html']).toBe('<p>Contact</p>');
    expect(ask(w, 'commits')).toBe('3');
    expect(run(w, 'git rebase main').lines[0]).toContain('up to date');
  });
  it('refuses with changes, a conflict or no branch, and changes nothing', () => {
    expect(run(go(start(), ['echo "x" >> about.html']), 'git rebase main').code).toBe('dirty');
    expect(run(start(), 'git rebase nope').code).toBe('no-branch');
    const clash = go(start(), ['echo "<p>Mine</p>" >> index.html', 'git commit -am "Change footer area"']);
    const r = run(clash, 'git rebase main');
    expect(r.code).toBe('rebase-conflict');
    expect(r.world.repo.branches.contact).toBe(clash.repo.branches.contact);
  });
});

describe('the practice GitHub profile', () => {
  const hub = () => newHub({ user: 'asha', profile: { name: 'Asha Reddy' }, repos: [
    { name: 'library-app', files: { 'README.md': '# Library app' }, day: 20, history: [{ by: 'asha', msg: 'Add search', files: { 'a.js': '1' }, day: 3 }] },
    { name: 'notes', files: { 'n.txt': 'x' }, day: 3 },
    { owner: 'ravi', name: 'quiz-app', files: { 'q.js': 'x' }, by: 'Ravi' },
  ] });
  it('pins up to 6 of your own repositories', () => {
    const h = hub();
    expect(pinRepo(h, 'library-app').ok).toBe(true);
    expect(pinRepo(h, 'library-app').error).toBe('pinned');
    expect(pinRepo(h, 'quiz-app').error).toBe('no-repo');
    expect(unpinRepo(h, 'library-app').ok).toBe(true);
    for (let k = 0; k < PIN_MAX; k += 1) h.repos[`asha/r${k}`] = { owner: 'asha', name: `r${k}`, commits: {}, branches: {} };
    for (let k = 0; k < PIN_MAX; k += 1) expect(pinRepo(h, `r${k}`).ok).toBe(true);
    expect(pinRepo(h, 'library-app').error).toBe('pin-full');
  });
  it('bio, About line, profile README and fork', () => {
    const h = hub();
    setBio(h, { bio: 'Final year CSE. I build small web apps.' });
    expect(setAbout(h, 'asha', 'library-app', { about: 'Find and borrow books' }).ok).toBe(true);
    expect(profileReadme(h)).toBeNull();
    h.repos['asha/asha'] = { owner: 'asha', name: 'asha', main: 'main', commits: { c1: { id: 'c1', tree: { 'README.md': '# Hi, I am Asha' }, parents: [] } }, branches: { main: 'c1' } };
    expect(profileReadme(h)).toBe('# Hi, I am Asha');
    expect(forkRepo(h, 'ravi', 'quiz-app').ok).toBe(true);
    expect(forkRepo(h, 'ravi', 'quiz-app').error).toBe('exists');
    expect(hubRepo(h, 'asha', 'quiz-app').forkOf).toBe('ravi/quiz-app');
    const w = { repo: newWorld().repo, hub: h };
    expect(check(w, { bio: 'web apps' })).toBe(true);
    expect(check(w, { about: 'books', repo: 'library-app' })).toBe(true);
    expect(check(w, { profileReadme: 'Asha' })).toBe(true);
    expect(check(w, { forked: 'quiz-app' })).toBe(true);
    expect(ask(w, 'profile')).toBe('yes');
  });
  it('the contribution graph counts your commits per day, once each', () => {
    const h = hub();
    const g = contributions(h);
    expect(g).toHaveLength(84);
    expect(g[g.length - 1 - 3].n).toBe(2); // day 3: Add search and the notes commit
    expect(g[g.length - 1 - 20].n).toBe(1);
    expect(activeDays(h)).toBe(2);
    forkRepo(h, 'ravi', 'quiz-app');
    expect(activeDays(h)).toBe(2); // Ravi's commits in your fork are not yours
  });
  it('lesson events pin, set the bio and fork', () => {
    let w = newWorld({ hub: hub() });
    w = hubDo(w, { do: 'pin', repo: 'asha/library-app' }).world;
    w = hubDo(w, { do: 'bio', bio: 'Java and React' }).world;
    w = hubDo(w, { do: 'about', repo: 'asha/notes', about: 'Class notes' }).world;
    w = hubDo(w, { do: 'fork', repo: 'ravi/quiz-app' }).world;
    expect(ask(w, 'pinned')).toBe('1');
    expect(check(w, { pinned: 'library-app' })).toBe(true);
    expect(check(w, { pinned: 2 })).toBe(false);
    expect(w.hub.profile.bio).toBe('Java and React');
    expect(hubDo(w, { do: 'pin', repo: 'asha/nope' }).ok).toBe(false);
  });
  it('reads README Markdown as simple blocks', () => {
    expect(mdBlocks('# Library app\n\nFind books.\n- Search\n## How to run\n**Open** index.html')).toEqual([
      { kind: 'h1', text: 'Library app' }, { kind: 'p', text: 'Find books.' }, { kind: 'li', text: 'Search' },
      { kind: 'h2', text: 'How to run' }, { kind: 'p', text: 'Open index.html' },
    ]);
  });
});

describe('G3 hub rules in the terminal and the checks', () => {
  const HUB = 'https://practice.nm7.si/hub/';
  it('a locked repository refuses a push from anyone but its owner; a fork takes it', () => {
    const hub = newHub({ user: 'you', repos: [{ owner: 'ravi', name: 'notes', by: 'Ravi', locked: true, files: { 'a.txt': '1' } }] });
    let w = go(newWorld({ hub }), [`git clone ${HUB}ravi/notes.git`, 'echo "2" >> a.txt', 'git commit -am "Add line"']);
    const r = run(w, 'git push');
    expect(r.code).toBe('no-access');
    expect(r.lines.join(' ')).toContain('Fork');
    w = hubDo(newWorld({ hub }), { do: 'fork', repo: 'ravi/notes' }).world;
    w = go(w, [`git clone ${HUB}you/notes.git`, 'echo "2" >> a.txt', 'git commit -am "Add line"', 'git push']);
    expect(check(w, { pushed: 'main' })).toBe(true);
  });
  it('creates a repository from a lesson event, once', () => {
    let w = newWorld({ hub: newHub({ user: 'you' }) });
    w = hubDo(w, { do: 'create', name: 'you', readme: true }).world;
    expect(check(w, { hubRepo: 'you' })).toBe(true);
    expect(check(w, { profileReadme: 'you' })).toBe(true);
    expect(hubDo(w, { do: 'create', name: 'you' }).ok).toBe(false);
  });
  it('mergeCommit with a branch looks at that branch, and site reads the live page', () => {
    const hub = newHub({ user: 'you', repos: [{ name: 'site', site: true }] });
    let w = go(newWorld({ files: { 'index.html': '<h1>Old</h1>' }, hub }), ['git init', 'git add .', 'git commit -m "Add page"', 'git switch -c b',
      'echo "<p>b</p>" > b.html', 'git add .', 'git commit -m "Add b"', 'git switch main', 'echo "<p>c</p>" > c.html', 'git add .', 'git commit -m "Add c"', 'git merge b']);
    expect(check(w, { mergeCommit: true, branch: 'main' })).toBe(true);
    expect(check(w, { mergeCommit: true, branch: 'b' })).toBe(false);
    w = go(w, [`git remote add origin ${HUB}you/site.git`, 'git push -u origin main']);
    expect(ask(w, 'site')).toBe('Old');
  });
});

