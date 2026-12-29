import { useState } from "react";
import type { Language } from "./i18n";
import { oceanCopy } from "./oceanCopy";
import { evaluationCopy } from "./evaluationCopy";
import { SeriesChart } from "./SeriesChart";
import data from "./ocean.json";
import "./evaluation.css";
import "./ocean.css";

const models = ["MIROC6", "MPI-ESM1-2-LR"] as const;
const series = ["HadSST4", ...models] as const;
type Report = typeof data.reports[number];
const blocked = new Set<number>(Object.values(data.models).flatMap(m => m.blocked_targets));
const eligible = data.reports.find(r => r.region === "belt")!.eligible;

function Coverage({ report, label }: { report: Report; label: string }) {
  const valid = new Set(report.cells);
  const local = new Set(report.eligible);
  const [west, east, south, north] = report.bounds;
  const boxes = west < east ? [[west, east]] : [[west, 180], [-180, east]];
  return <svg className="sea-mask" viewBox="0 28 360 124" role="img" aria-label={label}>
    {[40, 65, 90, 115, 140].map(y => <path key={y} d={"M0 " + y + "h360"} stroke="#233f54" />)}
    {[60, 120, 180, 240, 300].map(x => <path key={x} d={"M" + x + " 28v124"} stroke="#233f54" />)}
    {[...eligible, ...blocked].map(id => <rect key={id}
      x={id % 72 * 5} y={175 - Math.floor(id / 72) * 5} width="4.6" height="4.6"
      fill={blocked.has(id) ? "#c39fff" : valid.has(id) ? "#55d9cc" : local.has(id) ? "#eeaa65" : "#274361"} />)}
    {boxes.map(([x, end]) => <rect key={x} x={180 + x} y={90 - north} width={end - x}
      height={north - south} fill="none" stroke="#f1fafc" strokeOpacity=".7" vectorEffect="non-scaling-stroke" />)}
  </svg>;
}

function save(report: Report) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([JSON.stringify({ ...data, reports: [report] }, null, 2)],
    { type: "application/json" }));
  link.download = "HadSST4-" + report.region + (report.strict ? "-complete" : "-matched") + ".json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

