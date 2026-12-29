import { useState } from "react";
import snapshot from "./evaluation.json";
import sensitivity from "./sensitivity.json";
import members from "./members.json";
import { MemberTrends, MemberTable, models, type Model, type SampleRuns } from "./MemberTrends";
import { evaluationCopy } from "./evaluationCopy";
import type { Language } from "./i18n";
import { SeriesChart } from "./SeriesChart";
import "./evaluation.css";

type Report = typeof snapshot.reports[number];
type Study = typeof sensitivity.cases[number];
type Mode = "station" | "paired" | "expanded";
const modes: Mode[] = ["station", "paired", "expanded"];
type Sample = Report | Study["paired"] | Study["expanded"];

function Mask({ report, background, label, differences, language }: {
  report: Sample; background: number[]; label: string; differences?: number[]; language: Language;
}) {
  const valid = new Set(report.cells);
  const eligible = new Set(report.eligible_cells);
  const [west, east, south, north] = report.bounds;
  const view = differences && report.region !== "all"
    ? [175 + west, 85 - north, east - west + 10, north - south + 10].join(" ")
    : "0 0 360 180";
  return <svg viewBox={view} role="img" aria-label={label} className="evaluation-mask">
    {[60, 120, 180, 240, 300].map(x => <path key={x} d={"M" + x + " 0v180"} stroke="#263848" />)}
    {[45, 90, 135].map(y => <path key={y} d={"M0 " + y + "h360"} stroke="#263848" />)}
    {background.map(id => {
      const diff = differences?.[report.cells.indexOf(id)];
      const colour = diff === undefined ? undefined : "color-mix(in srgb, " +
        (diff < 0 ? "#2685db" : "#cf4425") + " " + Math.min(100, Math.abs(diff) * 100 / 0.3) + "%, #f8f2e8)";
      return <rect key={id} x={id % 72 * 5} y={175 - Math.floor(id / 72) * 5}
        width="4.65" height="4.65" fill={colour ?? (differences ? "#374b5f" :
          valid.has(id) ? "#79d6d1" : eligible.has(id) ? "#e9ab6a" : "#374b5f")}>
        {diff !== undefined && <title>{Math.floor(id / 72) * 5 - 87.5}°, {id % 72 * 5 - 177.5}° ·{" "}
          {diff.toLocaleString(language, { maximumFractionDigits: 3 })} {evaluationCopy[language].decade}</title>}
      </rect>;
    })}
    {report.region !== "all" && <rect x={180 + west} y={90 - north} width={east - west}
      height={north - south} fill="none" stroke="#fff" vectorEffect="non-scaling-stroke" />}</svg>;
}

function contrasts(station: Report, study: Study) {
  const changes = (from: Sample, to: Sample) => models.map(model => {
    const first = from.metrics[model], last = to.metrics[model];
    if (!first || !last) return null;
    return Number((last.trend_difference - first.trend_difference).toFixed(8));
  });
  return {
    models, units: "degrees C per decade",
    paired_minus_station: changes(station, study.paired),
    expanded_minus_paired: changes(study.paired, study.expanded),
  };
}

function download(report: Report, study: Study, selected: Mode, sample: SampleRuns | undefined,
                  model: Model, run: string) {
  const payload = JSON.stringify({ ...snapshot, reports: [report], selected,
    ensemble: { ...members, cases: sample ? [sample] : [], plotted: sample ? { model, run } : null },
    trend_difference_changes: contrasts(report, study),
    sensitivity: { ...sensitivity, cases: [study] } }, null, 2);
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([payload], { type: "application/json" }));
  link.download = ["CMIP6", report.region, report.start, report.end, report.threshold, selected].join("-") + ".json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

