import { Activity, BrainCircuit, Database, RefreshCw, ShieldAlert, Zap } from 'lucide-react'

function StatusPill({ icon: Icon, label, ok, detail }) {
  return (
    <div
      title={detail || label}
      className={`flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium ${
        ok === true
          ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
          : ok === false
          ? 'border-rose-500/30 bg-rose-500/10 text-rose-300'
          : 'border-amber-500/30 bg-amber-500/10 text-amber-300'
      }`}
    >
      <Icon className="h-3.5 w-3.5" />
      <span>{label}</span>
    </div>
  )
}

export default function HeaderBar({
  health,
  probing,
  onProbeHealth,
  activeTab,
  onTabChange,
  onNewIncident,
}) {
  const mongoOk = health?.services?.mongodb?.connected ?? null
  const groqConfigured = health?.services?.groq?.configured ?? null
  const groqReachable = health?.services?.groq?.reachable
  const groqOk =
    groqConfigured === false ? false : groqReachable === false ? false : groqReachable === true ? true : null
  const hindsightConfigured = health?.services?.hindsight?.configured ?? null
  const hindsightReachable = health?.services?.hindsight?.reachable
  const hindsightOk =
    hindsightConfigured === false ? false : hindsightReachable === false ? false : hindsightReachable === true ? true : null

  return (
    <header className="sticky top-0 z-20 border-b border-slate-800/90 bg-slate-950/90 backdrop-blur">
      <div className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-cyan-500 to-indigo-600 shadow-lg shadow-cyan-500/20">
            <BrainCircuit className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-semibold tracking-tight text-white">RecallOps</h1>
              <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-cyan-300">
                Incident Intelligence
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Persistent Hindsight Memory (retain · recall · reflect) + Groq Triage
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <StatusPill
            icon={Database}
            label={mongoOk ? 'MongoDB' : 'MongoDB Off'}
            ok={mongoOk}
            detail={health?.services?.mongodb?.error || 'Local MongoDB connected'}
          />
          <StatusPill
            icon={Zap}
            label={
              groqOk === true
                ? 'Groq Live'
                : groqOk === false
                ? groqConfigured
                  ? 'Groq Error'
                  : 'Groq Key Needed'
                : groqConfigured
                ? 'Groq Ready'
                : 'Groq Key Needed'
            }
            ok={groqOk === null && groqConfigured ? true : groqOk}
            detail={health?.services?.groq?.error || `Model: ${health?.services?.groq?.model || 'groq'}`}
          />
          <StatusPill
            icon={BrainCircuit}
            label={
              hindsightOk === true
                ? 'Hindsight Live'
                : hindsightConfigured
                ? 'Hindsight Configured'
                : 'Hindsight Key Needed'
            }
            ok={hindsightOk === null && hindsightConfigured ? true : hindsightOk}
            detail={
              health?.services?.hindsight?.error ||
              `Bank: ${health?.services?.hindsight?.bank_id || 'recallops-prod-incidents'}`
            }
          />
          <button
            type="button"
            onClick={onProbeHealth}
            disabled={probing}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 text-xs font-medium text-slate-200 transition hover:border-slate-600 hover:bg-slate-800 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${probing ? 'animate-spin' : ''}`} />
            <span>{probing ? 'Probing...' : 'Verify Live'}</span>
          </button>
        </div>

        <div className="flex items-center gap-2">
          <nav className="flex rounded-lg border border-slate-800 bg-slate-900 p-0.5">
            <button
              type="button"
              onClick={() => onTabChange('console')}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
                activeTab === 'console'
                  ? 'bg-slate-800 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Activity className="h-3.5 w-3.5" />
              Incidents
            </button>
            <button
              type="button"
              onClick={() => onTabChange('memory')}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
                activeTab === 'memory'
                  ? 'bg-slate-800 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <BrainCircuit className="h-3.5 w-3.5" />
              Memory Explorer
            </button>
          </nav>

          <button
            type="button"
            onClick={onNewIncident}
            className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3 py-1.5 text-xs font-semibold text-slate-950 shadow-sm shadow-cyan-500/20 transition hover:bg-cyan-400"
          >
            <ShieldAlert className="h-3.5 w-3.5" />
            New Incident
          </button>
        </div>
      </div>
    </header>
  )
}
