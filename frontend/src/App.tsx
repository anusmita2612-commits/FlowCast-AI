import { useEffect, useState } from 'react';

type Summary = { roads: number; samples: number; average_volume: number; average_speed: number; latest_volume: number; dominant_congestion: string; alert_roads: number; corridor_risk: number };
type AlertItem = { id: string; road_id: string; severity: string; vc_ratio: number; message: string; status: string };
type Recommendation = { id?: string; road_id: string; horizon_min: number; vc_ratio: number; action: string; reason: string; expected_effect: string; confidence: number };
type Segment = { road_id: string; road_name: string; status: string; vc_ratio: number; volume: number; speed: number };
type Trend = { labels: string[]; volume: number[]; speed: number[] };
type HeatCell = { road_id: string; time_bucket: string; vc_ratio: number; volume: number };
type CompareRow = { road_id: string; day?: string; timestamp?: string; volume: number; speed: number };
type Forecast = { timestamp: string; road_id: string; actual_volume: number; hist_gradient_boosting: number; gru: number; diffusion_gru: number; ensemble_mean: number; ensemble_spread: number };
type WeatherCondition = { weather_condition: string; samples: number; mean_volume: number; mean_speed: number; mean_visibility: number; mean_rainfall: number };
type ModelMetrics = { volume_rmse: number; volume_mae: number; volume_mape_pct: number | null; congestion_macro_f1: number | null; accident_roc_auc: number | null };
type Performance = { status: string; test_window?: string; metrics?: Record<string, ModelMetrics> };
type EvaluationDetail = { congestion_labels: string[]; congestion_confusion_matrix: number[][]; accident_confusion_matrix_at_0_5: number[][]; accident_roc_curve: { fpr: number[]; tpr: number[] }; accident_precision_recall_curve: { recall: number[]; precision: number[] } };
type Prediction = { road_id: string; forecast: { volume: number; speed?: number }; confidence: number; horizon_min: number; model_version?: string; interpolated?: boolean };
type Data = { summary: Summary | null; alerts: AlertItem[]; recommendations: Recommendation[]; segments: Segment[]; prediction: Prediction | null; trends: Trend | null; heatmap: HeatCell[]; comparison: CompareRow[]; performance: Performance | null; evaluationDetails: Record<string, EvaluationDetail>; importance: Record<string, number>; forecasts: Forecast[]; weather: WeatherCondition[]; qualityReport: string; modelCards: Record<string, string> };
const emptyData: Data = { summary: null, alerts: [], recommendations: [], segments: [], prediction: null, trends: null, heatmap: [], comparison: [], performance: null, evaluationDetails: {}, importance: {}, forecasts: [], weather: [], qualityReport: '', modelCards: {} };
const views = ['Live prediction', 'Historical trends', 'Congestion heatmap', 'Road comparison', 'Model performance', 'Feature importance', 'Forecast visualisation', 'Prediction confidence', 'Weather vs traffic', 'Data quality', 'Model cards'] as const;
type View = (typeof views)[number];
const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '');

function apiUrl(path: string) {
  return `${API_BASE_URL}${path}`;
}

async function getJson<T>(path: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(apiUrl(path), { signal });
  if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
  return response.json() as Promise<T>;
}