export default function Ocean({ language }: { language: Language }) {
  const t = oceanCopy[language], c = evaluationCopy[language];
  const [region, setRegion] = useState("belt");
  const [strict, setStrict] = useState(false);
  const [active, setActive] = useState(33);
  const [model, setModel] = useState<typeof models[number]>("MIROC6");
  const report = data.reports.find(r => r.region === region && r.strict === strict)!;
  const metrics = report.metrics;
  const scale = Math.max(.01, ...series.flatMap(s => metrics[s]?.annual.map(Math.abs) ?? []));
  const number = (v: number, precision = 3) => v.toLocaleString(language,
    { minimumFractionDigits: precision, maximumFractionDigits: precision });
  const percent = (v: number) => number(100 * v, 1) + " %";
  const rows = [["difference", c.difference, c.decade], ["interval", c.interval, c.decade],
    ["bias", c.bias, "°C"], ["rmse", c.rmse, "°C"]] as const;
  return <div className="evaluation ocean">
    <div className="page-heading"><div><h1>{t.title}</h1><p>{t.subtitle}</p></div></div>
    <div className="eval-controls">
      <label>{t.basin}<select value={region} onChange={e => setRegion(e.target.value)}>
        {Object.entries(t.regions).map(([id, name]) => <option value={id} key={id}>{name}</option>)}
      </select></label>
      <div className="sea-sample"><span>{t.sampling}</span>
        <div className="switch" role="group" aria-label={t.sampling}>
          <button aria-pressed={!strict} onClick={() => setStrict(false)}>{t.matched}</button>
          <button aria-pressed={strict} onClick={() => setStrict(true)}>{t.strict}</button>
        </div>
      </div>
      <button onClick={() => save(report)}>{c.download} ↓</button>
    </div>
    {metrics.HadSST4 && <div className="member-summary">{series.map(name =>
      <section key={name} className={name === "HadSST4" ? "member-ref" : "member-stat"}>
      <div><span>{name} · {name === "HadSST4" ? t.reference : "r1i1p1f1"}</span>
      <strong>{number(metrics[name]!.trend)} <small>{c.decade}</small></strong></div>
      <svg viewBox="0 0 120 50" aria-hidden="true">
        <path d="M0 25H120" stroke="currentColor" strokeDasharray="2 3" opacity=".45" />
        <polyline fill="none" stroke="currentColor" strokeWidth="1.5" points={
          metrics[name]!.annual.map((v, i) => [120 * i / 33, 25 - v * 22 / scale].join(",")).join(" ")} />
      </svg>
    </section>)}</div>}
    <div className="eval-grid">
      <section className="panel eval-chart" data-model={model}>
        {metrics.HadSST4 && metrics[model] ? <>
          <div className="eval-heading"><h2>{c.chart} · °C</h2>
            <div className="switch" role="group" aria-label={c.model}>
              {models.map(m => <button key={m} aria-pressed={m === model} onClick={() => setModel(m)}>{m}</button>)}
            </div></div>
          <div className="eval-key"><span>━━ {model}</span><span>┅┅ HadSST4</span></div>
          <SeriesChart values={metrics[model].annual} comparison={metrics.HadSST4.annual}
            dates={metrics.HadSST4.annual.map((_, i) => String(i + 1961))}
            names={[model, "HadSST4"]} active={active} onSelect={setActive} label={c.chart} units="°C"
            seriesColor={model === "MIROC6" ? "#f0c788" : "#a4befb"} format={v => v == null ? "—" : number(v, 2)} />
          <div className="eval-years"><span>1961</span><span>1972</span><span>1983</span><span>1994</span></div>
        </> : <div role="status"><h2>{c.unavailable}</h2><p>{t.requirements}</p></div>}
        <p>{strict ? t.all : t.paired}</p><p>{t.limit}</p>
      </section>
      <section className="panel eval-coverage">
        <h2>{c.coverage}</h2><div className="eval-heading"><strong>{percent(report.coverage)}</strong>
          <span>{report.cells.length} / {report.eligible.length} {c.cells}</span></div>
        <Coverage report={report} label={c.coverage + " " + percent(report.coverage)} />
        <div className="eval-key"><span>■ {t.missing}</span><span>■ {t.retained}</span>
          <span className="blocked">■ {t.excluded}</span></div>
        <dl className="facts">
          <div><dt>{t.area}</dt><dd>{number(report.area_km2 / 1e6, 2)} {c.area}</dd></div>
          <div><dt>{t.minimum}</dt><dd>{report.cells.length ? percent(report.min_monthly) : "—"}</dd></div>
        </dl><p>{t.rule}</p>
      </section>
      {metrics.HadSST4 && <section className="panel eval-table">
        <h2>{c.table}</h2><p>{t.bias}</p>
        <table><thead><tr><th>1961–1994</th>{models.map(m => <th key={m}>{m}</th>)}</tr></thead>
          <tbody>{rows.map(([key, title, unit]) => <tr key={key}>
            <th scope="row">{title} <small>{unit}</small></th>
            {models.map(m => {
              const value = metrics[m]![key];
              return <td key={m}>{Array.isArray(value) ? "[" + value.map(v => number(v)).join(" … ") + "]" : number(value)}</td>;
            })}</tr>)}</tbody></table>
      </section>}
    </div>
    <details className="panel"><summary>{t.methods}</summary>
      <p>{t.method} {t.blocked} · {blocked.size}</p><p>{t.requirements}</p><p>{c.uncertainty}</p>
      <p>{data.reference.credit}</p><p>
        <a href="https://doi.org/10.1029/2018JD029867">Kennedy et al. (2019)</a> · {" "}
        <a href="https://doi.org/10.1002/joc.70388">Sandford &amp; Rayner (2026)</a> · {" "}
        <a href={data.derived_license}>CC BY-SA 4.0</a></p>
    </details>
  </div>;
}
