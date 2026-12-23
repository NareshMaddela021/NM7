// A small web page for the JavaScript course's Chapter 12 problems (lib/coding/harnessWebJs.js): the problem's
// index.html becomes a document the program can change the way it would in a browser, and the result is shown as
// tidy lines (one element per line, indented) that tests compare. It runs the same in the practice page's web worker
// (no real DOM there), in vitest and in plain Node (scripts/js-steps.mjs), so a check is the same everywhere.
// What a beginner's page needs, nothing more:
//   document: getElementById, querySelector(All), getElementsByClassName / TagName, createElement, createTextNode,
//             body, title
//   elements: id, className, classList (add, remove, toggle, contains), get / set / remove / hasAttribute,
//             textContent (innerText the same), innerHTML (get and set), value and checked (form fields), style
//             (camelCase names, shown as style="font-size: 20px;"), children, parentElement, firstElementChild,
//             lastElementChild, appendChild, append, prepend, insertBefore, removeChild, remove, replaceChildren,
//             querySelector(All) inside it, addEventListener / removeEventListener and onclick-style properties
//   events:   click, input, change, keydown, submit; they go up to the parents (bubble) like a browser's;
//             event.target, currentTarget, type, key, preventDefault(), stopPropagation()
// Selectors: tag, #id, .class and their mix (li.done, input#name, [type], [type="text"]), groups (a, b) and
// descendants (ul li, #list > li). The page is never fetched or rendered: no layout, no CSS files, no scripts in it.

const VOID = new Set(['area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr']);
export const DOM_SHOW = Symbol('nm7 dom show');

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const escAttr = (s) => esc(s).replace(/"/g, '&quot;');
const unesc = (s) => String(s).replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&nbsp;/g, '\u00a0').replace(/&amp;/g, '&');
const kebab = (k) => k.replace(/[A-Z]/g, (c) => `-${c.toLowerCase()}`);
const camel = (k) => k.trim().toLowerCase().replace(/-([a-z])/g, (_, c) => c.toUpperCase());

class Text {
  constructor(data, doc) { this.nodeType = 3; this.data = String(data); this.parentNode = null; this.ownerDocument = doc; }
  get textContent() { return this.data; }
  set textContent(v) { this.data = String(v); }
  get nodeValue() { return this.data; }
  remove() { this.parentNode?.removeChild(this); }
}

function styleObject(el) {
  const order = [];
  const values = {};
  const set = (k, v) => {
    const key = camel(kebab(k));
    const val = v == null ? '' : String(v);
    if (val === '') { delete values[key]; const i = order.indexOf(key); if (i >= 0) order.splice(i, 1); return; }
    if (!(key in values)) order.push(key);
    values[key] = val;
  };
  const api = {
    setProperty: (k, v) => set(camel(k), v),
    removeProperty: (k) => set(camel(k), ''),
    getPropertyValue: (k) => values[camel(k)] || '',
    get cssText() { return order.map((k) => `${kebab(k)}: ${values[k]};`).join(' '); },
    set cssText(s) { order.splice(0); Object.keys(values).forEach((k) => delete values[k]); String(s).split(';').forEach((d) => { const i = d.indexOf(':'); if (i > 0) set(camel(d.slice(0, i)), d.slice(i + 1).trim()); }); },
  };
  const proxy = new Proxy(api, {
    get: (t, k) => (k in t ? t[k] : typeof k === 'string' ? values[k] ?? '' : undefined),
    set: (t, k, v) => { if (k === 'cssText') t.cssText = v; else set(String(k), v); el.attrs.delete('style'); return true; },
  });
  return proxy;
}