export default function App() {
  const [data, setData] = useState<Data>(emptyData);
  const [view, setView] = useState<View>('Live prediction');
  const [loadedViews, setLoadedViews] = useState<Set<View>>(() => new Set(['Live prediction']));
  const [loading, setLoading] = useState(true);
  const [viewLoading, setViewLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      getJson<Summary>('/api/v1/analytics/summary', controller.signal),
      getJson<AlertItem[]>('/api/v1/alerts', controller.signal),
      getJson<Recommendation[]>('/api/v1/recommendations?horizon=30', controller.signal),
      getJson<{ segments: Segment[] }>('/api/v1/segments', controller.signal),
      getJson<Prediction>('/api/v1/predictions', controller.signal),
    ]).then(([summary, alerts, recommendations, segments, prediction]) => {
      setData((current) => ({ ...current, summary, alerts, recommendations, segments: segments.segments, prediction }));
      setError(null);
    }).catch((reason: unknown) => {
      if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : 'Unable to load corridor data.');
    }).finally(() => {
      if (!controller.signal.aborted) setLoading(false);
    });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (loadedViews.has(view)) {
      setViewLoading(false);
      return;
    }
    const controller = new AbortController();
    let request: Promise<void>;
    setViewLoading(true);

    switch (view) {
      case 'Historical trends':
        request = getJson<Trend>('/api/v1/analytics/trends', controller.signal).then((trends) => setData((current) => ({ ...current, trends })));
        break;
      case 'Congestion heatmap':
        request = getJson<{ cells: HeatCell[] }>('/api/v1/analytics/heatmap', controller.signal).then(({ cells }) => setData((current) => ({ ...current, heatmap: cells })));
        break;
      case 'Road comparison':
        request = getJson<{ series: CompareRow[] }>('/api/v1/analytics/compare?road_ids=NL-001,NL-002,NL-003', controller.signal).then(({ series }) => setData((current) => ({ ...current, comparison: series })));
        break;
      case 'Model performance':
        request = Promise.all([
          getJson<Performance>('/api/v1/models/performance', controller.signal),
          getJson<Record<string, EvaluationDetail>>('/api/v1/models/evaluation-details', controller.signal),
        ]).then(([performance, evaluationDetails]) => setData((current) => ({ ...current, performance, evaluationDetails })));
        break;
      case 'Feature importance':
        request = getJson<Record<string, number>>('/api/v1/models/feature-importance', controller.signal).then((importance) => setData((current) => ({ ...current, importance })));
        break;
      case 'Forecast visualisation':
      case 'Prediction confidence':
        request = getJson<{ rows: Forecast[] }>('/api/v1/analytics/forecasts?limit=200', controller.signal).then(({ rows }) => setData((current) => ({ ...current, forecasts: rows })));
        break;
      case 'Weather vs traffic':
        request = getJson<{ conditions: WeatherCondition[] }>('/api/v1/analytics/weather-impact', controller.signal).then(({ conditions }) => setData((current) => ({ ...current, weather: conditions })));
        break;
      case 'Data quality':
        request = getJson<{ report: string }>('/api/v1/reports/data-quality', controller.signal).then(({ report }) => setData((current) => ({ ...current, qualityReport: report })));
        break;
      case 'Model cards':
        request = getJson<Record<string, string>>('/api/v1/models/cards', controller.signal).then((modelCards) => setData((current) => ({ ...current, modelCards })));
        break;
      default:
        request = Promise.resolve();
    }

    request.then(() => {
      if (!controller.signal.aborted) setLoadedViews((current) => new Set(current).add(view));
    }).catch((reason: unknown) => {
      if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : `Unable to load ${view.toLowerCase()}.`);
    }).finally(() => {
      if (!controller.signal.aborted) setViewLoading(false);
    });
    return () => controller.abort();
  }, [view, loadedViews]);

  async function updateAlert(alertId: string, status: 'acknowledged' | 'resolved') {
    const response = await fetch(apiUrl(`/api/v1/alerts/${alertId}`), { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status }) });
    if (!response.ok) throw new Error('Alert status could not be updated.');
    setData((current) => ({ ...current, alerts: current.alerts.filter((alert) => alert.id !== alertId) }));
  }

  return <main className="flowcast-frame min-h-screen p-4 md:p-8"><div className="flowcast-content mx-auto max-w-7xl">
    <header className="flowcast-header mb-6 flex flex-wrap items-end justify-between gap-4 border-b border-slate-700 pb-5"><div><p className="flowcast-eyebrow text-xs font-semibold uppercase tracking-[0.2em]">FlowCast <span>/</span> Northline Corridor</p><h1 className="mt-2 text-2xl font-bold md:text-3xl">Predictive traffic operations</h1><p className="flowcast-subtitle mt-1 text-sm">Corridor snapshot <span aria-hidden="true">·</span> 30-minute model horizon</p></div><div className="flex flex-wrap items-center gap-4"><a className="flowcast-export text-sm" href={apiUrl('/api/v1/reports/summary?format=csv')}><span aria-hidden="true">↓</span> Export CSV</a><div className="flowcast-connection flex items-center gap-2 text-sm" aria-live="polite"><span className={`h-2 w-2 rounded-full ${loading ? 'bg-amber-400' : error ? 'bg-red-400' : 'bg-emerald-400'}`} />{loading ? 'Loading corridor data' : error ? 'Data unavailable' : 'Data connected'}</div></div></header>
    {error && <div role="alert" className="mb-4 border-l-4 border-red-500 bg-red-950/40 px-4 py-3 text-sm">{error}</div>}
    <nav className="flowcast-tabs mb-6 flex gap-2 overflow-x-auto border-b border-slate-800 pb-2" aria-label="Analytics views">{views.map((item, index) => <button key={item} type="button" onClick={() => setView(item)} aria-pressed={view === item} className={`shrink-0 border-b-2 px-3 py-2 text-sm font-medium ${view === item ? 'border-cyan-400 text-cyan-300' : 'border-transparent text-slate-400 hover:text-white'}`}><span className="flowcast-tab-number">{String(index + 1).padStart(2, '0')}</span>{item}</button>)}</nav>
    <section aria-label={view} aria-busy={viewLoading}>
      {viewLoading && <p className="view-loading" role="status">Updating {view.toLowerCase()}…</p>}
      {view === 'Live prediction' && <LiveView data={data} onAlertUpdate={updateAlert} />}
      {view === 'Historical trends' && <TrendsView data={data} />}
      {view === 'Congestion heatmap' && <HeatmapView data={data} />}
      {view === 'Road comparison' && <CompareView data={data} />}
      {view === 'Model performance' && <PerformanceView data={data} />}
      {view === 'Feature importance' && <ImportanceView data={data} />}
      {view === 'Forecast visualisation' && <ForecastView data={data} />}
      {view === 'Prediction confidence' && <ConfidenceView data={data} />}
      {view === 'Weather vs traffic' && <WeatherView data={data} />}
      {view === 'Data quality' && <QualityView report={data.qualityReport} />}
      {view === 'Model cards' && <ModelCardsView cards={data.modelCards} />}
    </section>
  </div></main>;
}

