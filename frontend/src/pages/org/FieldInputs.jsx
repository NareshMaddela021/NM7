// A group's own questions (roll number, branch …): shared by the join page, "Edit answers" and the My college card.
export default function FieldInputs({ defs, values, set, idPrefix = 'jf' }) {
  return defs.map((f) => (
    <div className="field" key={f.key}>
      <label className="label" htmlFor={`${idPrefix}-${f.key}`}>{f.label}{f.required ? ' *' : ''}</label>
      {f.type === 'select' ? (
        <select id={`${idPrefix}-${f.key}`} className="input" value={values[f.key] || ''} onChange={(e) => set({ ...values, [f.key]: e.target.value })}>
          <option value="">Choose…</option>
          {f.options.map((o) => <option key={o} value={o}>{o}</option>)}
        </select>
      ) : <input id={`${idPrefix}-${f.key}`} className="input" value={values[f.key] || ''} maxLength={120} onChange={(e) => set({ ...values, [f.key]: e.target.value })} />}
    </div>
  ));
}
