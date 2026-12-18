import { Sparkles, X } from 'lucide-react'
import { useState } from 'react'
import { DEMO_INCIDENT_FOLLOWUP, DEMO_INCIDENT_INITIAL } from '../data/demoPresets'

export default function IncidentForm({ onSubmit, onCancel, submitting }) {
  const [title, setTitle] = useState('')
  const [service, setService] = useState('')
  const [environment, setEnvironment] = useState('production')
  const [severity, setSeverity] = useState('critical')
  const [symptoms, setSymptoms] = useState('')
  const [recentChanges, setRecentChanges] = useState('')
  const [tagsText, setTagsText] = useState('')
  const [autoInvestigate, setAutoInvestigate] = useState(true)

  const applyPreset = (preset) => {
    setTitle(preset.title)
    setService(preset.service)
    setEnvironment(preset.environment)
    setSeverity(preset.severity)
    setSymptoms(preset.symptoms)
    setRecentChanges(preset.recent_changes || '')
    setTagsText((preset.tags || []).join(', '))
    setAutoInvestigate(preset.auto_investigate)
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    onSubmit({
      title,
      service,
      environment,
      severity,
      symptoms,
      recent_changes: recentChanges || null,
      tags: tagsText
        .split(',')
        .map((t) => t.trim())
        .filter(Boolean),
      auto_investigate: autoInvestigate,
    })
  }

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-5 shadow-xl">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-3">
        <div>
          <h2 className="text-base font-semibold text-white">Report & Investigate Production Incident</h2>
          <p className="text-xs text-slate-400">
            RecallOps recalls prior Hindsight memories, runs reflect synthesis, analyzes via Groq, and retains the event.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => applyPreset(DEMO_INCIDENT_INITIAL)}
            className="inline-flex items-center gap-1 rounded-lg border border-indigo-500/40 bg-indigo-500/10 px-2.5 py-1 text-xs font-medium text-indigo-300 transition hover:bg-indigo-500/20"
          >
            <Sparkles className="h-3.5 w-3.5" />
            Demo #1: Initial 504 Incident
          </button>
          <button
            type="button"
            onClick={() => applyPreset(DEMO_INCIDENT_FOLLOWUP)}
            className="inline-flex items-center gap-1 rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-2.5 py-1 text-xs font-medium text-cyan-300 transition hover:bg-cyan-500/20"
          >
            <Sparkles className="h-3.5 w-3.5" />
            Demo #2: Reworded Follow-Up
          </button>
          {onCancel && (
            <button
              type="button"
              onClick={onCancel}
              className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-medium text-slate-300">Incident Title *</label>
            <input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., Checkout API returning HTTP 504 Gateway Timeout"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-cyan-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-300">Service *</label>
            <input
              required
              value={service}
              onChange={(e) => setService(e.target.value)}
              placeholder="e.g., checkout-api"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-cyan-500 focus:outline-none"
            />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-300">Severity</label>
              <select
                value={severity}
                onChange={(e) => setSeverity(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm text-white focus:border-cyan-500 focus:outline-none"
              >
                <option value="critical">Critical</option>
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-300">Env</label>
              <input
                value={environment}
                onChange={(e) => setEnvironment(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm text-white focus:border-cyan-500 focus:outline-none"
              />
            </div>
          </div>
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-slate-300">
            Observed Symptoms, Logs & Error Output *
          </label>
          <textarea
            required
            rows={3}
            value={symptoms}
            onChange={(e) => setSymptoms(e.target.value)}
            placeholder="Describe error codes, latency spikes, stack traces, or pod/infra signals..."
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-cyan-500 focus:outline-none"
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-300">Recent Changes (Optional)</label>
            <input
              value={recentChanges}
              onChange={(e) => setRecentChanges(e.target.value)}
              placeholder="Deploys, config updates, autoscaling events..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-cyan-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-300">Tags (comma-separated)</label>
            <input
              value={tagsText}
              onChange={(e) => setTagsText(e.target.value)}
              placeholder="timeout, redis, database"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-cyan-500 focus:outline-none"
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <label className="inline-flex items-center gap-2 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={autoInvestigate}
              onChange={(e) => setAutoInvestigate(e.target.checked)}
              className="h-4 w-4 rounded border-slate-700 bg-slate-950 text-cyan-500"
            />
            Run Hindsight recall + reflect + Groq investigation immediately
          </label>

          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-2 rounded-lg bg-cyan-500 px-4 py-2 text-sm font-semibold text-slate-950 shadow-lg shadow-cyan-500/20 transition hover:bg-cyan-400 disabled:opacity-50"
          >
            {submitting ? 'Investigating via Hindsight & Groq...' : 'Submit & Investigate'}
          </button>
        </div>
      </form>
    </div>
  )
}
