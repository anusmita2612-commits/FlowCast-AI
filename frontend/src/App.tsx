export default function App() {
  return (
    <main className="min-h-screen bg-slate-950 p-8 text-slate-100">
      <div className="mx-auto max-w-6xl rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-2xl">
        <header className="mb-6 flex items-center justify-between border-b border-slate-700 pb-4">
          <div>
            <p className="text-sm uppercase tracking-[0.2em] text-cyan-400">FlowCast</p>
            <h1 className="mt-2 text-3xl font-bold">Predictive corridor command center</h1>
          </div>
          <span className="rounded-full border border-emerald-500/50 bg-emerald-500/10 px-3 py-1 text-sm text-emerald-300">
            Live status: stable
          </span>
        </header>

        <section className="grid gap-4 md:grid-cols-3">
          <SummaryCard label="Current volume" value="11,280" detail="+4.2% vs baseline" tone="freeflow" />
          <SummaryCard label="Congestion" value="Moderate" detail="7 segments above threshold" tone="moderate" />
          <SummaryCard label="Accident risk" value="Low" detail="2.1% corridor risk" tone="severe" />
        </section>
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