function LiveView({ data, onAlertUpdate }: { data: Data; onAlertUpdate: (id: string, status: 'acknowledged' | 'resolved') => Promise<void> }) {
  const s = data.summary;
  return <><div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4"><Metric label="Latest mean volume" value={s ? `${Math.round(s.latest_volume).toLocaleString()} veh` : '—'} detail="Across latest road observations" /><Metric label="Mean speed" value={s ? `${s.average_speed.toFixed(1)} km/h` : '—'} detail={`${s?.samples.toLocaleString() ?? '—'} measured samples`} /><Metric label="Dominant congestion" value={s?.dominant_congestion ?? '—'} detail={`${s?.alert_roads ?? 0} roads over alert threshold`} /><Metric label="15-minute forecast" value={data.prediction ? `${Math.round(data.prediction.forecast.volume).toLocaleString()} veh` : '—'} detail={data.prediction ? `${data.prediction.road_id} / ${data.prediction.confidence.toFixed(2)} confidence` : 'Model output unavailable'} /></div>
    <div className="mt-7 grid gap-8 xl:grid-cols-[1.3fr_1fr]"><div><SectionTitle title="Segment status" meta={`${data.segments.length} roads`} /><div className="overflow-x-auto border-y border-slate-800"><table className="w-full min-w-[560px] text-left text-sm"><thead className="text-xs uppercase text-slate-500"><tr><th className="py-3">Road</th><th>Status</th><th>V/C</th><th>Volume</th><th>Speed</th></tr></thead><tbody>{data.segments.map((x) => <tr key={x.road_id} className="border-t border-slate-800/80"><td className="py-3"><strong>{x.road_id}</strong><span className="ml-2 text-slate-400">{x.road_name}</span></td><td><Severity value={x.status} /></td><td>{x.vc_ratio.toFixed(2)}</td><td>{Math.round(x.volume).toLocaleString()}</td><td>{x.speed.toFixed(1)} km/h</td></tr>)}</tbody></table></div></div>
    <div><SectionTitle title="Alerts & recommendations" meta={`${data.alerts.length} alerts`} />{data.alerts.length === 0 && <p className="border-y border-slate-800 py-4 text-sm text-slate-400">No active bottleneck alerts in the latest observed snapshot.</p>}{data.alerts.map((x) => <article key={x.id} className="border-b border-slate-800 py-3"><div className="flex justify-between gap-3"><div><Severity value={x.severity} /><p className="mt-1 text-sm font-semibold">{x.road_id} · V/C {x.vc_ratio.toFixed(2)}</p><p className="text-sm text-slate-400">{x.message}</p></div><div className="flex gap-2"><button className="text-xs text-cyan-300 hover:text-white" onClick={() => void onAlertUpdate(x.id, 'acknowledged')}>Acknowledge</button><button className="text-xs text-slate-400 hover:text-white" onClick={() => void onAlertUpdate(x.id, 'resolved')}>Resolve</button></div></div></article>)}<div className="mt-5 space-y-3">{data.recommendations.slice(0, 5).map((x) => <article key={x.id ?? x.road_id} className="border-l-2 border-amber-400 pl-3"><p className="text-sm font-semibold">{x.road_id}: {x.action}</p><p className="text-xs text-slate-400">{x.reason} · {Math.round(x.confidence * 100)}% rule confidence</p><p className="mt-1 text-xs text-slate-500">Expected effect: {x.expected_effect}</p></article>)}</div></div></div></>;
}

