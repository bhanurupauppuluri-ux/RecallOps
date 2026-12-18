import { AlertCircle } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { api } from './api/client'
import HeaderBar from './components/HeaderBar'
import IncidentForm from './components/IncidentForm'
import IncidentSidebar from './components/IncidentSidebar'
import InvestigationView from './components/InvestigationView'
import MemoryExplorer from './components/MemoryExplorer'

export default function App() {
  const [health, setHealth] = useState(null)
  const [probing, setProbing] = useState(false)
  const [activeTab, setActiveTab] = useState('console')
  const [incidents, setIncidents] = useState([])
  const [selectedId, setSelectedId] = useState(null)
  const [showNewForm, setShowNewForm] = useState(true)
  const [loadingList, setLoadingList] = useState(true)
  const [busyAction, setBusyAction] = useState(null)
  const [error, setError] = useState(null)

  const loadHealth = useCallback(async (probe = false) => {
    if (probe) setProbing(true)
    try {
      const h = await api.getHealth(probe)
      setHealth(h)
    } catch (err) {
      setError(`Backend unreachable: ${err.message}`)
    } finally {
      if (probe) setProbing(false)
    }
  }, [])

  const loadIncidents = useCallback(async () => {
    setLoadingList(true)
    try {
      const list = await api.listIncidents()
      setIncidents(list)
      if (list.length > 0 && !selectedId) {
        setSelectedId(list[0].id)
        setShowNewForm(false)
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setLoadingList(false)
    }
  }, [selectedId])

  useEffect(() => {
    loadHealth(false)
    loadIncidents()
  }, [loadHealth, loadIncidents])

  const upsertIncident = (updated) => {
    setIncidents((prev) => {
      const exists = prev.some((i) => i.id === updated.id)
      if (exists) {
        return prev.map((i) => (i.id === updated.id ? updated : i))
      }
      return [updated, ...prev]
    })
    setSelectedId(updated.id)
  }

  const handleCreateIncident = async (payload) => {
    setBusyAction('create')
    setError(null)
    try {
      const created = await api.createIncident(payload)
      upsertIncident(created)
      setShowNewForm(false)
      setActiveTab('console')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusyAction(null)
    }
  }

  const handleInvestigate = async (id) => {
    setBusyAction('investigate')
    setError(null)
    try {
      const updated = await api.investigateIncident(id)
      upsertIncident(updated)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusyAction(null)
    }
  }

  const handleAddAttempt = async (id, payload) => {
    setBusyAction('attempt')
    setError(null)
    try {
      const updated = await api.addAttempt(id, payload)
      upsertIncident(updated)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusyAction(null)
    }
  }

  const handleResolve = async (id, payload) => {
    setBusyAction('resolve')
    setError(null)
    try {
      const updated = await api.resolveIncident(id, payload)
      upsertIncident(updated)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusyAction(null)
    }
  }

  const selectedIncident = incidents.find((i) => i.id === selectedId) || null

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <HeaderBar
        health={health}
        probing={probing}
        onProbeHealth={() => loadHealth(true)}
        activeTab={activeTab}
        onTabChange={setActiveTab}
        onNewIncident={() => {
          setActiveTab('console')
          setShowNewForm(true)
        }}
      />

      <main className="mx-auto max-w-[1600px] px-4 py-4 sm:px-6">
        {error && (
          <div className="mb-4 flex items-start justify-between gap-3 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
            <div className="flex items-start gap-2">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
              <span>{error}</span>
            </div>
            <button
              type="button"
              onClick={() => setError(null)}
              className="shrink-0 font-semibold text-rose-300 hover:text-white"
            >
              Dismiss
            </button>
          </div>
        )}

        {activeTab === 'memory' ? (
          <MemoryExplorer />
        ) : (
          <div className="grid gap-4 lg:grid-cols-12">
            <div className="lg:col-span-4 xl:col-span-3">
              <IncidentSidebar
                incidents={incidents}
                selectedId={selectedId}
                loading={loadingList}
                onSelect={(id) => {
                  setSelectedId(id)
                  setShowNewForm(false)
                }}
              />
            </div>

            <div className="space-y-4 lg:col-span-8 xl:col-span-9">
              {showNewForm && (
                <IncidentForm
                  submitting={busyAction === 'create'}
                  onSubmit={handleCreateIncident}
                  onCancel={incidents.length > 0 ? () => setShowNewForm(false) : null}
                />
              )}
              <InvestigationView
                incident={selectedIncident}
                busyAction={busyAction}
                onInvestigate={handleInvestigate}
                onAddAttempt={handleAddAttempt}
                onResolve={handleResolve}
              />
            </div>
          </div>
        )}
      </main>
    </div>
  )
}