export default function Evaluation({ language }: { language: Language }) {
  const t = evaluationCopy[language];
  const [region, setRegion] = useState("all");
  const [start, setStart] = useState(1961);
  const [threshold, setThreshold] = useState(95);
  const [model, setModel] = useState<Model>("MIROC6");
  const [run, setRun] = useState("mean");
  const [year, setYear] = useState(1994);
  const reports = snapshot.reports.filter(r => r.start === start && r.threshold === threshold);
  const [mode, setMode] = useState<Mode>("station");
  const [showTrend, setShowTrend] = useState(false);
  const station = reports.find(r => r.region === region)!;
  const study = sensitivity.cases.find(r => r.region === region && r.start === start && r.threshold === threshold)!;
  const samples = { station, paired: study.paired, expanded: study.expanded };
  const effects = contrasts(station, study);
  const report = samples[mode];
  const sample = members.cases.find(c => c.region === region && c.start === start &&
    c.threshold === threshold && c.mode === mode);
  const runs = sample ? Object.entries(sample.models[model].members) : [];
  const activeRun = runs.find(([name]) => name === run)?.[1];
  const series = runs[0]?.[1].annual.map((_, i) => runs.map(([, item]) => item.annual[i])) ?? [];
  const band = series.map((values): [number, number] => [Math.min(...values), Math.max(...values)]);
  const annual = activeRun?.annual ?? series.map(values => values.reduce((a, b) => a + b) / values.length);
  const runTitle = activeRun ? run : t.meanRun;
  const seriesColor = model === "MIROC6" ? "#f0c788" : "#a4befb";
  const { metrics } = report;
  const reference = mode === "station" ? "CRUTEM5" : "HadCRUT5";
  const observed = mode === "station" ? station.metrics.CRUTEM5 : study[mode].metrics.HadCRUT5;
  const trends = mode === "station" ? study.station_trends : study[mode].trends;
  const referenceSlopes = mode === "station" ? study.station_trends.CRUTEM5 : study[mode].trends.HadCRUT5;
  const differences = showTrend && observed && referenceSlopes
    ? trends[model]?.map((value, i) => value - referenceSlopes[i]) : undefined;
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
      <label>{t.sample}<select value={mode} onChange={e => setMode(e.target.value as Mode)}>
        {modes.map(key => <option key={key} value={key}>{t.modes[key]}</option>)}
      </select></label>
      <button onClick={() => download(station, study, mode, sample, model, run)}>{t.download} ↓</button>
    </div>
    {sample && <MemberTrends language={language} sample={sample} onSelect={(m, name) => {
      setModel(m); setRun(name);
    }} />}
    <div className="eval-grid">
      <section className="panel eval-chart" data-model={model}>
        {observed && metrics[model] && sample ? <>
          <div className="eval-heading">
            <h2>{t.chart} · °C</h2>
            <div className="run-controls"><div className="switch" role="group" aria-label={t.model}>
              {models.map(m => <button key={m} aria-pressed={model === m} onClick={() => setModel(m)}>{m}</button>)}
            </div><select aria-label={t.run} value={run} onChange={event => setRun(event.target.value)}>
              <option value="mean">{t.meanRun}</option>
              {runs.map(([name]) => <option key={name}>{name}</option>)}
            </select></div>
          </div>
          <div className="eval-key"><span>━━ {model} · {runTitle}</span><span>┅┅ {reference}</span>
            <span className="spread-key">{t.spread}</span></div>
          <SeriesChart values={annual} comparison={observed.annual} bounds={band} seriesColor={seriesColor}
            dates={observed.annual.map((_, i) => String(start + i))}
            names={[model + " · " + runTitle, reference]} active={year - start} label={t.chart} units="°C"
            format={v => v == null ? "—" : number(v, 2)} onSelect={i => setYear(start + i)} />
          <div className="eval-years">{[0, 1, 2, 3, 4].map(i =>
            <span key={i}>{Math.round(start + (1994 - start) * i / 4)}</span>)}</div>
          <p>{t.caveat} {t.key}</p>
          <MemberTable sample={sample} language={language} />
        </> : <div role="status"><h2>{t.unavailable}</h2><p>{t.rules}</p>
          {mode === "paired" && <p>{t.unavailablePair}</p>}</div>}
        {mode !== "station" && <p className="eval-shared">{t.shared}</p>}
        <p>{t.warning}</p>
      </section>
      <section className="panel eval-coverage">
        <h2>{t.coverage}</h2>
        <div className="eval-heading"><strong>{retained}</strong>
          <span>{report.count} / {report.eligible} {t.cells}</span></div>
        {observed && <div className="switch">
          <button aria-pressed={!showTrend} onClick={() => setShowTrend(false)}>{t.supportMap}</button>
          <button aria-pressed={showTrend} onClick={() => setShowTrend(true)}>{t.trendMap}</button>
        </div>}
        <Mask report={report} background={reports.find(r => r.region === "all")!.eligible_cells}
          language={language} differences={differences}
          label={differences ? t.trendMap + " " + model : t.coverage + " " + retained} />
        {differences ? <>
          <div className="eval-ramp"><span>−{number(.3, 1)}</span><span>0</span><span>+{number(.3, 1)}</span></div>
          <p>{model} (r1i1p1f1) − {reference} · {t.decade}</p><p>{t.trendHint}</p>
        </> : <div className="eval-key"><span>■ {t.missing}</span><span>■ {t.retained}</span></div>}
        <p>{number(report.retained_km2 / 1e6, 2)} / {number(report.eligible_km2 / 1e6, 2)} {t.area}</p>
        <p>{t.mask}</p>
      </section>
      {observed && <section className="panel eval-table">
        <h2>{t.table} · r1i1p1f1</h2><p>{t.sign}</p>
        <table><thead><tr><th>{start}–1994</th><th scope="col">{reference}</th>{models.map(s => <th scope="col" key={s}>{s}</th>)}</tr></thead>
          <tbody>{rows.map(([key, title, unit]) =>
            <tr key={key}><th scope="row">{title} <small>{unit}</small></th>
              <td>{key === "trend" || key === "mean" || key === "variability" || key === "seasonal_range"
                ? number(observed[key]) : "—"}</td>
              {models.map(s => {
                const value = metrics[s]?.[key];
                return <td key={s}>{value == null ? "—" : Array.isArray(value)
                  ? "[" + value.map(v => number(v)).join(" … ") + "]" : number(value)}</td>;
              })}</tr>)}</tbody>
        </table>
      </section>}
      <section className="panel eval-table eval-sensitivity">
        <h2>{t.sensitivity} · r1i1p1f1 · {t.decade}</h2>
        <p>{t.sign} {t.compare}</p>
        <table><thead><tr><th>{t.sample}</th><th>{t.cells}</th>{models.map(s => <th key={s}>{s}</th>)}</tr></thead>
          <tbody>{modes.map(key => <tr key={key} className={mode === key ? "current" : ""}>
            <th scope="row"><button onClick={() => setMode(key)} aria-pressed={mode === key}>{t.modes[key]}</button></th>
            <td>{samples[key].count}</td>
            {models.map(s => {
              const m = samples[key].metrics[s];
              return <td key={s}>{m ? number(m.trend_difference) : "—"}</td>;
            })}
          </tr>)}</tbody>
          <tfoot>{([["paired_minus_station", t.analysisEffect], ["expanded_minus_paired", t.areaEffect]] as const)
            .map(([key, title]) => <tr key={key}><th scope="row" colSpan={2}>{title}</th>
              {effects[key].map((v, i) => <td key={models[i]}>{v === null ? "—" : number(v)}</td>)}</tr>)}</tfoot>
        </table>
        <p>{t.shared}</p>
      </section>
    </div>
    <details className="panel"><summary>{t.methods}</summary>
      <p>{t.details}</p><p>{t.rules}</p><p>{t.uncertainty}</p>
      <p>{snapshot.reference.credit}</p><p>{sensitivity.credit}</p>
      <p><a href={snapshot.protocol} target="_blank" rel="noreferrer">{t.protocol} ↗</a> · {" "}
        <a href="https://doi.org/10.1029/2019JD032352">CRUTEM5</a> · {" "}
        <a href="https://doi.org/10.1029/2019JD032361">HadCRUT5</a> · {" "}
        <a href="https://doi.org/10.22033/ESGF/CMIP6.5603">MIROC6</a> · {" "}
        <a href="https://doi.org/10.22033/ESGF/CMIP6.6595">MPI-ESM1-2-LR</a> · {" "}
        <a href={snapshot.derived_license}>CC BY-SA 4.0</a></p>
    </details>
  </div>;
}
