import { useEffect, useMemo, useState } from 'react';

type Summary = {
  roads: number;
  samples: number;
  average_volume: number;
  average_speed: number;
  latest_volume: number;
  dominant_congestion: string;
  alert_roads: number;
  corridor_risk: number;
};

type AlertItem = {
  id: string;
  road_id: string;
  severity: string;
  vc_ratio: number;
  message: string;
};

export default function App() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      fetch('/api/v1/analytics/summary'),
      fetch('/api/v1/alerts'),
    ])
      .then(async ([summaryResponse, alertResponse]) => {
        const nextSummary = (await summaryResponse.json()) as Summary;
        const nextAlerts = (await alertResponse.json()) as AlertItem[];
        setSummary(nextSummary);
        setAlerts(nextAlerts);
      })
      .catch(() => {
        setSummary(null);
        setAlerts([]);
      })
      .finally(() => setLoading(false));
  }, []);

  const cards = useMemo(() => {
    if (!summary) {
      return [];
    }

    return [
      {
        label: 'Current volume',
        value: `${Math.round(summary.latest_volume).toLocaleString()}`,
        detail: `${summary.average_volume.toFixed(1)} avg veh / sample`,
        tone: 'freeflow',
      },
      {
        label: 'Congestion',
        value: summary.dominant_congestion,
        detail: `${summary.alert_roads} segments above threshold`,
        tone: summary.dominant_congestion === 'Severe' ? 'severe' : summary.dominant_congestion === 'Heavy' ? 'moderate' : 'freeflow',
      },
      {
        label: 'Accident risk',
        value: `${summary.corridor_risk.toFixed(1)}%`,
        detail: `${summary.roads} roads monitored`,
        tone: summary.corridor_risk > 20 ? 'severe' : summary.corridor_risk > 10 ? 'moderate' : 'freeflow',
      },
    ];
  }, [summary]);

  return (
    <main className="min-h-screen bg-slate-950 p-8 text-slate-100">
      <div className="mx-auto max-w-6xl rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-2xl">
        <header className="mb-6 flex items-center justify-between border-b border-slate-700 pb-4">
          <div>
            <p className="text-sm uppercase tracking-[0.2em] text-cyan-400">FlowCast</p>
            <h1 className="mt-2 text-3xl font-bold">Predictive corridor command center</h1>
          </div>
          <span className="rounded-full border border-emerald-500/50 bg-emerald-500/10 px-3 py-1 text-sm text-emerald-300">
            {loading ? 'Loading live data…' : 'Live status: active'}
          </span>
        </header>

        {summary ? (
          <>
            <section className="grid gap-4 md:grid-cols-3">
              {cards.map((card) => (
                <SummaryCard key={card.label} label={card.label} value={card.value} detail={card.detail} tone={card.tone} />
              ))}
            </section>

            <section className="mt-8 rounded-xl border border-slate-800 bg-slate-950/70 p-4">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-lg font-semibold">Active corridor alerts</h2>
                <span className="text-sm text-slate-400">{alerts.length} live alerts</span>
              </div>

              {alerts.length === 0 ? (
                <p className="text-sm text-slate-300">No alerting roads above the bottleneck threshold.</p>
              ) : (
                <ul className="space-y-3">
                  {alerts.map((alert) => (
                    <li key={alert.id} className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-900/80 px-3 py-2">
                      <div>
                        <p className="font-medium text-slate-100">{alert.road_id}</p>
                        <p className="text-sm text-slate-400">{alert.message}</p>
                      </div>
                      <div className="text-right">
                        <span className="block text-sm font-semibold text-yellow-300">{alert.severity}</span>
                        <span className="text-xs text-slate-400">V/C {alert.vc_ratio}</span>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </>
        ) : (
          <div className="rounded-xl border border-slate-800 bg-slate-950 p-6 text-sm text-slate-300">
            {loading ? 'Loading corridor metrics…' : 'Unable to load live traffic metrics from the backend.'}
          </div>
        )}
      </div>
    </main>
  );
}

function SummaryCard({ label, value, detail, tone }: { label: string; value: string; detail: string; tone: string }) {
  const toneMap: Record<string, string> = {
    freeflow: 'border-emerald-500/40 bg-emerald-500/10 text-emerald-200',
    moderate: 'border-yellow-500/40 bg-yellow-500/10 text-yellow-200',
    severe: 'border-red-500/40 bg-red-500/10 text-red-200',
  };

  return (
    <div className={`rounded-xl border p-4 ${toneMap[tone] ?? toneMap.freeflow}`}>
      <p className="text-sm uppercase tracking-[0.18em] text-slate-300">{label}</p>
      <h2 className="mt-3 text-2xl font-bold">{value}</h2>
      <p className="mt-2 text-sm opacity-90">{detail}</p>
    </div>
  );
}
