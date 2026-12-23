// The JavaScript course's web runner (Chapters 12-13): a page the program changes, the clicks and typing a test does,
// timers on a pretend clock and fetch answered only by the problem. Each run is the same every time.
import { describe, expect, it } from 'vitest';
import { runJsWeb } from './harnessWebJs';
import { dispatch, makeDocument, showPage } from './miniDom';

const PAGE = '<!doctype html><html><head><title>To-do</title></head><body>\n  <h1 id="title">My list</h1>\n  <input id="item" type="text">\n  <button id="add">Add</button>\n  <ul id="list"></ul>\n</body></html>';
const one = async (code, c) => (await runJsWeb(code, [c])).tests[0];

describe('the page (miniDom)', () => {
  it('reads a page, finds elements, changes them and shows the page as tidy lines', () => {
    const doc = makeDocument('<div id="box" class="card big"><p>Hi <b>there</b></p><ul><li class="done">a</li><li>b</li></ul></div>');
    expect(doc.getElementById('box').classList.contains('big')).toBe(true);
    expect(doc.querySelectorAll('li').length).toBe(2);
    expect(doc.querySelector('ul li.done').textContent).toBe('a');
    expect(doc.querySelector('#box > p b').textContent).toBe('there');
    expect(doc.querySelector('p').textContent).toBe('Hi there');
    const li = doc.createElement('li');
    li.textContent = '<c>';
    doc.querySelector('ul').appendChild(li);
    doc.querySelector('li').remove();
    doc.getElementById('box').style.backgroundColor = 'yellow';
    expect(showPage(doc)).toBe('<div id="box" class="card big" style="background-color: yellow;">\n  <p>\n    Hi\n    <b>there</b>\n  </p>\n  <ul>\n    <li>b</li>\n    <li>&lt;c&gt;</li>\n  </ul>\n</div>');
    doc.querySelector('ul').innerHTML = '<li>x</li>';
    expect(doc.querySelector('ul').innerHTML).toBe('<li>x</li>');
  });
  it('sends events up to the parents, and preventDefault and stopPropagation work', () => {
    const doc = makeDocument('<form id="f"><button id="b">Go</button></form>');
    const seen = [];
    doc.getElementById('b').addEventListener('click', (e) => seen.push(`b:${e.target.id}`));
    doc.getElementById('f').addEventListener('click', (e) => { seen.push(`f:${e.currentTarget.id}`); e.preventDefault(); });
    expect(dispatch(doc.getElementById('b'), 'click')).toBe(false);
    expect(seen).toEqual(['b:b', 'f:f']);
  });
  it('a selector it cannot read is a SyntaxError, as in a browser', () => {
    expect(() => makeDocument('').querySelector('##x')).toThrow(SyntaxError);
  });
});

describe('runJsWeb', () => {
  it('runs the program, then the test\'s clicks and typing, then shows the page', async () => {
    const code = 'const list = document.getElementById("list");\ndocument.getElementById("add").addEventListener("click", () => {\n  const box = document.getElementById("item");\n  if (box.value === "") return;\n  const li = document.createElement("li");\n  li.textContent = box.value;\n  list.appendChild(li);\n  box.value = "";\n});\nconsole.log(document.title);';
    const r = await one(code, { in: 'type #item Milk\nclick #add\nclick #add\ntype #item Bread\nclick #add', files: { 'index.html': PAGE }, outFile: 'index.html' });
    expect(r).toEqual({ error: '', out: 'To-do\n--- index.html ---\n<h1 id="title">My list</h1>\n<input id="item" type="text">\n<button id="add">Add</button>\n<ul id="list">\n  <li>Milk</li>\n  <li>Bread</li>\n</ul>\n' });
  });
  it('an error says its line, as in every other chapter', async () => {
    expect((await one('const x = 1;\ndocument.getElementById("nope").textContent = "a";', { in: '', files: { 'index.html': PAGE } })).error)
      .toBe("Line 2: TypeError: Cannot set properties of null (setting 'textContent')");
    expect((await one('document.getElementById("add").addEventListener("click", () => {\n  undefinedName;\n});', { in: 'click #add', files: { 'index.html': PAGE } })).error)
      .toBe('Line 2: ReferenceError: undefinedName is not defined');
  });
  it('runs timers in time order on a pretend clock, and top-level await', async () => {
    const code = 'setTimeout(() => console.log("c"), 300);\nsetTimeout(() => console.log("b"), 100);\nconsole.log("a");\nawait new Promise((ok) => setTimeout(ok, 500));\nconsole.log("d");\nlet n = 0;\nconst t = setInterval(() => { n++; if (n === 3) { clearInterval(t); console.log("ticks", n); } }, 1000);';
    expect((await one(code, { in: '' })).out).toBe('a\nb\nc\nd\nticks 3\n');
  });
  it('fetch answers only from the problem, never the network', async () => {
    const code = 'const res = await fetch("https://jsonplaceholder.typicode.com/users/1");\nconst u = await res.json();\nconsole.log(u.name, res.ok, res.status);\nconst miss = await fetch("https://jsonplaceholder.typicode.com/users/99");\nconsole.log(miss.ok, miss.status);\ntry {\n  await fetch("https://example.org");\n} catch (e) {\n  console.log(e.name, e.message);\n}';
    const fetch = { 'https://jsonplaceholder.typicode.com/users/1': { name: 'Leanne' }, 'https://jsonplaceholder.typicode.com/users/99': { status: 404, body: {} } };
    expect((await one(code, { in: '', fetch })).out).toBe('Leanne true 200\nfalse 404\nTypeError Failed to fetch\n');
  });
  it('without a page, prompt() reads the input as in every other chapter; a syntax error is caught before running', async () => {
    expect((await one('const n = Number(prompt());\nconsole.log(n * 2);', { in: '21\n' })).out).toBe('42\n');
    expect(await runJsWeb('let = ;', [{ in: '' }])).toMatchObject({ syntax: true });
  });
  it('a setInterval that is never cleared stops with a message', async () => {
    expect((await one('setInterval(() => {}, 10);', { in: '' })).error).toMatch(/Too many timer calls/);
  });
});