function TrendsView({ data }: { data: Data }) { return <><SectionTitle title="Historical traffic trends" meta="Daily means from observed sensor records" /><div className="grid gap-8 lg:grid-cols-2"><SeriesChart title="Mean daily volume" values={data.trends?.volume ?? []} labels={data.trends?.labels ?? []} color="bg-cyan-400" /><SeriesChart title="Mean daily speed" values={data.trends?.speed ?? []} labels={data.trends?.labels ?? []} color="bg-emerald-400" /></div></>; }
function HeatmapView({ data }: { data: Data }) { const roads = [...new Set(data.heatmap.map((x) => x.road_id))]; const times = [...new Set(data.heatmap.map((x) => x.time_bucket))].slice(-20); const values = new Map(data.heatmap.map((x) => [`${x.road_id}:${x.time_bucket}`, x.vc_ratio])); return <><SectionTitle title="Congestion heatmap" meta="Mean V/C by road and six-hour interval" /><div className="overflow-auto border-y border-slate-800"><table className="text-xs"><thead><tr><th className="sticky left-0 bg-slate-950 p-2 text-left">Road</th>{times.map((t) => <th key={t} className="min-w-20 p-2 font-normal text-slate-400">{t.slice(5, 16)}</th>)}</tr></thead><tbody>{roads.map((road) => <tr key={road} className="border-t border-slate-800"><th className="sticky left-0 bg-slate-950 p-2 text-left">{road}</th>{times.map((t) => { const ratio = values.get(`${road}:${t}`); return <td key={t} title={ratio === undefined ? 'No data' : `V/C ${ratio.toFixed(2)}`} className="p-1"><span className="block h-6 min-w-8" style={{ backgroundColor: ratio === undefined ? '#1e293b' : severityColor(ratio) }} /></td>; })}</tr>)}</tbody></table></div></>; }
function CompareView({ data }: { data: Data }) { const roads = [...new Set(data.comparison.map((x) => x.road_id))]; const maximum = Math.max(...data.comparison.map((x) => x.volume), 1); return <><SectionTitle title="Road comparison" meta="NL-001, NL-002, NL-003 · daily mean volume" /><div className="space-y-5">{roads.map((road) => { const rows = data.comparison.filter((x) => x.road_id === road); const mean = rows.reduce((sum, x) => sum + x.volume, 0) / Math.max(rows.length, 1); return <div key={road} className="grid grid-cols-[5rem_1fr_5rem] items-center gap-3"><strong className="text-sm">{road}</strong><div className="h-3 bg-slate-800"><div className="h-full bg-cyan-400" style={{ width: `${mean / maximum * 100}%` }} /></div><span className="text-right text-sm tabular-nums">{mean.toFixed(0)}</span></div>; })}</div><div className="mt-8 overflow-x-auto"><table className="w-full text-sm"><thead className="text-left text-xs uppercase text-slate-500"><tr><th className="py-2">Day</th><th>Road</th><th>Volume</th><th>Speed</th></tr></thead><tbody>{data.comparison.slice(-45).map((x, i) => <tr key={`${x.road_id}-${x.day ?? x.timestamp}-${i}`} className="border-t border-slate-800"><td className="py-2">{String(x.day ?? x.timestamp ?? '').slice(0, 10)}</td><td>{x.road_id}</td><td>{Number(x.volume).toFixed(1)}</td><td>{Number(x.speed).toFixed(1)} km/h</td></tr>)}</tbody></table></div></>; }
function PerformanceView({ data }: { data: Data }) {
  const p = data.performance;
  const detail = data.evaluationDetails.diffusion_gru ?? data.evaluationDetails.hist_gradient_boosting;
  return <><SectionTitle title="Model performance" meta={p?.test_window ? `Held-out: ${p.test_window}` : p?.status ?? 'No benchmark'} />
    <div className="overflow-x-auto border-y border-slate-800"><table className="w-full min-w-[680px] text-left text-sm"><thead className="text-xs uppercase text-slate-500"><tr><th className="py-3">Model</th><th>Volume RMSE</th><th>Volume MAPE</th><th>Congestion macro-F1</th><th>Accident ROC-AUC</th></tr></thead><tbody>{Object.entries(p?.metrics ?? {}).map(([name, x]) => <tr key={name} className="border-t border-slate-800"><th className="py-3">{name.replaceAll('_', ' ')}</th><td>{x.volume_rmse.toFixed(2)}</td><td>{x.volume_mape_pct == null ? 'N/A' : `${x.volume_mape_pct.toFixed(2)}%`}</td><td>{x.congestion_macro_f1 == null ? 'N/A' : x.congestion_macro_f1.toFixed(3)}</td><td>{x.accident_roc_auc == null ? 'N/A' : x.accident_roc_auc.toFixed(3)}</td></tr>)}</tbody></table></div>
    <div className="mt-8 grid gap-8 lg:grid-cols-3"><div><h3 className="mb-3 text-sm font-semibold">Congestion confusion matrix</h3><ConfusionMatrix labels={detail?.congestion_labels ?? []} matrix={detail?.congestion_confusion_matrix ?? []} /></div><div><h3 className="mb-3 text-sm font-semibold">Accident ROC</h3><CurveChart x={detail?.accident_roc_curve.fpr ?? []} y={detail?.accident_roc_curve.tpr ?? []} /></div><div><h3 className="mb-3 text-sm font-semibold">Accident precision / recall</h3><CurveChart x={detail?.accident_precision_recall_curve.recall ?? []} y={detail?.accident_precision_recall_curve.precision ?? []} /></div></div>
    <p className="mt-4 max-w-3xl text-sm text-slate-400">Curves use the held-out May labels. Congestion labels are recorded observations; accident classes are imbalanced. Metrics use chronological Jan–Mar training and May test data.</p>
  </>;
}

