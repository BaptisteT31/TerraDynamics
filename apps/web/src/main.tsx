import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";
import { createRoot } from "react-dom/client";
import { CanvasMap } from "./maps/CanvasMap";
import { useWind } from "./maps/wind";
import { currentMonths, currentPalette, currentSeries, useCurrents, usePressure } from "./maps/flowData";
import { flowCopy } from "./flowCopy";
import "./flow.css";
import { views } from "./maps/views";
import type { MapView, Region } from "./maps/views";
import { SeriesChart } from "./SeriesChart";
import { evaluationCopy } from "./evaluationCopy";
import { API, DEFAULT_LOCATION } from "./types";
import type { Catalog, Location, MapProps, Period, Series, Variable } from "./types";
import { copy, monthLabel } from "./i18n";
import type { Language } from "./i18n";
import "./style.css";

const Globe = lazy(() => import("./maps/CesiumMap"));
const Evaluation = lazy(() => import("./Evaluation"));
const Ocean = lazy(() => import("./Ocean"));
const Rain = lazy(() => import("./Rain"));
type CameraAction = MapProps["cameraAction"];

async function get<T>(path: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(API + path, { signal });
  if (!response.ok) throw new Error(String(response.status));
  return response.json() as Promise<T>;
}

function App() {
  const [language, setLanguage] = useState<Language>(() => localStorage.getItem("terra-language") === "en" ? "en" : "fr");
  const t = copy[language];
  const f = flowCopy[language];
  const [marine, setMarine] = useState(false);
  const [month, setMonth] = useState(currentMonths[0].id);
  const [rainTest, setRainTest] = useState(false);
  const [particles, setParticles] = useState(false);
  const [currentMotion, setCurrentMotion] = useState(() => !matchMedia("(prefers-reduced-motion: reduce)").matches);
  const [currentArrows, setCurrentArrows] = useState(() => matchMedia("(prefers-reduced-motion: reduce)").matches);
  const [isobars, setIsobars] = useState(false);
  const [evaluating, setEvaluating] = useState(false);
  const [ocean, setOcean] = useState(false);
  const [catalog, setCatalog] = useState<Catalog>();
  const [showHistory, setShowHistory] = useState(false);
  const history = !marine && (showHistory || !catalog?.products.length) ? catalog?.history : undefined;
  const [historyYear, setHistoryYear] = useState("");
  const [variable, setVariable] = useState<Variable>("tas");
  const variables = useMemo(() => [...new Set(catalog?.products.map(item => item.variable.id))], [catalog]);
  const activeVariable = variables.includes(variable) ? variable : variables[0];
  const variableProducts = useMemo(() => catalog?.products.filter(item =>
    item.variable.id === activeVariable) ?? [], [catalog, activeVariable]);
  const isWind = !marine && !history && activeVariable === "wind";
  const isRain = !marine && !history && activeVariable === "pr";
  const [arrows, setArrows] = useState(true);
  const drawArrows = marine ? currentArrows : arrows;
  const moving = marine ? currentMotion : particles;
  const [spacing, setSpacing] = useState(37);
  const [graticule, setGraticule] = useState(false);
  const [expanded, setExpanded] = useState(false);
  useEffect(() => {
    if (!expanded) return;
    const close = (e: KeyboardEvent) => { if (e.key === "Escape") setExpanded(false); };
    document.addEventListener("keydown", close);
    return () => document.removeEventListener("keydown", close);
  }, [expanded]);
  const [model, setModel] = useState("MIROC6");
  const [scenario, setScenario] = useState("ssp245");
  const modelOptions = useMemo(() => [...new Set(variableProducts.map(item => item.model.id))],
    [variableProducts]);
  const activeModel = modelOptions.includes(model) ? model : modelOptions[0];
  const modelProducts = useMemo(() => variableProducts.filter(item => item.model.id === activeModel),
    [variableProducts, activeModel]);
  const product = modelProducts.find(item => item.scenario.id === scenario) ?? modelProducts[0];
  const [requestedPeriod, setPeriod] = useState<Period>("annual");
  const periods: Period[] = marine ? ["monthly"] : history ? ["annual"] : [...new Set(product?.frames.map(frame => frame.period ?? "monthly"))];
  const period = periods.includes(requestedPeriod) ? requestedPeriod : periods[0];
  const frames: Omit<import("./types").Frame, "start" | "end">[] = useMemo(() => marine ? currentMonths : history?.frames ?? product?.frames.filter(item => (item.period ?? "monthly") === period)
    ?? [], [history, product, period, marine]);
  const comparable = !marine && !history && period && (
    catalog?.comparisons_by_variable?.[activeVariable]?.[activeModel]?.includes(period)
    ?? (activeVariable === "tas" && (catalog?.comparisons_by_model?.[activeModel]?.includes(period)
      ?? (activeModel === "MIROC6" && period === "monthly" && catalog?.comparison_available))));
  const other = comparable ? modelProducts.find(item => item.scenario.id !== product?.scenario.id) : undefined;
  const [showDifference, setShowDifference] = useState(false);
  const differenceStyle = other && catalog?.difference_styles?.[activeVariable];
  const difference = showDifference ? differenceStyle : undefined;
  const differenceQuery = new URLSearchParams({ model: activeModel, variable: activeVariable, period }).toString();
  const [error, setError] = useState(false);
  const [time, setTime] = useState("2100");
  const [playing, setPlaying] = useState(false);
  const [mode, setMode] = useState<MapView>("globe");
  const [region, setRegion] = useState<Region>("world");
  const [outlines, setOutlines] = useState(true);
  const [atlasPoint, setAtlasPoint] = useState<Location>(DEFAULT_LOCATION);
  const [seaPoint, setSeaPoint] = useState<Location>({ lat: 35.25, lon: -74.75 });
  const selected = marine ? seaPoint : atlasPoint;
  const setSelected = marine ? setSeaPoint : setAtlasPoint;
  const pointQuery = new URLSearchParams({ lat: String(selected.lat), lon: String(selected.lon) });
  const differenceSeriesPath = difference ? "/difference/series?" + differenceQuery + "&" + pointQuery : undefined;
  const derivedPath = history ? "/history/series?" + pointQuery : differenceSeriesPath;
  const [derivedResult, setDerivedResult] = useState<{ path: string; series?: Series }>();
  const [pointResult, setSeries] = useState<{
    location: Location; model: string; variable: Variable; period: Period; series: Record<string, Series>;
  }>();
  const [seriesError, setSeriesError] = useState(false);
  const [cameraAction, setCameraAction] = useState<CameraAction>({ id: 0, kind: "home" });
  const [mapState, setMapState] = useState<"loading" | "ready" | "error">("loading");
  const [autoFallback, setAutoFallback] = useState(false);

  useEffect(() => {
    if (!derivedPath) return;
    const request = new AbortController();
    get<Series>(derivedPath, request.signal)
      .then(series => { if (!request.signal.aborted) setDerivedResult({ path: derivedPath, series }); })
      .catch(() => {
        if (!request.signal.aborted) setDerivedResult({ path: derivedPath });
      });
    return () => request.abort();
  }, [derivedPath]);

  useEffect(() => {
    document.documentElement.lang = language;
    localStorage.setItem("terra-language", language);
  }, [language]);

  useEffect(() => {
    const request = new AbortController();
    get<Catalog>("/catalog", request.signal)
      .then(result => { if (!result.products[0] && !result.history) setError(true); else setCatalog(result); })
      .catch(() => { if (!request.signal.aborted) setError(true); });
    return () => request.abort();
  }, []);

  useEffect(() => {
    if (marine || history || !modelProducts.length || !period) return;
    const request = new AbortController();
    setSeries(undefined);
    setSeriesError(false);
    const requested = modelProducts.filter(item => item.frames.some(frame =>
      (frame.period ?? "monthly") === period)).map(async item => {
      const id = item.scenario.id;
      const query = new URLSearchParams({
        lat: String(selected.lat), lon: String(selected.lon), scenario: id, model: activeModel, period,
        variable: activeVariable,
      });
      return [id, await get<Series>("/series?" + query, request.signal)] as const;
    });
    Promise.allSettled(requested).then(results => {
      if (request.signal.aborted) return;
      const records = Object.fromEntries(results.flatMap(result =>
        result.status === "fulfilled" ? [result.value] : []));
      setSeries({ location: selected, model: activeModel, variable: activeVariable, period, series: records });
      setSeriesError(results.some(result => result.status === "rejected"));
    });
    return () => request.abort();
  }, [activeModel, activeVariable, modelProducts, period, selected, history, marine]);

  const count = frames.length;
  const foundIndex = frames.findIndex(item => item.id === (marine ? month : history ? historyYear : time));
  const activeIndex = foundIndex >= 0 ? foundIndex : period === "annual" ? count - 1 : 0;
  useEffect(() => {
    if (!playing || count < 2 || mapState !== "ready") return;
    const timer = window.setTimeout(() => {
      const next = frames[(activeIndex + 1) % count].id;
      if (marine) setMonth(next);
      else if (history) setHistoryYear(next);
      else setTime(next);
      setMapState("loading");
    }, 850);
    return () => clearTimeout(timer);
  }, [playing, count, frames, marine, history, activeIndex, mapState]);

  const ready = useCallback(() => setMapState("ready"), []);
  const flatFailure = useCallback(() => setMapState("error"), []);
  const globeFailure = useCallback(() => {
    setAutoFallback(true);
    setMode("flat");
    setMapState("loading");
  }, []);

  function selectFrame(index: number) {
    setPlaying(false);
    if (index === activeIndex) return;
    if (marine) setMonth(frames[index].id);
    else if (history) setHistoryYear(frames[index].id);
    else setTime(frames[index].id);
    setMapState("loading");
  }

  function selectPeriod(value: Period) {
    if (value === period) return;
    setPlaying(false);
    setPeriod(value);
    setTime(value === "annual" ? "2100" : "2100-01");
    setMapState("loading");
  }

  function selectVariable(id: Variable) {
    if (id === activeVariable) return;
    setPlaying(false);
    setVariable(id);
    setMapState("loading");
  }

  function selectModel(id: string) {
    if (id === activeModel) return;
    setPlaying(false);
    setModel(id);
    setMapState("loading");
  }

  function selectScenario(id: string) {
    if (id === product?.scenario.id) return;
    setPlaying(false);
    if (!difference) setMapState("loading");
    setScenario(id);
  }

  function switchMap(value: MapView) {
    if (value === mode) return;
    setAutoFallback(false);
    setMode(value);
    if (mode === "flat" || value === "flat") setMapState("loading");
  }

  function changeCamera(kind: CameraAction["kind"]) {
    setCameraAction(previous => ({ id: previous.id + 1, kind }));
  }

  const formatter = new Intl.NumberFormat(language, { maximumFractionDigits: 2, minimumFractionDigits: 2 });
  const num = (value: number | null | undefined) => value == null ? "—" : formatter.format(value);
  const pair = (location: Location) => num(location.lat) + "°, " + num(location.lon) + "°";
  const frame = frames[activeIndex];
  const records = pointResult?.location === selected && pointResult.model === activeModel
    && pointResult.period === period && pointResult.variable === activeVariable
    ? pointResult.series : undefined;
  const frameLabel = (id: string, format: "short" | "long" = "long") =>
    id.length === 4 ? id : monthLabel(marine ? "2000-" + id.slice(-2) : id, language, format);
  const titlePeriod = marine ? f.series : period === "annual" ? t.annualSeries : t.monthly;
  const timeRange = marine ? f.climate : period === "annual" && frames.length
    ? frames[0].id + "–" + frames.at(-1)!.id : "2100";
  const tickStep = history ? 25 : count > 40 ? 15 : 5;
  const ticks = frames.map((item, index) => ({ item, index })).filter(({ index }) =>
    period === "monthly" || index % tickStep === 0 || index === frames.length - 1);
  const activeDerived = derivedResult?.path === derivedPath ? derivedResult : undefined;
  const currents = useCurrents(marine && !evaluating);
  const series = marine ? currents ? currentSeries(currents, selected) : undefined
    : derivedPath ? activeDerived?.series : product && records?.[product.scenario.id];
  const otherSeries = !difference && other ? records?.[other.scenario.id] : undefined;
  const selectedPoint = series?.values.find(item => item.id === frame?.id);
  const selectedValue = selectedPoint?.value;
  const units = marine ? "cm/s" : history ? "°C" : difference?.units ?? product?.variable.units ?? "";
  const otherValue = otherSeries?.values.find(item => item.id === frame?.id)?.value;
  const selectedPilot = selected.lat === DEFAULT_LOCATION.lat && selected.lon === DEFAULT_LOCATION.lon;
  const style = difference ?? product?.render;
  const palette = marine ? currentPalette : history?.palette ?? (period === "monthly" ? style?.monthly_palette : undefined) ?? style?.palette ?? [];
  const rainLegend = period === "annual" ? t.rainYearLegend : t.rainMonthLegend;
  const legend = marine ? f.marineLegend : history ? t.historyLegend : difference ? t.differenceOrder + " (" + units + ")" : isRain ? rainLegend : isWind ? t.windLegend : t.legend;
  const legendTicks = marine ? ["0", "25", "50", "75", "≥100"] : difference || history ? palette.map(([value], index) => {
    const bound = index === 0 ? "≤" : index === palette.length - 1 ? "≥" : "";
    return bound + (value > 0 ? "+" : "") + value;
  }) : isRain ? (period === "annual" ? ["0", "1000", "2000", "3000", "≥4000"] : ["0", "100", "200", "300", "≥400"])
    : isWind ? ["0", "3", "6", "9", "12", "≥15"] : ["≤−55", "−30", "−5", "20", "≥45"];
  const windUrl = !evaluating && isWind && (arrows || particles) && !difference && frame && product
    ? API + "/wind/" + frame.id + ".bin?" + new URLSearchParams({
      scenario: product.scenario.id, model: product.model.id }) : undefined;
  const wind = useWind(windUrl, product?.revision);
  const vectors = marine ? currents?.[activeIndex] : wind?.field;
  const useIsobars = !evaluating && isWind && !difference && isobars;
  const pressure = usePressure(useIsobars, product, frame?.id);
  const map = frame && (product || history || marine) ? {
    frameUrl: marine ? "/flow/current-" + frame.id.slice(-2) + ".png" : history ? API + "/history/frames/" + frame.id + ".png"
      : difference ? API + "/difference/frames/" + frame.id + ".png?" + differenceQuery
      : API + "/frames/" + frame.id + ".png?" + new URLSearchParams({
      scenario: product.scenario.id, model: product.model.id, variable: activeVariable,
    }),
    selected, outlines, wind: drawArrows ? vectors : undefined, spacing, graticule, onSelect: setSelected, onReady: ready,
    particles: moving ? vectors : undefined, pressure: pressure?.lines,
    cameraAction, region, label: marine || history || difference || isRain ? legend : isWind ? t.windMapLabel : t.mapLabel,
  } : null;

  function movePoint(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const lat = Number(values.get("lat"));
    const lon = Number(values.get("lon"));
    if (Number.isFinite(lat) && Number.isFinite(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180) {
      setSelected({ lat, lon });
    }
  }

  return <>
    <header className="topbar">
      <div className="brand"><span className="brand-mark" aria-hidden="true" />
        <span>Terra<span className="brand-accent">Dynamics</span></span></div>
      <span className="top-divider" />
      <span className="top-section">{t.explorer}</span>
      <div className="top-actions">
        {(product || history) && <span className="local-status"><span aria-hidden="true" />{t.local}</span>}
        <div className="switch language-switch" aria-label={language === "fr" ? "Langue" : "Language"}>
          <button type="button" aria-pressed={language === "fr"} onClick={() => setLanguage("fr")}>FR</button>
          <button type="button" aria-pressed={language === "en"} onClick={() => setLanguage("en")}>EN</button>
        </div>
      </div>
    </header>
    <main className="workspace">
      {catalog?.history && <div className="origin-bar">
        <div className="switch" role="group" aria-label={t.dataType}>
          {[true, false].map(historical =>
            <button type="button" key={String(historical)} disabled={!historical && !product}
              aria-pressed={!evaluating && !marine && Boolean(history) === historical} onClick={() => {
                setEvaluating(false);
                setMarine(false);
                if (!marine && Boolean(history) === historical) return;
                setPlaying(false);
                setShowHistory(historical);
                setMapState("loading");
              }}>{historical ? t.record : t.projections}
              <span>{historical ? catalog.history!.frames[0].id + "–" + catalog.history!.frames.at(-1)!.id
                : product && product.frames[0].id.slice(0, 4) + (product.frames[0].period === "annual" ? "–2100" : "")}</span>
            </button>)}
          <button type="button" aria-pressed={marine && !evaluating} onClick={() => {
            if (marine && !evaluating) return;
            setPlaying(false); setMarine(true); setEvaluating(false); setMapState("loading");
          }}>{f.currents}<span>{f.climate}</span></button>
          <button type="button" aria-pressed={evaluating} onClick={() => {
            setPlaying(false);
            setEvaluating(true);
          }}>{evaluationCopy[language].tab}<span>{!evaluating ? "1901–2014" : rainTest ? "1979–2014" : ocean ? "1961–1994" : "1901–1994"}</span></button>
        </div>
        {evaluating && <div className="switch domain-switch" role="group" aria-label={t.domain}>
          <button aria-pressed={!ocean && !rainTest} onClick={() => {setRainTest(false); setOcean(false);}}>{t.land}</button>
          <button aria-pressed={ocean && !rainTest} onClick={() => {setRainTest(false); setOcean(true);}}>{t.sea}</button>
          <button aria-pressed={rainTest} onClick={() => setRainTest(true)}>{f.rainTab}</button>
        </div>}
        <span>{evaluating ? rainTest ? f.rainNote : ocean ? t.seaNote : evaluationCopy[language].note : marine ? f.marineNote : !product ? t.noProjection : history ? t.historyLabel + " · " + history.id : t.projectionNote}</span>
      </div>}
      {evaluating ? <Suspense fallback={<p role="status">{t.loadingData}</p>}>
        {rainTest ? <Rain language={language} /> : ocean ? <Ocean language={language} /> : <Evaluation language={language} />}
      </Suspense> : <>
      <div className="page-heading">
        <div><h1>{marine ? f.title : history ? t.historyTitle : isRain ? t.rain : isWind ? t.windTitle : t.title}</h1>
          <p>{marine ? f.intro : history ? t.historyIntro : isRain ? period === "annual" ? t.rainAnnual : t.rainMonthly
            : isWind ? t.windIntro : period === "annual" ? t.annualIntro : t.intro}</p></div>
        {product && !marine && !history && <div className="project-id">
          <span className="project-type">{t.projection}</span>
          {variables.length > 1 && <div className="switch variable-switch" role="group" aria-label={t.variable}>
            {variables.map(id => <button type="button" key={id}
              aria-pressed={id === activeVariable} onClick={() => selectVariable(id)}>
              <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                <path d={id === "tas" ? "M9 13V5a3 3 0 0 1 6 0v8a5 5 0 1 1-6 0M12 9v9m6-12h2m-2 4h1"
                  : id === "pr" ? "M5 14a4 4 0 0 1 1-8 6 6 0 0 1 11 1 3.5 3.5 0 0 1 1 7M9 13l-2 5m6-3-2 6m6-8-2 5"
                  : "M3 8h10a3 3 0 1 0-3-3M2 12h17a3 3 0 1 0-2-5M5 16h9a3 3 0 1 1-3 3"} />
              </svg>{id === "tas" ? t.temperature : id === "pr" ? t.rain : t.wind}
            </button>)}
          </div>}
          {modelOptions.length > 1 && <label className="model-select">
            <span>{t.model}</span>
            <select value={activeModel} onChange={event => selectModel(event.target.value)}>
              {modelOptions.map(id => <option key={id}>{id}</option>)}
            </select>
          </label>}
          {modelProducts.length > 1
            ? <div className="switch scenario-switch" role="group" aria-label={t.experiment}>
                {modelProducts.map(item => <button type="button" key={item.id}
                  aria-pressed={item.scenario.id === product.scenario.id}
                  onClick={() => selectScenario(item.scenario.id)}>{item.scenario.label}</button>)}
              </div>
            : <span className="scenario-code">{product.scenario.label}</span>}
        </div>}
      </div>
      {!product && !marine && !history && <div className="notice" role={error ? "alert" : "status"}>{error ? t.failed : t.loadingData}</div>}
      {frame && map && <div className="workspace-grid">
        <section className="map-card" aria-label={t.explorer} data-expanded={expanded}>
          <div className="map-header">
            <div className="map-navigation">
              <div className="switch view-switch" role="group" aria-label={t.mapViews}>
                {(["globe", "flat", "oblique"] as const).map(value =>
                  <button type="button" key={value} aria-pressed={mode === value}
                    onClick={() => switchMap(value)}>{t[value]}</button>)}
              </div>
              <label className="region-select">
                <span>{t.mapRegion}</span>
                <select value={region} onChange={event => setRegion(event.target.value as Region)}>
                  {(Object.keys(views) as Region[]).map(id => <option key={id} value={id}>{t.regions[id]}</option>)}
                </select>
              </label>
            </div>
            <div className="overlay-controls">
              {differenceStyle && <div className="switch" role="group" aria-label={t.fieldView}>
                {[false, true].map(value => <button key={String(value)} type="button"
                  aria-pressed={value === showDifference} onClick={() => {
                    if (value === showDifference) return;
                    setShowDifference(value);
                    setPlaying(false);
                    setMapState("loading");
                  }}>{value ? t.differenceField : t.absoluteField}</button>)}
              </div>}
              {(isWind || marine) && !difference && <div className="vector-controls">
                <label className="check" title={f.moving}>
                  <input type="checkbox" checked={moving} onChange={event => {
                    (marine ? setCurrentMotion : setParticles)(event.target.checked);
                  }} />{f.particles}
                </label>
                <label className="check" title={marine ? f.marineData : t.windSampling}>
                  <input type="checkbox" checked={drawArrows} onChange={event => (marine ? setCurrentArrows : setArrows)(event.target.checked)} />{t.arrows}
                </label>
                {(moving || drawArrows) && <select aria-label={t.density} title={t.density} value={spacing}
                  onChange={event => setSpacing(Number(event.target.value))}>
                  <option value="54">{t.sparse}</option><option value="37">{t.normal}</option>
                  <option value="26">{t.dense}</option>
                </select>}
              </div>}
              {isWind && !difference && <label className="check" title={f.pressureInfo}>
                <input type="checkbox" checked={isobars} onChange={e => setIsobars(e.target.checked)} />{f.pressure}
              </label>}
              <label className="check"><input type="checkbox" checked={outlines}
                onChange={event => setOutlines(event.target.checked)} />{t.outline}</label>
              <label className="check" title={t.gridHint}><input type="checkbox" checked={graticule}
                onChange={event => setGraticule(event.target.checked)} />{t.graticule}</label>
            </div>
            {autoFallback && <div className="fallback" role="status">{t.mapUnavailable}</div>}
          </div>
          <div className="map-surface" aria-busy={mapState === "loading"} data-state={mapState}
            data-view={mode} data-region={region}>
            {mode !== "flat"
              ? <Suspense fallback={null}><Globe {...map} oblique={mode === "oblique"} onFailure={globeFailure} /></Suspense>
              : <CanvasMap {...map} onFailure={flatFailure} />}
            <div className="map-date"><strong>{frameLabel(frame.id)}</strong>
              <span>{period === "annual" ? isRain ? t.rainTotal : t.annualMean : marine ? f.climate : frame.id.slice(0, 4)}</span></div>
            {mapState !== "ready" && <div className="map-message" role="status">
              {mapState === "loading" ? t.loading : t.flatUnavailable}
            </div>}
            <div className="map-controls">
              <button type="button" aria-label={expanded ? t.collapse : t.expand} title={expanded ? t.collapse : t.expand}
                aria-pressed={expanded} onClick={() => setExpanded(!expanded)}>
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                  strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d={expanded ? "M3 9h6V3m6 0v6h6M3 15h6v6m6 0v-6h6" : "M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6"} />
                </svg>
              </button>
              <button type="button" aria-label={t.zoomIn} title={t.zoomIn} onClick={() => changeCamera("in")}>+</button>
              <button type="button" aria-label={t.zoomOut} title={t.zoomOut} onClick={() => changeCamera("out")}>−</button>
              <button type="button" aria-label={t.reset} title={t.reset} onClick={() => changeCamera("home")}>⌾</button>
            </div>
            <div className="legend" aria-label={legend}>
              <span>{legend}</span>
              <div className="legend-gradient" style={{ background: "linear-gradient(to right, " + palette.map(
                ([value, color], _, all) => color + " " + ((value - all[0][0]) * 100 / (all.at(-1)![0] - all[0][0])) + "%"
              ).join(", ") + ")" }} />
              <div className="legend-ticks">{legendTicks.map(tick => <span key={tick}>{tick}</span>)}</div>
              {useIsobars && <div className="wind-key isobar-key">{!pressure ? t.loadingData : pressure.lines ? f.pressureKey : f.noPressure}</div>}
              {windUrl && <div className="wind-key" role="status">{!wind ? t.loadingData
                : !wind.field ? t.windUnavailable : <><b aria-hidden="true">⟶</b> {t.windKey}</>}</div>}
            </div>
            {outlines && <span className="attribution">Natural Earth · 1:50M</span>}
          </div>
          <div className="timeline">
            <button type="button" className="play" aria-label={playing ? t.pause : t.play}
              title={playing ? t.pause : t.play} onClick={() => setPlaying(value => !value)}>
              <span aria-hidden="true">{playing ? "Ⅱ" : "▶"}</span>
            </button>
            <div className="month-track">
              <div className="timeline-head">
                <label htmlFor="time-slider">{marine ? f.byMonth : history ? t.historyYear : period === "annual" ? t.timelineAnnual : t.timeline}
                  {!marine && <strong>{timeRange}</strong>}</label>
                {moving && vectors && <span className="motion-note">{f.moving}</span>}
                {period === "annual" && <select className="year-picker" aria-label={t.year}
                  value={activeIndex} onChange={event => selectFrame(Number(event.target.value))}>
                  {frames.map((item, index) => <option value={index} key={item.id}>{item.id}</option>)}
                </select>}
                {periods.length > 1 && <div className="switch period-switch" role="group" aria-label={t.period}>
                  {periods.map(value => <button type="button" key={value}
                    aria-pressed={value === period} onClick={() => selectPeriod(value)}>
                    {value === "annual" ? t.annual : t.monthlyPeriod}</button>)}
                </div>}
              </div>
              <input id="time-slider" type="range" min={0} max={count - 1} step={1} value={activeIndex}
                aria-valuetext={frameLabel(frame.id) + (!marine && period === "monthly" ? " " + frame.id.slice(0, 4) : "")}
                onChange={event => selectFrame(Number(event.target.value))} />
              <div className="month-ticks" data-period={period}
                style={{ gridTemplateColumns: "repeat(" + ticks.length + ", minmax(0, 1fr))" }}>
                {ticks.map(({item, index}) =>
                  <button type="button" key={item.id} className={index === activeIndex ? "current" : ""}
                    aria-label={frameLabel(item.id) + (!marine && period === "monthly" ? " " + item.id.slice(0, 4) : "")}
                    aria-current={index === activeIndex ? "date" : undefined}
                    onClick={() => selectFrame(index)}>{frameLabel(item.id, "short").replace(".", "")}</button>
                )}
              </div>
            </div>
          </div>
        </section>

        <aside className="inspector">
          {history && <section className="panel history-panel">
            <div className="global-row"><span>{t.worldAnomaly} · {frame.id}</span>
              <strong>{num(frame.global_mean_c)} <small>°C</small></strong></div>
            <SeriesChart values={frames.map(item => item.global_mean_c ?? null)}
              bounds={frames.map(item => [item.lower_c!, item.upper_c!])}
              active={activeIndex} dates={frames.map(item => item.id)} names={[t.worldAnomaly]}
              label={t.worldAnomaly} units={units} format={num} onSelect={selectFrame} />
            <div className="chart-time"><span>{frames[0].id}</span><span>{frames.at(-1)!.id}</span></div>
            <p className="history-interval">{t.confidence} · {num(frame.lower_c)} / {num(frame.upper_c)} °C</p>
            <p className="native">{t.areaValid} · {num((frame.area_fraction ?? 0) * 100)} %</p>
          </section>}
          <section className="panel point-panel">
            <div className="point-actions">
              <p className="eyebrow"><span className="target-icon" aria-hidden="true">⌖</span> {t.selected}</p>
              <button onClick={() => changeCamera("focus")}>{t.centerPoint}</button>
            </div>
            <h2>{selectedPilot ? t.location : pair(selected)}</h2>
            <p className="coords">{selectedPilot ? pair(selected) : t.help}</p>
            {difference && <p className="native">{t.differenceOrder}</p>}
            {history && <p className="native">{t.localAnomaly} · 1961–1990</p>}
            <div className="measurement" aria-live="polite">
              <strong>{num(selectedValue)}</strong><span>{units}</span>
            </div>
            {!difference && other && <div className="comparison-value">
              <span>{other.scenario.label}</span><strong>{num(otherValue)} {units}</strong>
            </div>}
            {series ? <p className="native">{series.native_cell ? <>{marine ? f.cell : t.native} <strong>{pair(series.native_cell)}</strong></>
              : t.outsideGrid}</p>
              : <p className="native" role="status">{(marine ? currents === null : derivedPath ? activeDerived : seriesError)
                ? t.seriesFailed : t.loadingSeries}</p>}
            {history && selectedValue === null && <p className="native">{t.noCell}</p>}
            {marine && selectedValue === null && <p className="native">{f.marineMissing}</p>}
            {marine && selectedPoint?.toward_deg != null && <div className="comparison-value">
              <span>{f.toward}</span><strong>{selectedPoint.toward_deg}°</strong>
            </div>}
            {isWind && !difference && selectedPoint && selectedPoint.value !== null && <div className="wind-readout">
              <svg className="wind-dial" viewBox="-36 -36 72 72" aria-hidden="true">
                <circle r="28" fill="#102536" stroke="#486579" />
                <circle r="25" fill="none" stroke="#7296ac" strokeWidth="4" strokeDasharray="1 8.82" />
                <text x="0" y="-19" textAnchor="middle" fill="#cfe4ee" fontSize="9">{t.north}</text>
                {selectedPoint.from_deg != null && <path transform={"rotate(" + (selectedPoint.from_deg + 180) + ")"}
                  d="M0 -17L7 9L0 5L-7 9Z" fill="#85f8dd" />}
              </svg>
              <dl className="facts wind-components">
              <div><dt>{t.eastward}</dt><dd>{num(selectedPoint.eastward_mps)} m/s</dd></div>
              <div><dt>{t.northward}</dt><dd>{num(selectedPoint.northward_mps)} m/s</dd></div>
              <div><dt title={t.directionHint}>{t.directionFrom}</dt><dd>{selectedPoint.from_deg == null
                ? "—" : selectedPoint.from_deg + "°"}</dd></div>
            </dl></div>}
            <div className="chart-section">
              <div className="chart-heading"><h3>{titlePeriod}</h3><span>{timeRange}</span></div>
              {series && <SeriesChart values={series.values.map(item => item.value)}
                comparison={otherSeries?.values.map(item => item.value)} active={activeIndex}
                dates={frames.map(item => frameLabel(item.id))}
                names={marine ? [f.velocity] : history ? [t.localAnomaly] : difference ? [t.differenceOrder] : otherSeries && other
                  ? [product.scenario.label, other.scenario.label] : [product.scenario.label]}
                label={[titlePeriod, marine ? f.velocity : history ? t.localAnomaly : difference ? t.differenceOrder : product.scenario.label,
                  otherSeries && other?.scenario.label].filter(Boolean).join(" · ")}
                units={units} format={num} onSelect={selectFrame} />}
              {otherSeries && <div className="series-key"><span>{product.scenario.label}</span>
                <span>{other!.scenario.label}</span></div>}
              <div className="chart-time"><span>{frameLabel(frames[0].id, "short")}</span>
                <span>{frameLabel(frames.at(-1)!.id, "short")}</span></div>
            </div>
            {series && differenceSeriesPath && <div className="series-downloads">
              <a href={API + differenceSeriesPath} download="terradynamics-scenario-difference.json">{t.differenceDownload}</a>
            </div>}
            {history && series && <div className="series-downloads">
              <a href={API + derivedPath + "&export=true"} download="hadcrut5-annual.json">{t.historyExport}</a>
            </div>}
            {marine && series && <div className="series-downloads"><a download="NOAA-GDP-current.json"
              href={"data:application/json;charset=utf-8," + encodeURIComponent(JSON.stringify({
                units: series.units, values: series.values, aggregated_cell: series.native_cell,
                query: selected, source: "NOAA GDP 3.10, monthly means through February 2023",
                citation: "https://doi.org/10.1016/j.dsr.2017.04.009", license: "https://creativecommons.org/licenses/by/4.0/",
                method: "Complete 2x2 area means. Speed cm/s, components m/s, bearing toward clockwise from north."
              }))}>{f.exportSeries} ↓</a></div>}
            {series && !marine && !history && !difference && <div className="series-downloads" role="group" aria-label={t.downloadSeries}>
              {[product, ...(other && otherSeries ? [other] : [])].map(item =>
                <a key={item.id} href={API + "/series?" + new URLSearchParams({
                  lat: String(selected.lat), lon: String(selected.lon), model: item.model.id,
                  scenario: item.scenario.id, variable: item.variable.id, period, format: "csv",
                })}>{t.downloadSeries} · {item.scenario.label}</a>)}
            </div>}
            <details className="coordinates">
              <summary>{t.enterCoordinates}</summary>
              <form key={pair(selected)} onSubmit={movePoint}>
                <label>Latitude<input required name="lat" type="number" step="any" min="-90" max="90" defaultValue={selected.lat} /></label>
                <label>Longitude<input required name="lon" type="number" step="any" min="-180" max="180" defaultValue={selected.lon} /></label>
                <button type="submit">{t.showCoordinates}</button>
              </form>
            </details>
          </section>

          {marine ? <section className="panel context-panel">
            <h2>NOAA · Global Drifter Program</h2>
            <p className="native">{f.marineData}</p>
            <div className="source-details"><a href="https://doi.org/10.1016/j.dsr.2017.04.009">Laurindo et al. (2017) ↗</a>
              <a href="https://erddap.aoml.noaa.gov/gdp/erddap/griddap/drifter_monthlymeans.html">NOAA / AOML · CC BY 4.0 ↗</a>
              <a href="/flow/manifest.json" download>{f.manifest} ↓</a></div>
          </section> : history ? <section className="panel context-panel">
            <h2>{history.id}</h2>
            <p className="native">{t.historyMethod}</p>
            <details className="source-details">
              <summary>{t.source}</summary>
              <p>{t.historyDetails}</p>
              <p>{history.acknowledgement}</p>
              <a href="https://doi.org/10.1029/2019JD032361" target="_blank" rel="noreferrer">{t.sourcePaper} ↗</a>
              <a href={history.terms} target="_blank" rel="noreferrer">{t.terms} ↗</a>
              <a href={API + "/history/manifest"} download="hadcrut5-manifest.json">{t.download} ↓</a>
            </details>
          </section> : <section className="panel context-panel">
            {difference ? <p className="native">{t.differenceNote} {isWind && t.windDifferenceNote}</p>
              : <div className="global-row"><span>{isWind ? t.windMean : product.spatial_support
              && product.spatial_support.coverage_fraction < 0.999999 ? t.globalCovered : t.global}</span>
              <strong>{num(isRain ? frame.global_mean_mm : isWind ? frame.global_mean_mps : frame.global_mean_c)} <small>{units}</small></strong></div>}
            {useIsobars && <p className="native">{f.pressureInfo} <a download href="/flow/manifest.json">{f.manifest} ↓</a></p>}
            <h2>{t.dataset}</h2>
            <dl className="facts">
              <div><dt>{t.model}</dt><dd>{product.model.id}</dd></div>
              <div><dt>{t.grid}</dt><dd>{product.model.shape.join(" × ")}</dd></div>
              <div><dt>{t.nominal}</dt><dd>{product.model.nominal_resolution}</dd></div>
            </dl>
            {!difference && <details className="source-details">
              <summary>{t.source}</summary>
              <dl className="facts">
                <div><dt>{t.member}</dt><dd>{product.model.member}</dd></div>
                <div><dt>{t.calendar}</dt><dd>{product.variable.calendar}</dd></div>
                <div><dt>{t.version}</dt><dd>{product.sources.cmip6.version}</dd></div>
                <div><dt>{t.license}</dt><dd>{product.sources.cmip6.licence}</dd></div>
                <div><dt>{t.image}</dt><dd>{product.render.size.join(" × ")} px</dd></div>
                {product.spatial_support && <div><dt>{t.coverage}</dt><dd>{new Intl.NumberFormat(language, {
                  style: "percent", maximumFractionDigits: 3,
                }).format(product.spatial_support.coverage_fraction)}</dd></div>}
              </dl>
              <p>{t.method} {isRain ? t.rainMethod : isWind ? t.windMethod + " " + t.windSampling : period === "annual" && t.annualMethod}</p>
              <a href={product.sources.cmip6.documentation} target="_blank" rel="noreferrer">{t.literature} ↗</a>
              <a href={API + "/manifest?" + new URLSearchParams({
                scenario: product.scenario.id, model: product.model.id, variable: activeVariable,
              })}>{t.download} ↓</a>
            </details>}
          </section>}
        </aside>
      </div>}
      </>}
    </main>
  </>;
}

createRoot(document.getElementById("root")!).render(<App />);
