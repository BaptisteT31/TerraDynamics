import { useEffect, useState } from "react";
import { copy, monthLabel, type Language } from "./i18n";
import { flowCopy } from "./flowCopy";
import { evaluationCopy } from "./evaluationCopy";
import { SeriesChart } from "./SeriesChart";
import "./evaluation.css";

const models = ["MIROC6", "MPI-ESM1-2-LR"] as const;
const series = ["GPCP", ...models] as const;
type Metrics = { annual: number[]; cycle: number[]; mean: number; bias: number; seasonal: number; spatial: number };
type Report = {
  region: string; bounds: number[]; eligible: number; cells: number[]; leap_effect_mm_year: number;
  periods: { start: number; end: number; metrics: Record<string, Metrics> }[];
};

export default function Rain({ language }: { language: Language }) {
  const f = flowCopy[language], c = evaluationCopy[language], t = copy[language];
  const [reports, setReports] = useState<Report[] | null>();
  const [region, setRegion] = useState("belt");
  const [period, setPeriod] = useState(0);
  const [model, setModel] = useState<typeof models[number]>("MIROC6");
  const [active, setActive] = useState(0);
  const [cycle, setCycle] = useState(true);
  useEffect(() => {
    const controller = new AbortController();
    fetch("/flow/rain.json", { signal: controller.signal }).then(r => r.json())
      .then(data => { if (!controller.signal.aborted) setReports(data.reports); })
      .catch(() => { if (!controller.signal.aborted) setReports(null); });
    return () => controller.abort();
  }, []);
  const report = reports?.find(r => r.region === region);
  if (!report) return <p role="status">{reports === undefined ? t.loadingData : t.failed}</p>;
  const window = report.periods[period];
  const num = (v: number | null | undefined, digits = 2) => v == null ? "—" :
    v.toLocaleString(language, { maximumFractionDigits: digits, minimumFractionDigits: digits });
  const metric = cycle ? "cycle" : "annual", units = cycle ? f.day : "mm";
  const dates = window?.metrics.GPCP[metric].map((_, i) => cycle
    ? monthLabel("2000-" + String(i+1).padStart(2, "0"), language, "short") : String(window.start+i));
  const rows = [["bias", f.bias, f.year], ["seasonal", f.cycleError, f.day], ["spatial", f.spaceError, f.year]] as const;
  return <div className="evaluation rain-eval">
    <div className="page-heading"><div><h1>{f.rainTitle}</h1><p>{f.rainSubtitle}</p></div></div>
    <div className="eval-controls">
      <label>{f.zone}<select aria-label={f.zone} value={region} onChange={event => {
        setRegion(event.target.value); setPeriod(0); setActive(0);
      }}>{Object.entries(f.regions).map(([id, title]) => <option value={id} key={id}>{title}</option>)}</select></label>
      <label>{f.period}<select aria-label={f.period} value={period} disabled={!window}
        onChange={e => { setPeriod(Number(e.target.value)); setActive(0); }}>
        {report.periods.map((w, i) => <option key={i} value={i}>{w.start}–{w.end}</option>)}
      </select></label>
      <span>{report.cells.length} / {report.eligible} {f.cells}</span>
      <a href="/flow/rain.json" download>{f.report} ↓</a>
    </div>
    {!window ? <p role="status">{c.unavailable}</p> : <>
      <div className="member-summary">{series.map(id =>
        <section key={id} className={id === "GPCP" ? "member-ref" : "member-stat"}>
          <div><span>{id} · {id === "GPCP" ? "v2.3" : "r1i1p1f1"}</span>
          <strong>{num(window.metrics[id].mean, 1)} <small>{f.year}</small></strong></div>
          <small>{f.mean}</small>
        </section>)}</div>
      <div className="rain-grid">
        <section className="panel eval-chart" data-model={model}>
          <div className="eval-heading">
            <div className="switch">{[true, false].map(v => <button key={String(v)} aria-pressed={cycle === v}
              onClick={() => { setCycle(v); setActive(0); }}>{v ? f.seasonal : f.annual}</button>)}</div>
            <div className="switch">{models.map(m => <button key={m} aria-pressed={m === model}
              onClick={() => setModel(m)}>{m}</button>)}</div>
          </div>
          <div className="eval-key"><span>━━ {model}</span><span>┅┅ GPCP</span></div>
          <SeriesChart values={window.metrics[model][metric]} comparison={window.metrics.GPCP[metric]}
            names={[model, "GPCP"]} units={units} active={active} onSelect={setActive} dates={dates}
            label={cycle ? f.seasonal : f.annual} seriesColor={model === "MIROC6" ? "#f0c788" : "#a4befb"}
            format={v => num(v)} />
          <div className="eval-years">{dates.map((d, i) => {
            const last = dates.length - 1;
            const step = cycle ? 3 : dates.length > 18 ? 7 : 5;
            return (i === last || (i % step === 0 && last - i >= step - 1)) &&
              <span style={{ left: (100 * i / last) + "%" }} key={d}>{d}</span>;
          })}</div>
        </section>
        <section className="panel eval-table">
          <h2>{c.table}</h2>
          <table><thead><tr><th>{window.start}–{window.end}</th>{models.map(m => <th key={m}>{m}</th>)}</tr></thead>
          <tbody>{rows.map(([key, title, unit]) => <tr key={key}><th scope="row">{title} <small>{unit}</small></th>
            {models.map(m => <td key={m}>{num(window.metrics[m][key], key === "seasonal" ? 3 : 1)}</td>)}</tr>)}</tbody></table>
          <p>{f.interpretation}</p>
        </section>
      </div>
      <p>{f.limits}</p>
      <details className="panel"><summary>{f.reference}</summary>
        <p>{f.leap} · +{num(report.leap_effect_mm_year, 4)} {f.year}</p>
        <p><a href="https://doi.org/10.7289/V56971M6">GPCP v2.3 · NOAA PSL</a> · {" "}
          <a href="https://doi.org/10.22033/ESGF/CMIP6.5603">MIROC6</a> · {" "}
          <a href="https://doi.org/10.22033/ESGF/CMIP6.6595">MPI-ESM1-2-LR</a></p>
      </details>
    </>}
  </div>;
}
