import type { Language } from "./i18n";
import { evaluationCopy } from "./evaluationCopy";
import type data from "./members.json";

export type SampleRuns = typeof data.cases[number];
export const models = ["MIROC6", "MPI-ESM1-2-LR"] as const;
export type Model = typeof models[number];

export function MemberTrends({ sample, language, onSelect }: {
  sample: SampleRuns; language: Language; onSelect: (model: Model, name: string) => void;
}) {
  const t = evaluationCopy[language];
  const format = (v: number) => v.toLocaleString(language, {
    minimumFractionDigits: 3, maximumFractionDigits: 3, signDisplay: "exceptZero",
  });
  const trends = [sample.observed, ...models.flatMap(m => sample.models[m].quantiles)];
  const min = Math.min(...trends), span = Math.max(...trends) - min || 1;
  const position = (v: number) => 4 + 92 * (v - min) / span;
  return <section className="member-summary" aria-label={t.distribution}>
    <div className="member-ref">
      <span>{t.observed} · {sample.reference}</span>
      <strong>{format(sample.observed)} <small>{t.decade}</small></strong>
      <span>{sample.start}–{sample.end} · {sample.count} {t.cells}</span>
    </div>
    {models.map(m => {
      const stats = sample.models[m];
      const [low, q1, , q3, high] = stats.quantiles;
      const runs = Object.entries(stats.members).sort((a, b) => a[1].trend - b[1].trend);
      return <div className="member-stat" key={m}>
        <div><span>{m}</span><strong>{format(stats.mean)}</strong>
          <small>{t.meanTrend} · {t.decade}</small></div>
        <div className="member-track">
          <div className="member-scale" title={t.key}>
            <i style={{ left: position(low) + "%", width: position(high) - position(low) + "%" }} />
            <i className="quartiles" style={{ left: position(q1) + "%", width: position(q3) - position(q1) + "%" }} />
            <i className="observed-mark" style={{ left: position(sample.observed) + "%" }} />
            {runs.map(([name, run], i) => <button key={name}
              style={{ left: position(run.trend) + "%", top: (i % 2 ? 35 : 65) + "%" }}
              title={m + " · " + name + " · " + format(run.trend) + " " + t.decade}
              aria-label={m + " " + name + " " + format(run.trend) + " " + t.decade}
              onClick={() => onSelect(m, name)} />)}
          </div>
          <small>{stats.above}/5 {t.above}</small>
        </div>
      </div>;
    })}
  </section>;
}

export function MemberTable({ sample, language }: { sample: SampleRuns; language: Language }) {
  const t = evaluationCopy[language];
  const format = (v: number) => v.toLocaleString(language, { minimumFractionDigits: 3, maximumFractionDigits: 3 });
  return <details className="member-table">
    <summary>{t.distribution} · {t.decade}</summary>
    <table><thead><tr><th>CMIP6</th>{models.map(m => <th key={m}>{m}</th>)}</tr></thead>
      <tbody>{Object.keys(sample.models.MIROC6.members).map(name =>
        <tr key={name}><th scope="row">{name}</th>
          {models.map(m => <td key={m}>{format(sample.models[m].members[name as keyof typeof sample.models.MIROC6.members].trend)}</td>)}
        </tr>)}
        <tr><th scope="row">{t.delta}</th>{models.map(m => <td key={m}>{format(sample.models[m].mean_difference)}</td>)}</tr>
        <tr><th scope="row">Q1 · Q2 · Q3</th>{models.map(m => <td key={m}>
          {sample.models[m].quantiles.slice(1, 4).map(format).join(" · ")}</td>)}</tr>
        <tr><th scope="row">{t.range}</th>{models.map(m => <td key={m}>
          {format(sample.models[m].quantiles[0])} … {format(sample.models[m].quantiles[4])}</td>)}</tr>
      </tbody>
    </table>
  </details>;
}