class Element {
  constructor(tag, doc) {
    this.nodeType = 1;
    this.tagName = String(tag).toUpperCase();
    this.ownerDocument = doc;
    this.attrs = new Map();
    this.childNodes = [];
    this.parentNode = null;
    this.listeners = {};
    this.style = styleObject(this);
    this.valueSet = null;
    this.checkedSet = null;
    const self = this;
    this.classList = {
      add: (...c) => { const l = self.classes(); c.forEach((x) => { if (!l.includes(x)) l.push(x); }); self.setAttribute('class', l.join(' ')); },
      remove: (...c) => { self.setAttribute('class', self.classes().filter((x) => !c.includes(x)).join(' ')); },
      toggle: (c, force) => { const has = self.classes().includes(c); const want = force === undefined ? !has : !!force; if (want) self.classList.add(c); else self.classList.remove(c); return want; },
      contains: (c) => self.classes().includes(c),
      get length() { return self.classes().length; },
      toString: () => self.className,
    };
  }
  classes() { return (this.attrs.get('class') || '').split(/\s+/).filter(Boolean); }
  get nodeName() { return this.tagName; }
  get localName() { return this.tagName.toLowerCase(); }
  get id() { return this.attrs.get('id') || ''; }
  set id(v) { this.setAttribute('id', v); }
  get className() { return this.attrs.get('class') || ''; }
  set className(v) { this.setAttribute('class', v); }
  getAttribute(k) { const key = String(k).toLowerCase(); if (key === 'style') return this.style.cssText || this.attrs.get('style') || null; return this.attrs.has(key) ? this.attrs.get(key) : null; }
  setAttribute(k, v) { const key = String(k).toLowerCase(); if (key === 'style') { this.style.cssText = String(v); return; } this.attrs.set(key, String(v)); }
  removeAttribute(k) { this.attrs.delete(String(k).toLowerCase()); }
  hasAttribute(k) { return this.attrs.has(String(k).toLowerCase()); }
  get value() { if (this.valueSet !== null) return this.valueSet; if (this.tagName === 'TEXTAREA') return this.textContent; if (this.tagName === 'SELECT') { const o = this.querySelectorAll('option'); const sel = o.find((x) => x.hasAttribute('selected')) || o[0]; return sel ? sel.value : ''; } return this.attrs.get('value') ?? ''; }
  set value(v) { this.valueSet = String(v ?? ''); }
  get checked() { return this.checkedSet !== null ? this.checkedSet : this.attrs.has('checked'); }
  set checked(v) { this.checkedSet = !!v; }
  get disabled() { return this.attrs.has('disabled'); }
  set disabled(v) { if (v) this.attrs.set('disabled', ''); else this.attrs.delete('disabled'); }
  get hidden() { return this.attrs.has('hidden'); }
  set hidden(v) { if (v) this.attrs.set('hidden', ''); else this.attrs.delete('hidden'); }
  get type() { return this.attrs.get('type') || (this.tagName === 'INPUT' ? 'text' : ''); }
  get children() { return this.childNodes.filter((n) => n.nodeType === 1); }
  get childElementCount() { return this.children.length; }
  get firstElementChild() { return this.children[0] || null; }
  get lastElementChild() { return this.children.at(-1) || null; }
  get firstChild() { return this.childNodes[0] || null; }
  get lastChild() { return this.childNodes.at(-1) || null; }
  get parentElement() { return this.parentNode && this.parentNode.nodeType === 1 ? this.parentNode : null; }
  get nextElementSibling() { const s = this.parentNode?.children || []; return s[s.indexOf(this) + 1] || null; }
  get previousElementSibling() { const s = this.parentNode?.children || []; const i = s.indexOf(this); return i > 0 ? s[i - 1] : null; }
  get textContent() { return this.childNodes.map((n) => n.textContent).join(''); }
  set textContent(v) { this.replaceChildren(); const s = String(v ?? ''); if (s) this.appendChild(new Text(s, this.ownerDocument)); }
  get innerText() { return this.textContent; }
  set innerText(v) { this.textContent = v; }
  get innerHTML() { return this.childNodes.map((n) => htmlOf(n)).join(''); }
  set innerHTML(v) { this.replaceChildren(); parseInto(this, String(v ?? ''), this.ownerDocument); }
  get outerHTML() { return htmlOf(this); }
  take(node) {
    if (typeof node === 'string') return new Text(node, this.ownerDocument);
    if (!node || (node.nodeType !== 1 && node.nodeType !== 3)) throw new TypeError("Failed to execute 'appendChild' on 'Node': parameter 1 is not of type 'Node'.");
    node.parentNode?.removeChild(node);
    return node;
  }
  appendChild(node) { const n = this.take(node); n.parentNode = this; this.childNodes.push(n); return n; }
  append(...nodes) { nodes.forEach((n) => this.appendChild(n)); }
  prepend(...nodes) { nodes.reverse().forEach((n) => this.insertBefore(n, this.childNodes[0] || null)); }
  insertBefore(node, ref) {
    const n = this.take(node);
    const i = ref ? this.childNodes.indexOf(ref) : -1;
    n.parentNode = this;
    if (i < 0) this.childNodes.push(n); else this.childNodes.splice(i, 0, n);
    return n;
  }
  removeChild(node) {
    const i = this.childNodes.indexOf(node);
    if (i < 0) throw new Error("Failed to execute 'removeChild' on 'Node': The node to be removed is not a child of this node.");
    this.childNodes.splice(i, 1);
    node.parentNode = null;
    return node;
  }
  replaceChildren(...nodes) { this.childNodes.forEach((n) => { n.parentNode = null; }); this.childNodes = []; this.append(...nodes); }
  remove() { this.parentNode?.removeChild(this); }
  contains(node) { for (let n = node; n; n = n.parentNode) if (n === this) return true; return false; }
  closest(sel) { for (let n = this; n && n.nodeType === 1; n = n.parentNode) if (n.matches(sel)) return n; return null; }
  matches(sel) { return parseSelector(sel).some((chain) => matchChain(this, chain)); }
  querySelectorAll(sel) { const groups = parseSelector(sel); return descendants(this).filter((e) => groups.some((c) => matchChain(e, c, this))); }
  querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  getElementsByClassName(c) { return descendants(this).filter((e) => e.classes().includes(c)); }
  getElementsByTagName(t) { const tag = String(t).toUpperCase(); return descendants(this).filter((e) => tag === '*' || e.tagName === tag); }
  addEventListener(type, fn) { if (typeof fn !== 'function') return; (this.listeners[type] = this.listeners[type] || []).push(fn); }
  removeEventListener(type, fn) { const l = this.listeners[type] || []; const i = l.indexOf(fn); if (i >= 0) l.splice(i, 1); }
  focus() {}
  blur() {}
  click() { return dispatch(this, 'click'); }
  [DOM_SHOW]() { const id = this.id ? `#${this.id}` : ''; const cls = this.classes().map((c) => `.${c}`).join(''); return `<${this.localName}${id}${cls}>`; }
}

