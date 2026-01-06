import { useState, useEffect } from 'react'
import { 
  Play, 
  Pause, 
  Square, 
  RefreshCw,
  Clock,
  Zap,
  AlertTriangle,
  CheckCircle,
  Loader2,
  FileText,
  ChevronDown,
  ChevronRight,
  Timer,
  Repeat,
  Sparkles
} from 'lucide-react'
import { api, Scenario } from '../hooks/useApi'
import { useWebSocket } from '../hooks/useWebSocket'

export default function Scenarios() {
  const { engineState } = useWebSocket()
  const [scenarios, setScenarios] = useState<Scenario[]>([])
  const [loading, setLoading] = useState(true)
  const [actionLoading, setActionLoading] = useState(false)
  const [expandedScenario, setExpandedScenario] = useState<string | null>(null)

  useEffect(() => {
    loadScenarios()
  }, [])

  async function loadScenarios() {
    setLoading(true)
    try {
      const res = await api.getScenarios()
      if (res.data) setScenarios(res.data.scenarios)
    } catch (e) {
      console.error('Failed to load scenarios:', e)
    } finally {
      setLoading(false)
    }
  }

  async function handleRun(name: string) {
    setActionLoading(true)
    try {
      await api.runScenario(name)
    } catch (e) {
      console.error('Failed to run scenario:', e)
    } finally {
      setActionLoading(false)
    }
  }

  async function handleStop() {
    setActionLoading(true)
    try {
      await api.stopScenario()
    } catch (e) {
      console.error('Failed to stop scenario:', e)
    } finally {
      setActionLoading(false)
    }
  }

  async function handlePause() {
    setActionLoading(true)
    try {
      await api.pauseScenario()
    } catch (e) {
      console.error('Failed to pause scenario:', e)
    } finally {
      setActionLoading(false)
    }
  }

  async function handleResume() {
    setActionLoading(true)
    try {
      await api.resumeScenario()
    } catch (e) {
      console.error('Failed to resume scenario:', e)
    } finally {
      setActionLoading(false)
    }
  }

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-amber-100 to-orange-100 ring-1 ring-amber-200">
            <Play className="w-6 h-6 text-amber-600" />
          </div>
          <div>
            <h1 className="text-3xl font-bold text-slate-800">Scenarios</h1>
            <p className="text-slate-500 mt-0.5">Time-based simulation scenarios with patterns</p>
          </div>
        </div>
        <button
          onClick={loadScenarios}
          className="btn btn-secondary flex items-center gap-2"
          disabled={loading}
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {/* Engine Control Panel */}
      <div className="glass rounded-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200/60 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-cyan-100">
              <Zap className="w-5 h-5 text-cyan-600" />
            </div>
            <div>
              <h2 className="font-semibold text-slate-800">Engine Control</h2>
              <p className="text-xs text-slate-500">Scenario execution status</p>
            </div>
          </div>
          {engineState && (
            <StatusBadge status={engineState.status} />
          )}
        </div>
        <div className="p-6">
          {engineState ? (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
              {/* Status Info */}
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div className="bg-slate-100 rounded-xl p-4 ring-1 ring-slate-200">
                    <p className="text-slate-500 text-xs mb-1 font-medium">Current Scenario</p>
                    <p className="text-slate-800 font-mono text-lg font-bold truncate">
                      {engineState.scenario || '-'}
                    </p>
                  </div>
                  <div className="bg-slate-100 rounded-xl p-4 ring-1 ring-slate-200">
                    <p className="text-slate-500 text-xs mb-1 font-medium">Progress</p>
                    <p className="text-slate-800 font-mono text-lg font-bold">
                      {engineState.current_step} / {engineState.total_steps}
                    </p>
                  </div>
                </div>

                <div className="grid grid-cols-3 gap-4">
                  <div className="bg-slate-100 rounded-xl p-4 ring-1 ring-slate-200">
                    <p className="text-slate-500 text-xs mb-1 font-medium">Elapsed</p>
                    <p className="text-cyan-600 font-mono font-bold">
                      {engineState.elapsed_time.toFixed(1)}s
                    </p>
                  </div>
                  <div className="bg-slate-100 rounded-xl p-4 ring-1 ring-slate-200">
                    <p className="text-slate-500 text-xs mb-1 font-medium">Time Scale</p>
                    <p className="text-slate-800 font-mono font-bold">
                      {engineState.time_scale}x
                    </p>
                  </div>
                  <div className="bg-slate-100 rounded-xl p-4 ring-1 ring-slate-200">
                    <p className="text-slate-500 text-xs mb-1 font-medium">Patterns</p>
                    <p className="text-purple-600 font-mono font-bold">
                      {engineState.active_patterns}
                    </p>
                  </div>
                </div>

                {/* Progress bar */}
                {engineState.total_steps > 0 && (
                  <div>
                    <div className="flex items-center justify-between text-xs text-slate-500 mb-2">
                      <span className="font-medium">Progress</span>
                      <span className="font-medium">{Math.round((engineState.current_step / engineState.total_steps) * 100)}%</span>
                    </div>
                    <div className="h-3 bg-slate-200 rounded-full overflow-hidden ring-1 ring-slate-200">
                      <div
                        className="h-full bg-gradient-to-r from-cyan-500 to-purple-500 transition-all duration-500"
                        style={{ width: `${(engineState.current_step / engineState.total_steps) * 100}%` }}
                      />
                    </div>
                  </div>
                )}
              </div>

              {/* Controls */}
              <div className="flex flex-col justify-center space-y-4">
                <div className="flex items-center gap-3">
                  {engineState.status === 'running' ? (
                    <>
                      <button
                        onClick={handlePause}
                        disabled={actionLoading}
                        className="btn btn-warning flex-1 flex items-center justify-center gap-2"
                      >
                        {actionLoading ? (
                          <Loader2 className="w-4 h-4 animate-spin" />
                        ) : (
                          <>
                            <Pause className="w-4 h-4" />
                            Pause
                          </>
                        )}
                      </button>
                      <button
                        onClick={handleStop}
                        disabled={actionLoading}
                        className="btn btn-danger flex-1 flex items-center justify-center gap-2"
                      >
                        {actionLoading ? (
                          <Loader2 className="w-4 h-4 animate-spin" />
                        ) : (
                          <>
                            <Square className="w-4 h-4" />
                            Stop
                          </>
                        )}
                      </button>
                    </>
                  ) : engineState.status === 'paused' ? (
                    <>
                      <button
                        onClick={handleResume}
                        disabled={actionLoading}
                        className="btn btn-success flex-1 flex items-center justify-center gap-2"
                      >
                        {actionLoading ? (
                          <Loader2 className="w-4 h-4 animate-spin" />
                        ) : (
                          <>
                            <Play className="w-4 h-4" />
                            Resume
                          </>
                        )}
                      </button>
                      <button
                        onClick={handleStop}
                        disabled={actionLoading}
                        className="btn btn-danger flex-1 flex items-center justify-center gap-2"
                      >
                        {actionLoading ? (
                          <Loader2 className="w-4 h-4 animate-spin" />
                        ) : (
                          <>
                            <Square className="w-4 h-4" />
                            Stop
                          </>
                        )}
                      </button>
                    </>
                  ) : (
                    <div className="text-center py-6 flex-1 bg-slate-100 rounded-xl ring-1 ring-slate-200">
                      <Sparkles className="w-8 h-8 text-slate-400 mx-auto mb-2" />
                      <p className="text-slate-500 font-medium">Select a scenario below to run</p>
                    </div>
                  )}
                </div>

                {engineState.error && (
                  <div className="p-4 bg-red-100 ring-1 ring-red-200 rounded-xl text-sm text-red-700 flex items-start gap-2">
                    <AlertTriangle className="w-5 h-5 flex-shrink-0" />
                    {engineState.error}
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="text-center py-12">
              <div className="w-16 h-16 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto mb-4">
                <Clock className="w-8 h-8 text-slate-400" />
              </div>
              <p className="text-slate-600 font-medium">Connecting to engine...</p>
            </div>
          )}
        </div>
      </div>

      {/* Scenarios List */}
      <div className="glass rounded-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200/60 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-purple-100">
              <FileText className="w-5 h-5 text-purple-600" />
            </div>
            <div>
              <h2 className="font-semibold text-slate-800">Available Scenarios</h2>
              <p className="text-xs text-slate-500">{scenarios.length} scenarios loaded</p>
            </div>
          </div>
        </div>
        <div className="divide-y divide-slate-200/60">
          {loading ? (
            <div className="flex items-center justify-center py-16">
              <Loader2 className="w-8 h-8 animate-spin text-cyan-600" />
            </div>
          ) : scenarios.length > 0 ? (
            scenarios.map(scenario => (
              <ScenarioItem
                key={scenario.name}
                scenario={scenario}
                isRunning={engineState?.scenario === scenario.name}
                isExpanded={expandedScenario === scenario.name}
                onToggle={() => setExpandedScenario(
                  expandedScenario === scenario.name ? null : scenario.name
                )}
                onRun={() => handleRun(scenario.name)}
                actionLoading={actionLoading}
              />
            ))
          ) : (
            <div className="text-center py-16">
              <div className="w-16 h-16 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto mb-4">
                <FileText className="w-8 h-8 text-slate-400" />
              </div>
              <p className="text-slate-600 font-medium">No scenarios available</p>
              <p className="text-slate-500 text-sm mt-1">Add YAML files to the scenarios folder</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

function ScenarioItem({
  scenario,
  isRunning,
  isExpanded,
  onToggle,
  onRun,
  actionLoading
}: {
  scenario: Scenario
  isRunning: boolean
  isExpanded: boolean
  onToggle: () => void
  onRun: () => void
  actionLoading: boolean
}) {
  return (
    <div className={`${isRunning ? 'bg-cyan-50' : ''}`}>
      <div
        className="flex items-center justify-between p-5 cursor-pointer hover:bg-slate-50 transition-colors"
        onClick={onToggle}
      >
        <div className="flex items-center gap-4">
          <div className={`p-2 rounded-lg transition-colors ${isExpanded ? 'bg-slate-200' : 'bg-slate-100'}`}>
            {isExpanded ? (
              <ChevronDown className="w-4 h-4 text-slate-500" />
            ) : (
              <ChevronRight className="w-4 h-4 text-slate-500" />
            )}
          </div>
          <div>
            <div className="flex items-center gap-3">
              <span className="font-bold text-slate-800">{scenario.name}</span>
              {isRunning && (
                <span className="badge badge-success flex items-center gap-1.5">
                  <span className="relative flex h-2 w-2">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                    <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
                  </span>
                  Running
                </span>
              )}
              {scenario.loop && (
                <span className="badge badge-purple flex items-center gap-1">
                  <Repeat className="w-3 h-3" />
                  Loop
                </span>
              )}
            </div>
            {scenario.description && (
              <p className="text-sm text-slate-500 mt-1 line-clamp-1">
                {scenario.description}
              </p>
            )}
          </div>
        </div>
        <div className="flex items-center gap-6">
          <div className="text-right">
            <div className="text-sm text-slate-800 font-mono font-semibold">{scenario.steps.length} steps</div>
            {scenario.duration && (
              <div className="text-xs text-slate-500 flex items-center gap-1 justify-end">
                <Timer className="w-3 h-3" />
                {scenario.duration}s
              </div>
            )}
          </div>
          <button
            onClick={(e) => {
              e.stopPropagation()
              onRun()
            }}
            disabled={actionLoading || isRunning}
            className="btn btn-success flex items-center gap-2"
          >
            {actionLoading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <>
                <Play className="w-4 h-4" />
                Run
              </>
            )}
          </button>
        </div>
      </div>

      {isExpanded && (
        <div className="px-5 pb-5 animate-fade-in">
          <div className="bg-slate-100 rounded-xl p-5 space-y-5 ring-1 ring-slate-200">
            {/* Description */}
            {scenario.description && (
              <div>
                <h4 className="text-sm font-semibold text-slate-600 mb-2">Description</h4>
                <p className="text-sm text-slate-700">{scenario.description}</p>
              </div>
            )}

            {/* Settings */}
            <div className="grid grid-cols-3 gap-4">
              <div className="bg-white rounded-lg p-3 ring-1 ring-slate-200">
                <span className="text-xs text-slate-500 font-medium">Time Scale</span>
                <p className="text-slate-800 font-mono font-bold">{scenario.time_scale}x</p>
              </div>
              <div className="bg-white rounded-lg p-3 ring-1 ring-slate-200">
                <span className="text-xs text-slate-500 font-medium">Duration</span>
                <p className="text-slate-800 font-mono font-bold">{scenario.duration || '∞'}s</p>
              </div>
              <div className="bg-white rounded-lg p-3 ring-1 ring-slate-200">
                <span className="text-xs text-slate-500 font-medium">Loop</span>
                <p className="text-slate-800 font-mono font-bold">{scenario.loop ? 'Yes' : 'No'}</p>
              </div>
            </div>

            {/* Steps Timeline */}
            <div>
              <h4 className="text-sm font-semibold text-slate-600 mb-3">Steps Timeline</h4>
              <div className="space-y-2 max-h-48 overflow-auto pr-2">
                {scenario.steps.map((step, i) => (
                  <div
                    key={i}
                    className="flex items-start gap-4 text-sm bg-white p-3 rounded-lg ring-1 ring-slate-200"
                  >
                    <span className="text-cyan-600 font-mono font-bold w-14 flex-shrink-0">
                      {step.time}s
                    </span>
                    <div className="flex-1">
                      {step.description && (
                        <p className="text-slate-800 font-medium">{step.description}</p>
                      )}
                      <p className="text-slate-500 text-xs mt-1">
                        {step.actions.length} action{step.actions.length !== 1 ? 's' : ''}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function StatusBadge({ status }: { status: string }) {
  const statusConfig: Record<string, { className: string; icon: React.ReactNode }> = {
    running: { className: 'badge-success', icon: <Play className="w-3 h-3" /> },
    paused: { className: 'badge-warning', icon: <Pause className="w-3 h-3" /> },
    stopped: { className: 'badge-danger', icon: <Square className="w-3 h-3" /> },
    idle: { className: 'badge-info', icon: <Clock className="w-3 h-3" /> },
    completed: { className: 'badge-success', icon: <CheckCircle className="w-3 h-3" /> },
    error: { className: 'badge-danger', icon: <AlertTriangle className="w-3 h-3" /> },
  }

  const config = statusConfig[status] || statusConfig.idle

  return (
    <span className={`badge ${config.className} flex items-center gap-1.5`}>
      {config.icon}
      {status}
    </span>
  )
}
