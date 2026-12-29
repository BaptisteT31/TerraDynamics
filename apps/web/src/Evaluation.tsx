import { useState } from "react";
import snapshot from "./evaluation.json";
import { evaluationCopy } from "./evaluationCopy";
import type { Language } from "./i18n";
import { SeriesChart } from "./SeriesChart";
import "./evaluation.css";

const models = ["MIROC6", "MPI-ESM1-2-LR"] as const;
const series = ["CRUTEM5", ...models] as const;
type Report = typeof snapshot.reports[number];

function Mask({ report, background, label }: { report: Report; background: number[]; label: string }) {
  const valid = new Set(report.cells);
  const eligible = new Set(report.eligible_cells);
  const [west, east, south, north] = report.bounds;
  return <svg viewBox="0 0 360 180" role="img" aria-label={label} className="evaluation-mask">
    {[60, 120, 180, 240, 300].map(x => <path key={x} d={"M" + x + " 0v180"} stroke="#263848" />)}
    {[45, 90, 135].map(y => <path key={y} d={"M0 " + y + "h360"} stroke="#263848" />)}
    {background.map(id => <rect key={id} x={id % 72 * 5} y={175 - Math.floor(id / 72) * 5}
      width="4.65" height="4.65" fill={valid.has(id) ? "#79d6d1" : eligible.has(id) ? "#e9ab6a" : "#374b5f"} />)}
    {report.region !== "all" && <rect x={180 + west} y={90 - north} width={east - west}
      height={north - south} fill="none" stroke="#fff" />}</svg>;
}

function download(report: Report) {
  const payload = JSON.stringify({ ...snapshot, reports: [report] }, null, 2);
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([payload], { type: "application/json" }));
  link.download = ["CMIP6", report.region, report.start, report.end, report.threshold].join("-") + ".json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

export default function Evaluation({ language }: { language: Language }) {
  const t = evaluationCopy[language];
  const [region, setRegion] = useState("all");
  const [start, setStart] = useState(1961);
  const [threshold, setThreshold] = useState(95);
  const [model, setModel] = useState<typeof models[number]>("MIROC6");
  const [year, setYear] = useState(1994);
  const reports = snapshot.reports.filter(r => r.start === start && r.threshold === threshold);
  const report = reports.find(r => r.region === region)!;
  const { metrics } = report;
  const number = (v: number, precision = 3) => v.toLocaleString(language,
    { minimumFractionDigits: precision, maximumFractionDigits: precision });
  const retained = number(report.coverage * 100, 1) + " %";
  const rows = [
    ["trend", t.trend, t.decade], ["trend_difference", t.difference, t.decade],
    ["interval", t.interval, t.decade], ["mean", t.mean, "°C"], ["bias", t.bias, "°C"],
    ["rmse", t.rmse, "°C"], ["variability", t.variability, "°C"], ["seasonal_range", t.seasonal_range, "°C"],
  ] as const;
  return <div className="evaluation">
    <div className="page-heading"><div><h1>{t.title}</h1><p>{t.subtitle}</p></div></div>
    <div className="eval-controls">
      <label>{t.region}<select value={region} onChange={e => setRegion(e.target.value)}>
        {Object.entries(t.regions).map(([id, name]) => <option key={id} value={id}>{name}</option>)}
      </select></label>
      <label>{t.period}<select value={start} onChange={e => {
        setStart(+e.target.value); setYear(Math.max(year, +e.target.value));
      }}>
        {[1961, 1901].map(y => <option key={y} value={y}>{y}–1994</option>)}
      </select></label>
      <label>{t.threshold}<select value={threshold} onChange={e => setThreshold(+e.target.value)}>
        {[95, 99].map(n => <option key={n} value={n}>{n} %</option>)}
      </select></label>
      <button onClick={() => download(report)}>{t.download} ↓</button>
    </div>
    <div className="eval-grid">
      <section className="panel eval-chart">
        {metrics.CRUTEM5 ? <>
          <div className="eval-heading">
            <h2>{t.chart} · °C</h2>
            <div className="switch" role="group" aria-label={t.model}>
              {models.map(m => <button key={m} aria-pressed={model === m} onClick={() => setModel(m)}>{m}</button>)}
            </div>
          </div>
          <div className="eval-key"><span>━━ {model}</span><span>┅┅ CRUTEM5</span></div>
          <SeriesChart values={metrics[model].annual} comparison={metrics.CRUTEM5.annual}
            dates={metrics.CRUTEM5.annual.map((_, i) => String(start + i))}
            names={[model, "CRUTEM5"]} active={year - start} label={t.chart} units="°C"
            format={v => v == null ? "—" : number(v, 2)} onSelect={i => setYear(start + i)} />
          <div className="eval-years">{[0, 1, 2, 3, 4].map(i =>
            <span key={i}>{Math.round(start + (1994 - start) * i / 4)}</span>)}</div>
        </> : <div role="status"><h2>{t.unavailable}</h2><p>{t.rules}</p></div>}
        <p>{t.warning}</p>
      </section>
      <section className="panel eval-coverage">
        <h2>{t.coverage}</h2>
        <div className="eval-heading"><strong>{retained}</strong>
          <span>{report.count} / {report.eligible} {t.cells}</span></div>
        <Mask report={report} background={reports.find(r => r.region === "all")!.eligible_cells}
          label={t.coverage + " " + retained} />
        <div className="eval-key"><span>■ {t.missing}</span><span>■ {t.retained}</span></div>
        <p>{number(report.retained_km2 / 1e6, 2)} / {number(report.eligible_km2 / 1e6, 2)} {t.area}</p>
        <p>{t.mask}</p>
      </section>
      {metrics.CRUTEM5 && <section className="panel eval-table">
        <h2>{t.table}</h2><p>{t.sign}</p>
        <table><thead><tr><th>{start}–1994</th>{series.map(s => <th scope="col" key={s}>{s}</th>)}</tr></thead>
          <tbody>{rows.map(([key, title, unit]) =>
            <tr key={key}><th scope="row">{title} <small>{unit}</small></th>
              {series.map(s => {
                const m = metrics[s];
                const value = key === "trend" || key === "mean" || key === "variability" || key === "seasonal_range"
                  ? m[key] : s === "CRUTEM5" ? undefined : metrics[s][key];
                return <td key={s}>{value == null ? "—" : Array.isArray(value)
                  ? "[" + value.map(v => number(v)).join(" … ") + "]" : number(value)}</td>;
              })}</tr>)}</tbody>
        </table>
      </section>}
    </div>
    <details className="panel"><summary>{t.methods}</summary>
      <p>{t.details}</p><p>{t.rules}</p><p>{t.uncertainty}</p>
      <p>{snapshot.reference.credit}</p>
      <p><a href={snapshot.protocol} target="_blank" rel="noreferrer">{t.protocol} ↗</a> · {" "}
        <a href="https://doi.org/10.1029/2019JD032352">CRUTEM5</a> · {" "}
        <a href="https://doi.org/10.22033/ESGF/CMIP6.5603">MIROC6</a> · {" "}
        <a href="https://doi.org/10.22033/ESGF/CMIP6.6595">MPI-ESM1-2-LR</a> · {" "}
        <a href={snapshot.derived_license}>CC BY-SA 4.0</a></p>
    </details>
  </div>;
}