function ConfusionMatrix({ labels, matrix }: { labels: string[]; matrix: number[][] }) {
  if (!matrix.length) return <p className="text-sm text-slate-500">Confusion matrix unavailable.</p>;
  return <div className="overflow-x-auto"><table className="text-xs"><thead><tr><th className="p-2 text-slate-500">Actual / Pred.</th>{labels.map((label) => <th key={label} className="p-2 text-slate-400">{label}</th>)}</tr></thead><tbody>{matrix.map((row, i) => <tr key={labels[i]}><th className="p-2 text-left text-slate-400">{labels[i]}</th>{row.map((value, j) => <td key={`${i}-${j}`} className={`p-2 text-center ${i === j ? 'bg-emerald-900/50 text-emerald-200' : 'bg-slate-900 text-slate-300'}`}>{value.toLocaleString()}</td>)}</tr>)}</tbody></table></div>;
}

function CurveChart({ x, y }: { x: number[]; y: number[] }) {
  if (!x.length || !y.length) return <p className="text-sm text-slate-500">Curve unavailable.</p>;
  const points = x.map((value, i) => `${12 + value * 176},${188 - (y[i] ?? 0) * 176}`).join(' ');
  return <svg viewBox="0 0 200 200" className="h-48 w-full max-w-64 border-b border-l border-slate-700" role="img" aria-label="Held-out classification curve"><line x1="12" y1="188" x2="188" y2="12" stroke="#475569" strokeDasharray="4 4" /><polyline points={points} fill="none" stroke="#22d3ee" strokeWidth="2" vectorEffect="non-scaling-stroke" /></svg>;
}
function ImportanceView({ data }: { data: Data }) { const entries = Object.entries(data.importance).sort((a, b) => b[1] - a[1]); const maximum = Math.max(...entries.map((x) => x[1]), 1); return <><SectionTitle title="Feature importance" meta="Held-out permutation RMSE increase · volume model" /><div className="max-w-3xl space-y-4">{entries.map(([name, value]) => <div key={name} className="grid grid-cols-[8rem_1fr_5rem] items-center gap-3 text-sm"><span>{name.replaceAll('_', ' ')}</span><div className="h-3 bg-slate-800"><div className="h-full bg-amber-400" style={{ width: `${value / maximum * 100}%` }} /></div><span className="text-right tabular-nums">{value.toFixed(2)}</span></div>)}</div></>; }
function ForecastView({ data }: { data: Data }) { const rows = data.forecasts.slice(-100); const maximum = Math.max(...rows.map((x) => Math.max(x.actual_volume, x.ensemble_mean)), 1); return <><SectionTitle title="Forecast visualisation" meta={`${data.forecasts.length.toLocaleString()} held-out forecasts · latest 100 shown`} /><div className="space-y-1">{rows.slice(-32).map((x, i) => <div key={`${x.road_id}-${x.timestamp}-${i}`} className="grid grid-cols-[4rem_1fr_4rem_4rem] items-center gap-3 text-xs"><span className="text-slate-400">{x.road_id}</span><div className="relative h-5 bg-slate-900"><span className="absolute inset-y-0 left-0 bg-slate-500/60" style={{ width: `${x.actual_volume / maximum * 100}%` }} /><span className="absolute inset-y-1 left-0 bg-cyan-400" style={{ width: `${x.ensemble_mean / maximum * 100}%` }} /></div><span className="text-right">{x.actual_volume.toFixed(0)}</span><span className="text-right text-cyan-300">{x.ensemble_mean.toFixed(0)}</span></div>)}</div><p className="mt-3 text-xs text-slate-500">Gray: observed · Cyan: mean of benchmark model outputs.</p></>; }
function ConfidenceView({ data }: { data: Data }) { const rows = data.forecasts.slice(-80); const maximum = Math.max(...rows.map((x) => x.ensemble_mean + x.ensemble_spread), 1); return <><SectionTitle title="Prediction confidence" meta="Cross-model spread is descriptive, not a calibrated interval" /><div className="space-y-2">{rows.slice(-35).map((x, i) => <div key={`${x.road_id}-${x.timestamp}-${i}`} className="grid grid-cols-[4rem_1fr_6rem] items-center gap-3 text-xs"><span>{x.road_id}</span><div className="relative h-6 bg-slate-900"><span className="absolute inset-y-0 bg-cyan-500/30" style={{ left: `${Math.max(0, (x.ensemble_mean - x.ensemble_spread) / maximum * 100)}%`, width: `${Math.max(1, 2 * x.ensemble_spread / maximum * 100)}%` }} /><span className="absolute top-0 h-full w-0.5 bg-cyan-300" style={{ left: `${x.ensemble_mean / maximum * 100}%` }} /></div><span className="text-right text-slate-400">spread {x.ensemble_spread.toFixed(1)}</span></div>)}</div></>; }
function WeatherView({ data }: { data: Data }) { return <><SectionTitle title="Weather vs traffic" meta="Matched hourly sensor/weather observations, aggregated by recorded condition" /><div className="overflow-x-auto border-y border-slate-800"><table className="w-full min-w-[640px] text-left text-sm"><thead className="text-xs uppercase text-slate-500"><tr><th className="py-3">Condition</th><th>Samples</th><th>Mean volume</th><th>Mean speed</th><th>Visibility</th><th>Rainfall</th></tr></thead><tbody>{data.weather.map((x) => <tr key={x.weather_condition} className="border-t border-slate-800"><th className="py-3">{x.weather_condition || 'Unlabelled'}</th><td>{x.samples.toLocaleString()}</td><td>{x.mean_volume.toFixed(1)}</td><td>{x.mean_speed.toFixed(1)} km/h</td><td>{x.mean_visibility.toFixed(0)} m</td><td>{x.mean_rainfall.toFixed(2)} mm</td></tr>)}</tbody></table></div></>; }
function QualityView({ report }: { report: string }) { return <><SectionTitle title="Data quality" meta="Pipeline audit from the raw corridor files" /><pre className="max-h-[70vh] overflow-auto whitespace-pre-wrap border-y border-slate-800 py-4 font-mono text-sm leading-6 text-slate-300">{report || 'No quality report has been generated.'}</pre></>; }
function ModelCardsView({ cards }: { cards: Record<string, string> }) { return <><SectionTitle title="Model cards" meta={`${Object.keys(cards).length} evaluated model artifacts`} /><div className="space-y-6">{Object.entries(cards).map(([name, body]) => <article key={name} className="border-t border-slate-800 pt-4"><h3 className="mb-2 font-semibold">{name.replaceAll('_', ' ')}</h3><pre className="whitespace-pre-wrap font-mono text-sm leading-6 text-slate-300">{body}</pre></article>)}</div></>; }
function SeriesChart({ title, values, labels, color }: { title: string; values: number[]; labels: string[]; color: string }) { const selected = values.slice(-30); const maximum = Math.max(...selected, 1); return <div><h3 className="mb-3 text-sm font-semibold text-slate-300">{title}</h3><div className="flex h-56 items-end gap-1 border-b border-l border-slate-700 px-2">{selected.map((value, i) => <div key={`${labels[labels.length - selected.length + i]}-${i}`} className={`min-w-1 flex-1 ${color}`} title={`${labels[labels.length - selected.length + i]}: ${value.toFixed(1)}`} style={{ height: `${Math.max(2, value / maximum * 100)}%` }} />)}</div><div className="mt-2 flex justify-between text-xs text-slate-500"><span>{labels[Math.max(0, labels.length - selected.length)]}</span><span>{labels.at(-1)}</span></div></div>; }
function Metric({ label, value, detail }: { label: string; value: string; detail: string }) { const variant = label === '15-minute forecast' ? 'forecast' : label === 'Dominant congestion' ? 'congestion' : label === 'Mean speed' ? 'speed' : 'volume'; return <article className={`metric-card metric-card--${variant}`}><p className="metric-label">{label}</p><p className="metric-value tabular-nums">{value}</p><p className="metric-detail">{detail}</p></article>; }
function SectionTitle({ title, meta }: { title: string; meta: string }) { return <div className="flowcast-section-title mb-5 flex flex-wrap items-baseline justify-between gap-2"><h2 className="text-lg font-semibold">{title}</h2><p className="text-xs">{meta}</p></div>; }
function Severity({ value }: { value: string }) { const colors: Record<string, string> = { 'Free-flow': 'text-emerald-300', Moderate: 'text-yellow-300', Heavy: 'text-orange-300', Severe: 'text-red-300' }; return <span className={`text-xs font-semibold ${colors[value] ?? 'text-slate-300'}`}>{value}</span>; }
function severityColor(ratio: number): string { if (ratio >= 1) return '#ef4444'; if (ratio >= 0.8) return '#f97316'; if (ratio >= 0.5) return '#eab308'; return '#10b981'; }
