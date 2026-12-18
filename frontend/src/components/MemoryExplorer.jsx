import { BrainCircuit, Search, Sparkles } from 'lucide-react'
import { useState } from 'react'
import { api } from '../api/client'

export default function MemoryExplorer() {
  const [query, setQuery] = useState('What caused checkout service timeouts and which troubleshooting steps failed?')
  const [budget, setBudget] = useState('mid')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [recallData, setRecallData] = useState(null)
  const [reflectData, setReflectData] = useState(null)

  const runBoth = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    try {
      const [rec, ref] = await Promise.all([
        api.recallMemory({ query, budget }),
        api.reflectMemory({ query, budget }),
      ])
      setRecallData(rec)
      setReflectData(ref)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="mb-3 flex items-center gap-2">
          <BrainCircuit className="h-5 w-5 text-indigo-400" />
          <div>
            <h2 className="text-base font-semibold text-white">Hindsight Memory Explorer</h2>
            <p className="text-xs text-slate-400">
              Query the live Hindsight memory bank directly using TEMPR recall() and evidence-cited reflect().
            </p>
          </div>
        </div>

        <form onSubmit={runBoth} className="flex flex-wrap gap-2">
          <div className="relative min-w-[260px] flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
            <input
              required
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Ask Hindsight about past incidents, fixes, or failed attempts..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 py-2 pl-9 pr-3 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <select
            value={budget}
            onChange={(e) => setBudget(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white focus:border-indigo-500 focus:outline-none"
          >
            <option value="low">Budget: Low</option>
            <option value="mid">Budget: Mid</option>
            <option value="high">Budget: High</option>
          </select>
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-500 px-4 py-2 text-xs font-semibold text-white transition hover:bg-indigo-400 disabled:opacity-50"
          >
            <Sparkles className="h-3.5 w-3.5" />
            {loading ? 'Querying Hindsight...' : 'Run Recall + Reflect'}
          </button>
        </form>

        {error && (
          <div className="mt-3 rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
            {error}
          </div>
        )}
      </div>

      {(reflectData || recallData) && (
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-indigo-300">
              Hindsight reflect() Synthesis
            </h3>
            <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 text-xs leading-relaxed text-slate-200">
              {reflectData?.synthesis?.text || 'No synthesis returned.'}
            </div>
            {reflectData?.synthesis?.based_on?.length > 0 && (
              <div className="mt-3 space-y-1.5">
                <p className="text-[11px] font-semibold text-slate-400">Cited Sources (`based_on`)</p>
                {reflectData.synthesis.based_on.map((b, i) => (
                  <div key={i} className="rounded border border-slate-800 bg-slate-950 p-2 text-[11px] text-slate-300">
                    {b.text || JSON.stringify(b)}
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-cyan-300">
              Hindsight recall() Memories ({recallData?.count || 0})
            </h3>
            <div className="space-y-2 text-xs">
              {(recallData?.results || []).length === 0 ? (
                <p className="text-slate-400">No matching memories found in bank.</p>
              ) : (
                recallData.results.map((m, i) => (
                  <div key={i} className="rounded-lg border border-slate-800 bg-slate-950/70 p-3">
                    <div className="mb-1 flex items-center justify-between gap-2">
                      <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-cyan-300">
                        {m.memory_type || 'memory'}
                      </span>
                      {m.score !== null && m.score !== undefined && (
                        <span className="font-mono text-[10px] text-emerald-300">
                          score: {m.score.toFixed(3)}
                        </span>
                      )}
                    </div>
                    <p className="text-slate-200">{m.text}</p>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