const descendants = (root) => {
  const out = [];
  const walk = (n) => n.childNodes.forEach((c) => { if (c.nodeType === 1) { out.push(c); walk(c); } });
  walk(root);
  return out;
};

function htmlOf(n) {
  if (n.nodeType === 3) return esc(n.data);
  const attrs = attrList(n).map(([k, v]) => (v === '' && k !== 'value' && k !== 'class' ? ` ${k}` : ` ${k}="${escAttr(v)}"`)).join('');
  const tag = n.localName;
  if (VOID.has(tag)) return `<${tag}${attrs}>`;
  return `<${tag}${attrs}>${n.childNodes.map(htmlOf).join('')}</${tag}>`;
}

/** An element's attributes as shown: the ones it has, then its current value, checked state and style. */
function attrList(n) {
  const out = [...n.attrs].filter(([k]) => k !== 'value' && k !== 'checked' && k !== 'style');
  if (n.tagName === 'INPUT' || n.tagName === 'SELECT') { if (n.value !== '' || n.attrs.has('value')) out.push(['value', n.value]); }
  else if (n.attrs.has('value')) out.push(['value', n.attrs.get('value')]);
  if (n.checked) out.push(['checked', '']);
  const css = n.style.cssText || n.attrs.get('style') || '';
  if (css) out.push(['style', css]);
  return out;
}

