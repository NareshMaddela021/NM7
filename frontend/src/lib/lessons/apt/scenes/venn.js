// Aptitude scene for syllogisms (chapter 8, A3): venn. Two or three groups drawn as circles, statements (All, No,
// Some, Some not) taken as true, and a conclusion tested. Every picture that fits the statements is listed: a
// picture says which parts of the circles have members. A conclusion follows only when it is true in every picture
// that fits; one picture that fits and breaks it is enough to say it does not follow. Every group has at least one
// member (the usual rule in placement tests).
const Q = ['all', 'no', 'some', 'someNot'];

/** A statement as words: All pens are books. */
export function sayStatement(s) {
  if (s.q === 'all') return `All ${s.a} are ${s.b}`;
  if (s.q === 'no') return `No ${s.a} are ${s.b}`;
  if (s.q === 'some') return `Some ${s.a} are ${s.b}`;
  return `Some ${s.a} are not ${s.b}`;
}

/** Is a statement true in a picture? regions: the non-empty parts, each a bit mask over the groups (bit k: in group k). */
export function holds(s, regions, idx) {
  const a = 1 << idx[s.a];
  const b = 1 << idx[s.b];
  if (s.q === 'all') return !regions.some((r) => r & a && !(r & b));
  if (s.q === 'no') return !regions.some((r) => r & a && r & b);
  if (s.q === 'some') return regions.some((r) => r & a && r & b);
  return regions.some((r) => r & a && !(r & b));
}

/** Every picture that fits the statements: [[region, ...]] (each group has a member). */
export function pictures(sets, statements) {
  const idx = Object.fromEntries(sets.map((s, k) => [s, k]));
  const parts = Array.from({ length: (1 << sets.length) - 1 }, (_, k) => k + 1);
  const out = [];
  for (let m = 1; m < 1 << parts.length; m += 1) {
    const regions = parts.filter((_, k) => m & (1 << k));
    if (!sets.every((_, k) => regions.some((r) => r & (1 << k)))) continue;
    if (statements.every((s) => holds(s, regions, idx))) out.push(regions);
  }
  return { list: out, idx };
}

/** { follows, fit, breaks, broken: first picture that breaks it or null } for one conclusion. */
export function judge(sets, statements, test) {
  const { list, idx } = pictures(sets, statements);
  const bad = list.filter((p) => !holds(test, p, idx));
  return { follows: list.length > 0 && bad.length === 0, fit: list.length, breaks: bad.length, broken: bad[0] || null };
}

export const VERDICT = { yes: 'Follows', no: 'Does not follow' };

const venn = {
  compute(v) {
    const sets = v.sets || [];
    const st = v.statements || [];
    const { list, idx } = pictures(sets, st);
    const tracker = st.map((s, k) => [`Statement ${k + 1}`, sayStatement(s)]);
    tracker.push(['Pictures that fit', list.length]);
    const values = { fit: list.length };
    let shown = list[0] || [];
    if (v.test) {
      const j = judge(sets, st, v.test);
      values.verdict = j.follows ? VERDICT.yes : VERDICT.no;
      values.breaks = j.breaks;
      tracker.push(['Conclusion', sayStatement(v.test)], ['Breaks in', `${j.breaks} of ${j.fit} pictures`], ['So it', values.verdict.toLowerCase()]);
      if (v.picture === 'break' && j.broken) shown = j.broken;
    }
    // a part that is empty in every picture is shaded; a part with members in the shown picture gets a dot
    const parts = Array.from({ length: (1 << sets.length) - 1 }, (_, k) => k + 1);
    const never = parts.filter((r) => !list.some((p) => p.includes(r)));
    return { sets, idx, shown, never, statements: st, test: v.test || null, values, tracker };
  },
  check(v) {
    const out = [];
    if (!Array.isArray(v.sets) || v.sets.length < 2 || v.sets.length > 3 || new Set(v.sets).size !== v.sets.length) out.push('needs 2 or 3 different groups');
    if (!Array.isArray(v.statements) || !v.statements.length || v.statements.length > 3) out.push('needs 1 to 3 statements');
    for (const s of [...(v.statements || []), ...(v.test ? [v.test] : [])]) {
      if (!Q.includes(s.q) || !(v.sets || []).includes(s.a) || !(v.sets || []).includes(s.b) || s.a === s.b) out.push(`statement ${JSON.stringify(s)}: q is ${Q.join(', ')} about two different groups`);
    }
    if (!out.length && !pictures(v.sets, v.statements).list.length) out.push('no picture fits the statements');
    return out;
  },
};

export const SCENES = { venn };
