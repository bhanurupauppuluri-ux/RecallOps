import { BrainCircuit, CheckCircle2, Clock, Flame, Search } from 'lucide-react'
import { useState } from 'react'

const SEVERITY_STYLES = {
  critical: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
  high: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
  medium: 'bg-sky-500/15 text-sky-300 border-sky-500/30',
  low: 'bg-slate-700/40 text-slate-300 border-slate-600/40',
}

const STATUS_STYLES = {
  open: 'text-amber-300',
  investigating: 'text-cyan-300',
  resolved: 'text-emerald-300',
}

export default function IncidentSidebar({ incidents, selectedId, onSelect, loading }) {
  const [filter, setFilter] = useState('')

  const filtered = incidents.filter((inc) => {
    const q = filter.trim().toLowerCase()
    if (!q) return true
    return (
      inc.title.toLowerCase().includes(q) ||
      inc.service.toLowerCase().includes(q) ||
      inc.id.toLowerCase().includes(q)
    )
  })

  return (
    <aside className="flex h-full flex-col rounded-xl border border-slate-800 bg-slate-900/60">
      <div className="border-b border-slate-800 p-3">
        <div className="mb-2 flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Incident History ({incidents.length})
          </h2>
        </div>
        <div className="relative">
          <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-500" />
          <input
            type="text"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder="Filter by ID, service, title..."
            className="w-full rounded-lg border border-slate-800 bg-slate-950 py-1.5 pl-8 pr-3 text-xs text-slate-200 placeholder-slate-500 focus:border-cyan-500/60 focus:outline-none"
          />
        </div>
      </div>

      <div className="flex-1 space-y-1.5 overflow-y-auto p-2">
        {loading && incidents.length === 0 ? (
          <p className="p-4 text-center text-xs text-slate-500">Loading incidents...</p>
        ) : filtered.length === 0 ? (
          <p className="p-4 text-center text-xs text-slate-500">
            No incidents yet. Report one to start building Hindsight memory.
          </p>
        ) : (
          filtered.map((inc) => {
            const active = inc.id === selectedId
            const hasMemory = (inc.hindsight_events || []).length > 0
            return (
              <button
                key={inc.id}
                type="button"
                onClick={() => onSelect(inc.id)}
                className={`w-full rounded-lg border p-3 text-left transition ${
                  active
                    ? 'border-cyan-500/60 bg-cyan-500/10'
                    : 'border-slate-800/80 bg-slate-950/50 hover:border-slate-700 hover:bg-slate-900'
                }`}
              >
                <div className="mb-1.5 flex items-center justify-between gap-2">
                  <span className="font-mono text-[11px] font-semibold text-slate-400">
                    {inc.id}
                  </span>
                  <span
                    className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold uppercase ${
                      SEVERITY_STYLES[inc.severity] || SEVERITY_STYLES.medium
                    }`}
                  >
                    {inc.severity}
                  </span>
                </div>
                <p className="line-clamp-2 text-xs font-medium text-slate-100">{inc.title}</p>
                <div className="mt-2 flex flex-wrap items-center justify-between gap-1 text-[11px]">
                  <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-slate-300">
                    {inc.service}
                  </span>
                  <div className="flex items-center gap-2">
                    {hasMemory && (
                      <span
                        title="Retained in Hindsight"
                        className="inline-flex items-center gap-0.5 text-indigo-300"
                      >
                        <BrainCircuit className="h-3 w-3" />
                        <span>{inc.hindsight_events.length}</span>
                      </span>
                    )}
                    <span className={`inline-flex items-center gap-1 capitalize ${STATUS_STYLES[inc.status]}`}>
                      {inc.status === 'resolved' ? (
                        <CheckCircle2 className="h-3 w-3" />
                      ) : inc.status === 'investigating' ? (
                        <Flame className="h-3 w-3" />
                      ) : (
                        <Clock className="h-3 w-3" />
                      )}
                      {inc.status}
                    </span>
                  </div>
                </div>
              </button>
            )
          })
        )}
      </div>
    </aside>
  )
}