// --- reading HTML -------------------------------------------------------------------------------------------------

function parseInto(parent, html, doc) {
  const stack = [parent];
  const top = () => stack[stack.length - 1];
  const re = /<!--[\s\S]*?-->|<!doctype[^>]*>|<\/\s*([a-zA-Z][\w-]*)\s*>|<([a-zA-Z][\w-]*)((?:\s+[^\s=>/]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+))?)*)\s*(\/?)>|([^<]+|<)/gi;
  let m;
  while ((m = re.exec(html))) {
    if (m[5] !== undefined) { top().appendChild(new Text(unesc(m[5]), doc)); continue; }
    if (m[1]) {
      const tag = m[1].toUpperCase();
      for (let k = stack.length - 1; k > 0; k -= 1) if (stack[k].tagName === tag) { stack.length = k; break; }
      continue;
    }
    if (!m[2]) continue; // a comment or doctype
    const el = new Element(m[2], doc);
    const attrRe = /([^\s=>/]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/g;
    let a;
    while ((a = attrRe.exec(m[3] || ''))) el.setAttribute(a[1], unesc(a[2] ?? a[3] ?? a[4] ?? ''));
    top().appendChild(el);
    if (!VOID.has(el.localName) && !m[4]) stack.push(el);
  }
}

// --- selectors ------------------------------------------------------------------------------------------------------

function parseSelector(sel) {
  const groups = String(sel).split(',').map((g) => g.trim()).filter(Boolean);
  if (!groups.length) throw new SyntaxError(`'${sel}' is not a valid selector.`);
  return groups.map((g) => {
    const parts = g.replace(/\s*>\s*/g, ' > ').split(/\s+/);
    const chain = [];
    let child = false;
    for (const p of parts) {
      if (p === '>') { child = true; continue; }
      const one = { tag: null, id: null, classes: [], attrs: [], child };
      const re = /^([a-zA-Z][\w-]*|\*)|#([\w-]+)|\.([\w-]+)|\[\s*([\w-]+)\s*(?:=\s*(?:"([^"]*)"|'([^']*)'|([^\]\s]+)))?\s*\]/g;
      let m;
      let used = 0;
      while ((m = re.exec(p)) && m[0]) {
        used += m[0].length;
        if (m[1]) one.tag = m[1] === '*' ? null : m[1].toUpperCase();
        else if (m[2]) one.id = m[2];
        else if (m[3]) one.classes.push(m[3]);
        else one.attrs.push([m[4].toLowerCase(), m[5] ?? m[6] ?? m[7]]);
      }
      if (used !== p.length) throw new SyntaxError(`'${sel}' is not a valid selector.`);
      chain.push(one);
      child = false;
    }
    return chain;
  });
}

const matchOne = (e, s) => (!s.tag || e.tagName === s.tag) && (!s.id || e.id === s.id) && s.classes.every((c) => e.classes().includes(c))
  && s.attrs.every(([k, v]) => (k === 'value' ? (v === undefined || e.value === v) : e.hasAttribute(k) && (v === undefined || e.getAttribute(k) === v)));

function matchChain(e, chain, scope = null) {
  const go = (el, k) => {
    if (!matchOne(el, chain[k])) return false;
    if (k === 0) return true;
    for (let p = el.parentElement; p && p !== scope; p = p.parentElement) {
      if (go(p, k - 1)) return true;
      if (chain[k].child) return false;
    }
    return false;
  };
  return go(e, chain.length - 1);
}

// --- events ---------------------------------------------------------------------------------------------------------

