import {
  AlertTriangle,
  Ban,
  BrainCircuit,
  CheckCircle2,
  Clipboard,
  FileCheck2,
  History,
  Play,
  Sparkles,
  Terminal,
  Wrench,
} from 'lucide-react'
import { useState } from 'react'
import { DEMO_FAILED_ATTEMPT, DEMO_RESOLUTION } from '../data/demoPresets'

export default function InvestigationView({
  incident,
  busyAction,
  onInvestigate,
  onAddAttempt,
  onResolve,
}) {
  const [memoryTab, setMemoryTab] = useState('reflect')
  const [attemptForm, setAttemptForm] = useState({
    action_taken: '',
    outcome: 'failed',
    observation: '',
    author: 'oncall-engineer',
  })
  const [resolveForm, setResolveForm] = useState({
    root_cause: '',
    winning_fix: '',
    resolution_summary: '',
    failed_attempts_summary: '',
    prevention_notes: '',
  })
  const [copiedCmd, setCopiedCmd] = useState(null)

  if (!incident) {
    return (
      <div className="flex h-full min-h-[420px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-800 bg-slate-900/30 p-8 text-center">
        <BrainCircuit className="mb-3 h-10 w-10 text-cyan-400/70" />
        <h3 className="text-sm font-semibold text-slate-200">Select an incident or create a new one</h3>
        <p className="mt-1 max-w-md text-xs text-slate-400">
          Every incident, failed troubleshooting path, and verified resolution is retained in Hindsight so future outages are resolved faster with evidence.
        </p>
      </div>
    )
  }

  const inv = incident.latest_investigation
  const analysis = inv?.analysis
  const recalled = inv?.recalled_memories || []
  const reflect = inv?.reflect_synthesis

  const copyCommand = (cmd) => {
    navigator.clipboard?.writeText(cmd)
    setCopiedCmd(cmd)
    setTimeout(() => setCopiedCmd(null), 1500)
  }

  const submitAttempt = async (e) => {
    e.preventDefault()
    await onAddAttempt(incident.id, attemptForm)
    setAttemptForm({
      action_taken: '',
      outcome: 'failed',
      observation: '',
      author: 'oncall-engineer',
    })
  }

  const submitResolve = async (e) => {
    e.preventDefault()
    await onResolve(incident.id, resolveForm)
  }

  return (
    <div className="space-y-4">
      {/* Incident Summary Header */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-xs font-semibold text-cyan-300">
                {incident.id}
              </span>
              <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-xs text-slate-300">
                {incident.service} · {incident.environment}
              </span>
              <span className="rounded border border-slate-700 px-2 py-0.5 text-[11px] font-semibold uppercase text-slate-200">
                {incident.severity}
              </span>
              <span
                className={`rounded px-2 py-0.5 text-[11px] font-semibold uppercase ${
                  incident.status === 'resolved'
                    ? 'bg-emerald-500/15 text-emerald-300'
                    : 'bg-cyan-500/15 text-cyan-300'
                }`}
              >
                {incident.status}
              </span>
            </div>
            <h2 className="text-lg font-semibold text-white">{incident.title}</h2>
          </div>

          <button
            type="button"
            onClick={() => onInvestigate(incident.id)}
            disabled={busyAction === 'investigate'}
            className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/50 bg-cyan-500/15 px-3 py-1.5 text-xs font-semibold text-cyan-200 transition hover:bg-cyan-500/25 disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" />
            {busyAction === 'investigate'
              ? 'Recalling & Analyzing...'
              : inv
              ? 'Re-Investigate (Recall + Reflect + Groq)'
              : 'Investigate Now'}
          </button>
        </div>

        <div className="mt-3 grid gap-3 rounded-lg border border-slate-800/80 bg-slate-950/60 p-3 text-xs sm:grid-cols-2">
          <div>
            <span className="font-semibold uppercase tracking-wider text-slate-400">Symptoms</span>
            <p className="mt-1 whitespace-pre-wrap text-slate-200">{incident.symptoms}</p>
          </div>
          <div>
            <span className="font-semibold uppercase tracking-wider text-slate-400">Recent Changes & Tags</span>
            <p className="mt-1 text-slate-300">{incident.recent_changes || 'None reported.'}</p>
            {incident.tags?.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1">
                {incident.tags.map((t) => (
                  <span key={t} className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300">
                    #{t}
                  </span>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Investigation Results */}
      {analysis && (
        <>
          {/* Memory Influence Banner */}
          <div className="rounded-xl border border-indigo-500/40 bg-gradient-to-r from-indigo-500/10 via-cyan-500/10 to-slate-900 p-4">
            <div className="flex items-start gap-3">
              <BrainCircuit className="mt-0.5 h-5 w-5 shrink-0 text-indigo-300" />
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-xs font-semibold uppercase tracking-wider text-indigo-300">
                    Hindsight Memory Influence
                  </span>
                  <span className="rounded bg-indigo-500/20 px-1.5 py-0.5 text-[10px] text-indigo-200">
                    {recalled.length} recalled · model {analysis.model}
                  </span>
                </div>
                <p className="text-sm text-slate-100">{analysis.memory_influence_note}</p>
                <p className="text-xs text-slate-300">{analysis.summary}</p>
              </div>
            </div>
          </div>

          {/* Avoid Failed Paths Warning */}
          {analysis.avoid_failed_paths?.length > 0 && (
            <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4">
              <div className="mb-2 flex items-center gap-2 text-rose-300">
                <Ban className="h-4 w-4" />
                <h3 className="text-xs font-semibold uppercase tracking-wider">
                  Dead Ends to Avoid (Learned from Prior Attempts)
                </h3>
              </div>
              <div className="space-y-2">
                {analysis.avoid_failed_paths.map((fp, idx) => (
                  <div key={idx} className="rounded-lg border border-rose-500/20 bg-slate-950/60 p-2.5 text-xs">
                    <p className="font-semibold text-rose-200">{fp.attempted_action}</p>
                    <p className="mt-0.5 text-slate-300">{fp.why_it_failed_previously}</p>
                    {fp.source_memory && (
                      <p className="mt-1 font-mono text-[10px] text-rose-300/80">Source: {fp.source_memory}</p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Root Causes + Recommended Actions */}
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
              <div className="mb-3 flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 text-amber-400" />
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                  Groq Root Cause Hypotheses
                </h3>
              </div>
              <div className="space-y-2.5">
                {analysis.likely_root_causes.map((rc, idx) => (
                  <div key={idx} className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 text-xs">
                    <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
                      <span className="font-semibold text-white">{rc.cause}</span>
                      <div className="flex items-center gap-1.5">
                        {rc.memory_supported && (
                          <span className="rounded bg-indigo-500/20 px-1.5 py-0.5 text-[10px] font-medium text-indigo-300">
                            Memory-Backed
                          </span>
                        )}
                        <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] uppercase text-amber-300">
                          {rc.confidence} conf
                        </span>
                      </div>
                    </div>
                    <p className="text-slate-300">{rc.rationale}</p>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
              <div className="mb-3 flex items-center gap-2">
                <Wrench className="h-4 w-4 text-cyan-400" />
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                  Evidence-Backed Recommended Actions
                </h3>
              </div>
              <div className="space-y-2.5">
                {analysis.recommended_actions.map((act, idx) => (
                  <div key={idx} className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 text-xs">
                    <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
                      <span className="font-semibold text-white">
                        {idx + 1}. {act.step}
                      </span>
                      <div className="flex items-center gap-1.5">
                        {act.grounded_in_memory && (
                          <span className="rounded bg-emerald-500/20 px-1.5 py-0.5 text-[10px] font-medium text-emerald-300">
                            Grounded in Hindsight
                          </span>
                        )}
                        <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-[10px] uppercase text-cyan-300">
                          {act.priority}
                        </span>
                      </div>
                    </div>
                    <p className="text-slate-300">{act.rationale}</p>
                    {act.command_or_check && (
                      <div className="mt-2 flex items-center justify-between gap-2 rounded border border-slate-800 bg-slate-900 px-2.5 py-1.5 font-mono text-[11px] text-cyan-200">
                        <span className="flex items-center gap-1.5 truncate">
                          <Terminal className="h-3 w-3 shrink-0 text-slate-500" />
                          <span className="truncate">{act.command_or_check}</span>
                        </span>
                        <button
                          type="button"
                          onClick={() => copyCommand(act.command_or_check)}
                          className="shrink-0 text-[10px] text-slate-400 hover:text-white"
                        >
                          {copiedCmd === act.command_or_check ? 'Copied' : <Clipboard className="h-3.5 w-3.5" />}
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Genuine Hindsight Evidence Panel */}
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-2">
              <div className="flex items-center gap-2">
                <BrainCircuit className="h-4 w-4 text-indigo-400" />
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                  Hindsight Persistent Memory Evidence ({inv.hindsight_bank_id})
                </h3>
              </div>
              <div className="flex rounded-lg border border-slate-800 bg-slate-950 p-0.5 text-xs">
                <button
                  type="button"
                  onClick={() => setMemoryTab('reflect')}
                  className={`rounded-md px-2.5 py-1 font-medium ${
                    memoryTab === 'reflect' ? 'bg-indigo-500/20 text-indigo-200' : 'text-slate-400'
                  }`}
                >
                  reflect() Synthesis
                </button>
                <button
                  type="button"
                  onClick={() => setMemoryTab('recall')}
                  className={`rounded-md px-2.5 py-1 font-medium ${
                    memoryTab === 'recall' ? 'bg-indigo-500/20 text-indigo-200' : 'text-slate-400'
                  }`}
                >
                  recall() Raw ({recalled.length})
                </button>
                <button
                  type="button"
                  onClick={() => setMemoryTab('audit')}
                  className={`rounded-md px-2.5 py-1 font-medium ${
                    memoryTab === 'audit' ? 'bg-indigo-500/20 text-indigo-200' : 'text-slate-400'
                  }`}
                >
                  retain() Log ({incident.hindsight_events?.length || 0})
                </button>
              </div>
            </div>

            {memoryTab === 'reflect' && (
              <div className="space-y-3 text-xs">
                <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 leading-relaxed text-slate-200">
                  {reflect?.text || 'No reflection output recorded.'}
                </div>
                {reflect?.based_on?.length > 0 && (
                  <div>
                    <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                      Citations (`based_on` from Hindsight reflect)
                    </p>
                    <div className="grid gap-2 sm:grid-cols-2">
                      {reflect.based_on.map((b, i) => (
                        <div key={i} className="rounded border border-slate-800 bg-slate-950 p-2 text-[11px] text-slate-300">
                          <span className="font-mono text-indigo-300">[{b.source_kind || 'memory'}]</span>{' '}
                          {b.text || b.name || JSON.stringify(b)}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {memoryTab === 'recall' && (
              <div className="space-y-2 text-xs">
                {recalled.length === 0 ? (
                  <p className="text-slate-400">
                    No prior memories matched this query yet (expected on the very first incident).
                  </p>
                ) : (
                  recalled.map((mem, idx) => (
                    <div key={idx} className="rounded-lg border border-slate-800 bg-slate-950/70 p-3">
                      <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-1.5">
                          <span className="rounded bg-indigo-500/20 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-indigo-300">
                            {mem.memory_type || 'memory'}
                          </span>
                          {mem.context && (
                            <span className="font-mono text-[10px] text-slate-400">{mem.context}</span>
                          )}
                        </div>
                        {mem.score !== null && mem.score !== undefined && (
                          <span className="font-mono text-[10px] text-emerald-300">
                            score: {mem.score.toFixed(3)}
                          </span>
                        )}
                      </div>
                      <p className="text-slate-200">{mem.text}</p>
                      {mem.tags?.length > 0 && (
                        <div className="mt-1.5 flex flex-wrap gap-1">
                          {mem.tags.map((t) => (
                            <span key={t} className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-400">
                              {t}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  ))
                )}
              </div>
            )}

            {memoryTab === 'audit' && (
              <div className="space-y-2 text-xs">
                {(incident.hindsight_events || []).map((ev, i) => (
                  <div
                    key={i}
                    className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-800 bg-slate-950/70 px-3 py-2"
                  >
                    <div className="flex items-center gap-2">
                      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                      <span className="font-mono text-emerald-300">{ev.operation}</span>
                      <span className="text-slate-200">{ev.event_type}</span>
                      <span className="font-mono text-[11px] text-slate-400">{ev.document_id}</span>
                    </div>
                    <span className="text-[11px] text-slate-500">{ev.timestamp}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      )}

      {/* Feedback Loop: Log Troubleshooting Attempt + Resolve & Retain Postmortem */}
      <div className="grid gap-4 lg:grid-cols-2">
        {/* Troubleshooting Attempts */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <History className="h-4 w-4 text-amber-400" />
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                Log Troubleshooting Attempt (Retained in Hindsight)
              </h3>
            </div>
            <button
              type="button"
              onClick={() => setAttemptForm(DEMO_FAILED_ATTEMPT)}
              className="inline-flex items-center gap-1 rounded border border-amber-500/40 bg-amber-500/10 px-2 py-0.5 text-[11px] text-amber-300 hover:bg-amber-500/20"
            >
              <Sparkles className="h-3 w-3" />
              Fill Demo Failed Attempt
            </button>
          </div>

          {incident.attempts?.length > 0 && (
            <div className="mb-3 space-y-2">
              {incident.attempts.map((a) => (
                <div key={a.attempt_id} className="rounded-lg border border-slate-800 bg-slate-950/70 p-2.5 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-white">{a.action_taken}</span>
                    <span
                      className={`rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase ${
                        a.outcome === 'failed'
                          ? 'bg-rose-500/20 text-rose-300'
                          : a.outcome === 'succeeded'
                          ? 'bg-emerald-500/20 text-emerald-300'
                          : 'bg-amber-500/20 text-amber-300'
                      }`}
                    >
                      {a.outcome}
                    </span>
                  </div>
                  <p className="mt-1 text-slate-300">{a.observation}</p>
                </div>
              ))}
            </div>
          )}

          <form onSubmit={submitAttempt} className="space-y-2.5 text-xs">
            <div className="grid grid-cols-3 gap-2">
              <input
                required
                value={attemptForm.action_taken}
                onChange={(e) => setAttemptForm({ ...attemptForm, action_taken: e.target.value })}
                placeholder="Action tried..."
                className="col-span-2 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white placeholder-slate-500 focus:border-cyan-500 focus:outline-none"
              />
              <select
                value={attemptForm.outcome}
                onChange={(e) => setAttemptForm({ ...attemptForm, outcome: e.target.value })}
                className="rounded-lg border border-slate-700 bg-slate-950 px-2 py-1.5 text-white focus:border-cyan-500 focus:outline-none"
              >
                <option value="failed">Failed</option>
                <option value="partial">Partial</option>
                <option value="succeeded">Succeeded</option>
              </select>
            </div>
            <textarea
              required
              rows={2}
              value={attemptForm.observation}
              onChange={(e) => setAttemptForm({ ...attemptForm, observation: e.target.value })}
              placeholder="What happened? (e.g., error persisted because...)"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white placeholder-slate-500 focus:border-cyan-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={busyAction === 'attempt'}
              className="rounded-lg border border-amber-500/40 bg-amber-500/15 px-3 py-1.5 font-semibold text-amber-200 transition hover:bg-amber-500/25 disabled:opacity-50"
            >
              {busyAction === 'attempt' ? 'Retaining in Hindsight...' : 'Log & Retain Attempt'}
            </button>
          </form>
        </div>

        {/* Resolution & Postmortem */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <FileCheck2 className="h-4 w-4 text-emerald-400" />
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                Verified Resolution & Postmortem Memory
              </h3>
            </div>
            {incident.status !== 'resolved' && (
              <button
                type="button"
                onClick={() => setResolveForm(DEMO_RESOLUTION)}
                className="inline-flex items-center gap-1 rounded border border-emerald-500/40 bg-emerald-500/10 px-2 py-0.5 text-[11px] text-emerald-300 hover:bg-emerald-500/20"
              >
                <Sparkles className="h-3 w-3" />
                Fill Demo Resolution
              </button>
            )}
          </div>

          {incident.resolution ? (
            <div className="space-y-2 rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs">
              <p className="font-semibold text-emerald-300">Resolved & Retained in Hindsight</p>
              <div>
                <span className="font-semibold text-slate-300">Root Cause: </span>
                <span className="text-slate-100">{incident.resolution.root_cause}</span>
              </div>
              <div>
                <span className="font-semibold text-slate-300">Winning Fix: </span>
                <span className="text-slate-100">{incident.resolution.winning_fix}</span>
              </div>
              <div>
                <span className="font-semibold text-slate-300">Summary: </span>
                <span className="text-slate-200">{incident.resolution.resolution_summary}</span>
              </div>
              {incident.resolution.prevention_notes && (
                <div>
                  <span className="font-semibold text-slate-300">Prevention: </span>
                  <span className="text-slate-200">{incident.resolution.prevention_notes}</span>
                </div>
              )}
            </div>
          ) : (
            <form onSubmit={submitResolve} className="space-y-2.5 text-xs">
              <input
                required
                value={resolveForm.root_cause}
                onChange={(e) => setResolveForm({ ...resolveForm, root_cause: e.target.value })}
                placeholder="Verified root cause..."
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
              />
              <input
                required
                value={resolveForm.winning_fix}
                onChange={(e) => setResolveForm({ ...resolveForm, winning_fix: e.target.value })}
                placeholder="Winning fix that resolved the incident..."
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
              />
              <textarea
                required
                rows={2}
                value={resolveForm.resolution_summary}
                onChange={(e) => setResolveForm({ ...resolveForm, resolution_summary: e.target.value })}
                placeholder="Resolution outcome & metrics recovered..."
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
              />
              <input
                value={resolveForm.prevention_notes}
                onChange={(e) => setResolveForm({ ...resolveForm, prevention_notes: e.target.value })}
                placeholder="Prevention / guardrail notes (optional)"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
              />
              <button
                type="submit"
                disabled={busyAction === 'resolve'}
                className="rounded-lg bg-emerald-500 px-3 py-1.5 font-semibold text-slate-950 transition hover:bg-emerald-400 disabled:opacity-50"
              >
                {busyAction === 'resolve'
                  ? 'Retaining Postmortem...'
                  : 'Mark Resolved & Retain in Hindsight'}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  )
}