/** Fire an event at an element and its parents (bubbling); returns false when a handler called preventDefault(). */
export function dispatch(target, type, extra = {}) {
  let stopped = false;
  const event = {
    type, target, currentTarget: null, key: extra.key ?? '', defaultPrevented: false, bubbles: true,
    preventDefault() { this.defaultPrevented = true; },
    stopPropagation() { stopped = true; },
  };
  for (let n = target; n && !stopped; n = n.parentNode) {
    event.currentTarget = n;
    const prop = n[`on${type}`];
    const list = [...(n.listeners?.[type] || []), ...(typeof prop === 'function' ? [prop] : [])];
    for (const fn of list) fn.call(n, event);
  }
  return !event.defaultPrevented;
}

// --- the document ---------------------------------------------------------------------------------------------------

/** A document from a page's HTML. */
export function makeDocument(html = '') {
  const doc = { nodeType: 9 };
  const root = new Element('html', doc);
  const head = new Element('head', doc);
  const body = new Element('body', doc);
  root.append(head, body);
  const src = String(html);
  const headPart = /<head[^>]*>([\s\S]*?)<\/head>/i.exec(src);
  const bodyPart = /<body[^>]*>([\s\S]*?)(<\/body>|$)/i.exec(src);
  if (headPart) parseInto(head, headPart[1], doc);
  parseInto(body, bodyPart ? bodyPart[1] : src.replace(/<\/?html[^>]*>|<head[^>]*>[\s\S]*?<\/head>/gi, ''), doc);
  const bodyAttrs = /<body([^>]*)>/i.exec(src);
  if (bodyAttrs) { const tmp = new Element('div', doc); parseInto(tmp, `<div${bodyAttrs[1]}></div>`, doc); tmp.firstElementChild.attrs.forEach((v, k) => body.attrs.set(k, v)); }
  Object.assign(doc, {
    documentElement: root, head, body,
    get title() { return head.querySelector('title')?.textContent || ''; },
    set title(v) { let t = head.querySelector('title'); if (!t) { t = new Element('title', doc); head.appendChild(t); } t.textContent = v; },
    getElementById: (id) => descendants(root).find((e) => e.id === String(id)) || null,
    querySelector: (s) => root.querySelector(s),
    querySelectorAll: (s) => root.querySelectorAll(s),
    getElementsByClassName: (c) => root.getElementsByClassName(c),
    getElementsByTagName: (t) => root.getElementsByTagName(t),
    createElement: (tag) => new Element(tag, doc),
    createTextNode: (t) => new Text(t, doc),
    addEventListener: (type, fn) => root.addEventListener(type, fn),
    [DOM_SHOW]: () => '#document',
  });
  return doc;
}

/** The page as tidy lines: the body's elements one per line, indented two spaces a level; an element with only text
 *  inside on one line; spaces between tags left out (they are the HTML file's layout, not the page). */
export function showPage(doc) {
  const out = [];
  const walk = (n, depth) => {
    const pad = '  '.repeat(depth);
    if (n.nodeType === 3) { const t = n.data.replace(/\s+/g, ' ').trim(); if (t) out.push(pad + esc(t)); return; }
    const head = openTag(n);
    const kids = n.childNodes.filter((c) => c.nodeType === 1 || c.data.trim());
    if (VOID.has(n.localName)) { out.push(pad + head); return; }
    if (!kids.length) { out.push(`${pad}${head}</${n.localName}>`); return; }
    if (kids.every((c) => c.nodeType === 3)) { out.push(`${pad}${head}${esc(n.textContent.replace(/\s+/g, ' ').trim())}</${n.localName}>`); return; }
    out.push(pad + head);
    kids.forEach((c) => walk(c, depth + 1));
    out.push(`${pad}</${n.localName}>`);
  };
  doc.body.childNodes.forEach((c) => walk(c, 0));
  return out.join('\n');
}

function openTag(n) {
  const attrs = attrList(n).map(([k, v]) => (v === '' && k !== 'value' && k !== 'class' ? ` ${k}` : ` ${k}="${escAttr(v)}"`)).join('');
  return `<${n.localName}${attrs}>`;
}
