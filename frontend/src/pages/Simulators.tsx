import { useState, useEffect } from 'react'
import { 
  Server, 
  Play, 
  Square, 
  Trash2, 
  Plus,
  RefreshCw,
  CheckCircle,
  AlertTriangle,
  Clock,
  Loader2,
  Wifi,
  Activity,
  Database,
  X,
  Zap,
  Copy,
  Check,
  Radio,
  Cpu
} from 'lucide-react'
import { api, Simulator, SimulatorConfig, TagDefinition, SimulatorDetails, TagDetails } from '../hooks/useApi'

export default function Simulators() {
  const [simulators, setSimulators] = useState<Simulator[]>([])
  const [loading, setLoading] = useState(true)
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [actionLoading, setActionLoading] = useState<string | null>(null)
  const [selectedSimulator, setSelectedSimulator] = useState<string | null>(null)

  useEffect(() => {
    loadSimulators()
  }, [])

  async function loadSimulators() {
    setLoading(true)
    try {
      const res = await api.getSimulators()
      if (res.data) setSimulators(res.data.simulators)
    } catch (e) {
      console.error('Failed to load simulators:', e)
    } finally {
      setLoading(false)
    }
  }

  async function handleStart(name: string) {
    setActionLoading(name)
    try {
      await api.startSimulator(name)
      await loadSimulators()
    } catch (e) {
      console.error('Failed to start simulator:', e)
    } finally {
      setActionLoading(null)
    }
  }

  async function handleStop(name: string) {
    setActionLoading(name)
    try {
      await api.stopSimulator(name)
      await loadSimulators()
    } catch (e) {
      console.error('Failed to stop simulator:', e)
    } finally {
      setActionLoading(null)
    }
  }

  async function handleDelete(name: string) {
    if (!confirm(`Delete simulator "${name}"?`)) return
    
    setActionLoading(name)
    try {
      await api.deleteSimulator(name)
      await loadSimulators()
    } catch (e) {
      console.error('Failed to delete simulator:', e)
    } finally {
      setActionLoading(null)
    }
  }

  async function handleCreate(config: SimulatorConfig) {
    try {
      await api.createSimulator(config)
      await loadSimulators()
      setShowCreateModal(false)
    } catch (e) {
      console.error('Failed to create simulator:', e)
    }
  }

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-purple-100 to-pink-100 ring-1 ring-purple-200">
            <Server className="w-6 h-6 text-purple-600" />
          </div>
          <div>
            <h1 className="text-3xl font-bold text-slate-800">Simulators</h1>
            <p className="text-slate-500 mt-0.5">Manage protocol simulators (OPC UA, Modbus, MQTT, REST)</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={loadSimulators}
            className="btn btn-secondary flex items-center gap-2"
            disabled={loading}
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            <span className="hidden sm:inline">Refresh</span>
          </button>
          <button
            onClick={() => setShowCreateModal(true)}
            className="btn btn-primary flex items-center gap-2"
          >
            <Plus className="w-4 h-4" />
            Create Simulator
          </button>
        </div>
      </div>

      {/* Simulators Grid */}
      {loading ? (
        <div className="flex items-center justify-center py-20">
          <div className="text-center">
            <Loader2 className="w-10 h-10 animate-spin text-cyan-600 mx-auto" />
            <p className="text-slate-500 mt-4">Loading simulators...</p>
          </div>
        </div>
      ) : simulators.length > 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5 stagger-children">
          {simulators.map((sim) => (
            <SimulatorCard
              key={sim.name}
              simulator={sim}
              onStart={() => handleStart(sim.name)}
              onStop={() => handleStop(sim.name)}
              onDelete={() => handleDelete(sim.name)}
              onViewDetails={() => setSelectedSimulator(sim.name)}
              loading={actionLoading === sim.name}
            />
          ))}
        </div>
      ) : (
        <div className="glass rounded-3xl p-16 text-center">
          <div className="w-20 h-20 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto mb-6">
            <Server className="w-10 h-10 text-slate-400" />
          </div>
          <h3 className="text-2xl font-bold text-slate-800 mb-3">No Simulators Yet</h3>
          <p className="text-slate-500 mb-8 max-w-md mx-auto">
            Create your first simulator to start testing industrial data flows and protocols.
          </p>
          <button
            onClick={() => setShowCreateModal(true)}
            className="btn btn-primary btn-lg"
          >
            <Plus className="w-5 h-5 mr-2" />
            Create Your First Simulator
          </button>
        </div>
      )}

      {/* Create Modal */}
      {showCreateModal && (
        <CreateSimulatorModal
          onClose={() => setShowCreateModal(false)}
          onCreate={handleCreate}
        />
      )}

      {/* Details Modal */}
      {selectedSimulator && (
        <SimulatorDetailsModal
          simulatorName={selectedSimulator}
          onClose={() => setSelectedSimulator(null)}
        />
      )}
    </div>
  )
}

function SimulatorCard({
  simulator,
  onStart,
  onStop,
  onDelete,
  onViewDetails,
  loading
}: {
  simulator: Simulator
  onStart: () => void
  onStop: () => void
  onDelete: () => void
  onViewDetails: () => void
  loading: boolean
}) {
  const statusConfig: Record<string, { color: string; bgColor: string; icon: React.ReactNode; text: string }> = {
    running: { 
      color: 'text-emerald-700', 
      bgColor: 'bg-emerald-100 ring-1 ring-emerald-200',
      icon: <CheckCircle className="w-4 h-4" />,
      text: 'Running'
    },
    stopped: { 
      color: 'text-slate-600', 
      bgColor: 'bg-slate-100 ring-1 ring-slate-200',
      icon: <Square className="w-4 h-4" />,
      text: 'Stopped'
    },
    starting: { 
      color: 'text-amber-700', 
      bgColor: 'bg-amber-100 ring-1 ring-amber-200',
      icon: <Clock className="w-4 h-4" />,
      text: 'Starting'
    },
    error: { 
      color: 'text-red-700', 
      bgColor: 'bg-red-100 ring-1 ring-red-200',
      icon: <AlertTriangle className="w-4 h-4" />,
      text: 'Error'
    },
  }

  const status = statusConfig[simulator.status] || statusConfig.stopped

  const typeConfig: Record<string, { icon: React.ReactNode; color: string; label: string }> = {
    opcua: { icon: <Database className="w-4 h-4" />, color: 'protocol-opcua', label: 'OPC UA' },
    modbus: { icon: <Cpu className="w-4 h-4" />, color: 'protocol-modbus', label: 'Modbus' },
    mqtt: { icon: <Radio className="w-4 h-4" />, color: 'protocol-mqtt', label: 'MQTT' },
    rest: { icon: <Activity className="w-4 h-4" />, color: 'protocol-rest', label: 'REST' },
  }

  const type = typeConfig[simulator.type] || typeConfig.rest

  return (
    <div 
      className="glass rounded-2xl overflow-hidden cursor-pointer group hover:ring-2 hover:ring-cyan-400 transition-all duration-300"
      onClick={onViewDetails}
    >
      {/* Card Header */}
      <div className="px-5 py-4 border-b border-slate-200/60 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className={`p-2 rounded-lg ${type.color}`}>
            {type.icon}
          </div>
          <div>
            <h3 className="font-semibold text-slate-800 group-hover:text-cyan-600 transition-colors">
              {simulator.name}
            </h3>
            <span className={`text-xs font-semibold ${type.color.replace('protocol-', 'text-').replace('bg-', '').split('/')[0]}`}>
              {type.label}
            </span>
          </div>
        </div>
        <div className={`px-3 py-1.5 rounded-lg ${status.bgColor} ${status.color} flex items-center gap-1.5`}>
          {status.icon}
          <span className="text-xs font-semibold">{status.text}</span>
        </div>
      </div>

      {/* Card Body */}
      <div className="p-5 space-y-4">
        {/* Stats */}
        <div className="grid grid-cols-2 gap-4">
          <div className="bg-slate-100 rounded-xl p-3">
            <p className="text-slate-500 text-xs mb-1 font-medium">Tags</p>
            <p className="text-xl font-bold text-slate-800 font-mono">{simulator.tags_count}</p>
          </div>
          <div className="bg-slate-100 rounded-xl p-3">
            <p className="text-slate-500 text-xs mb-1 font-medium">Last Update</p>
            <p className="text-sm font-mono text-slate-600">
              {simulator.last_update 
                ? new Date(simulator.last_update).toLocaleTimeString()
                : '-'}
            </p>
          </div>
        </div>

        {/* Error message */}
        {simulator.error_message && (
          <div className="p-3 bg-red-100 ring-1 ring-red-200 rounded-xl text-xs text-red-700 font-medium">
            {simulator.error_message}
          </div>
        )}

        {/* Actions */}
        <div className="flex items-center gap-2 pt-2">
          {simulator.status === 'running' ? (
            <button
              onClick={(e) => { e.stopPropagation(); onStop(); }}
              disabled={loading}
              className="btn btn-warning flex-1 flex items-center justify-center gap-2"
            >
              {loading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <>
                  <Square className="w-4 h-4" />
                  Stop
                </>
              )}
            </button>
          ) : (
            <button
              onClick={(e) => { e.stopPropagation(); onStart(); }}
              disabled={loading}
              className="btn btn-success flex-1 flex items-center justify-center gap-2"
            >
              {loading ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <>
                  <Play className="w-4 h-4" />
                  Start
                </>
              )}
            </button>
          )}
          <button
            onClick={(e) => { e.stopPropagation(); onDelete(); }}
            disabled={loading}
            className="btn btn-danger px-3"
          >
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  )
}

function CreateSimulatorModal({
  onClose,
  onCreate
}: {
  onClose: () => void
  onCreate: (config: SimulatorConfig) => void
}) {
  const [name, setName] = useState('')
  const [type, setType] = useState<'opcua' | 'modbus' | 'mqtt' | 'rest'>('opcua')
  const [tags, setTags] = useState<TagDefinition[]>([
    { name: 'Tag1', data_type: 'float', initial_value: 0 }
  ])

  function addTag() {
    setTags([...tags, { 
      name: `Tag${tags.length + 1}`, 
      data_type: 'float', 
      initial_value: 0 
    }])
  }

  function removeTag(index: number) {
    setTags(tags.filter((_, i) => i !== index))
  }

  function updateTag(index: number, updates: Partial<TagDefinition>) {
    setTags(tags.map((t, i) => i === index ? { ...t, ...updates } : t))
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    onCreate({
      name,
      type,
      enabled: true,
      tags,
      update_interval_ms: 1000
    })
  }

  return (
    <div 
      className="modal-backdrop animate-fade-in"
      onClick={onClose}
    >
      <div
        className="modal animate-scale-in"
        onClick={e => e.stopPropagation()}
      >
        <div className="modal-header">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-cyan-100">
              <Plus className="w-5 h-5 text-cyan-600" />
            </div>
            <h2 className="text-xl font-bold text-slate-800">Create Simulator</h2>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600 transition-colors">
            <X className="w-5 h-5" />
          </button>
        </div>
        <form onSubmit={handleSubmit} className="modal-body space-y-5">
          {/* Name */}
          <div>
            <label className="block text-sm font-semibold text-slate-600 mb-2">Name</label>
            <input
              type="text"
              value={name}
              onChange={e => setName(e.target.value)}
              placeholder="e.g., PLC_Compressor"
              className="input"
              required
            />
          </div>

          {/* Type */}
          <div>
            <label className="block text-sm font-semibold text-slate-600 mb-2">Protocol Type</label>
            <div className="grid grid-cols-4 gap-2">
              {(['opcua', 'modbus', 'mqtt', 'rest'] as const).map((t) => (
                <button
                  key={t}
                  type="button"
                  onClick={() => setType(t)}
                  className={`p-3 rounded-xl text-center transition-all ${
                    type === t 
                      ? 'bg-cyan-100 ring-2 ring-cyan-500 text-cyan-700' 
                      : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                  }`}
                >
                  <span className="text-xs font-bold uppercase">{t}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Tags */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <label className="text-sm font-semibold text-slate-600">Tags</label>
              <button
                type="button"
                onClick={addTag}
                className="text-xs text-cyan-600 hover:text-cyan-700 flex items-center gap-1 font-semibold"
              >
                <Plus className="w-3 h-3" />
                Add Tag
              </button>
            </div>
            <div className="space-y-2 max-h-48 overflow-auto pr-2">
              {tags.map((tag, i) => (
                <div key={i} className="flex items-center gap-2 bg-slate-100 p-2 rounded-lg">
                  <input
                    type="text"
                    value={tag.name}
                    onChange={e => updateTag(i, { name: e.target.value })}
                    placeholder="Tag name"
                    className="input flex-1 py-2"
                  />
                  <select
                    value={tag.data_type}
                    onChange={e => updateTag(i, { data_type: e.target.value })}
                    className="input w-24 py-2"
                  >
                    <option value="float">Float</option>
                    <option value="int32">Int32</option>
                    <option value="boolean">Boolean</option>
                    <option value="string">String</option>
                  </select>
                  <input
                    type="number"
                    value={tag.initial_value as number}
                    onChange={e => updateTag(i, { initial_value: parseFloat(e.target.value) })}
                    placeholder="Initial"
                    className="input w-20 py-2"
                  />
                  {tags.length > 1 && (
                    <button
                      type="button"
                      onClick={() => removeTag(i)}
                      className="p-2 text-red-500 hover:text-red-600 hover:bg-red-100 rounded-lg transition-colors"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        </form>
        <div className="modal-footer">
          <button type="button" onClick={onClose} className="btn btn-ghost">
            Cancel
          </button>
          <button onClick={handleSubmit} className="btn btn-primary">
            Create Simulator
          </button>
        </div>
      </div>
    </div>
  )
}


function SimulatorDetailsModal({
  simulatorName,
  onClose
}: {
  simulatorName: string
  onClose: () => void
}) {
  const [details, setDetails] = useState<SimulatorDetails | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [liveValues, setLiveValues] = useState<Record<string, { value: unknown; timestamp: string }>>({})

  useEffect(() => {
    async function loadDetails() {
      setLoading(true)
      try {
        const res = await api.getSimulatorDetails(simulatorName)
        if (res.data) {
          setDetails(res.data)
          const values: Record<string, { value: unknown; timestamp: string }> = {}
          res.data.tags.forEach((tag: TagDetails) => {
            values[tag.name] = {
              value: tag.current_value,
              timestamp: tag.last_updated || new Date().toISOString()
            }
          })
          setLiveValues(values)
        }
      } catch (e) {
        setError(e instanceof Error ? e.message : 'Failed to load details')
      } finally {
        setLoading(false)
      }
    }
    loadDetails()
  }, [simulatorName])

  useEffect(() => {
    if (!details || details.status !== 'running') return

    const interval = setInterval(async () => {
      try {
        const res = await api.getSimulatorValues(simulatorName)
        if (res.data?.values) {
          const values: Record<string, { value: unknown; timestamp: string }> = {}
          res.data.values.forEach((v) => {
            values[v.tag] = {
              value: v.value,
              timestamp: v.timestamp
            }
          })
          setLiveValues(values)
        }
      } catch (e) {
        console.error('Failed to poll values:', e)
      }
    }, details.update_interval_ms || 1000)

    return () => clearInterval(interval)
  }, [details, simulatorName])

  const typeConfig: Record<string, { icon: React.ReactNode; color: string; label: string }> = {
    opcua: { icon: <Database className="w-5 h-5" />, color: 'text-blue-600', label: 'OPC UA' },
    modbus: { icon: <Cpu className="w-5 h-5" />, color: 'text-emerald-600', label: 'Modbus TCP' },
    mqtt: { icon: <Radio className="w-5 h-5" />, color: 'text-purple-600', label: 'MQTT' },
    rest: { icon: <Activity className="w-5 h-5" />, color: 'text-orange-600', label: 'REST API' },
  }

  return (
    <div 
      className="modal-backdrop animate-fade-in"
      onClick={onClose}
    >
      <div
        className="modal max-w-4xl animate-scale-in"
        onClick={e => e.stopPropagation()}
      >
        {/* Header */}
        <div className="modal-header">
          <div className="flex items-center gap-3">
            {details && (
              <div className={`p-2 rounded-lg ${typeConfig[details.type]?.color.replace('text', 'bg')}-100`}>
                {typeConfig[details.type]?.icon}
              </div>
            )}
            <div>
              <h2 className="text-xl font-bold text-slate-800">{simulatorName}</h2>
              {details && (
                <span className={`text-sm font-semibold ${typeConfig[details.type]?.color}`}>
                  {typeConfig[details.type]?.label}
                </span>
              )}
            </div>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600 transition-colors">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="modal-body space-y-6 max-h-[70vh] overflow-y-auto">
          {loading ? (
            <div className="flex items-center justify-center py-16">
              <Loader2 className="w-8 h-8 animate-spin text-cyan-600" />
            </div>
          ) : error ? (
            <div className="text-center py-12 text-red-600 font-medium">{error}</div>
          ) : details ? (
            <>
              {/* Status Banner */}
              <div className={`p-5 rounded-2xl ${
                details.status === 'running' 
                  ? 'bg-gradient-to-r from-emerald-100 to-cyan-100 ring-1 ring-emerald-200' 
                  : 'bg-slate-100 ring-1 ring-slate-200'
              }`}>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    {details.status === 'running' ? (
                      <div className="relative">
                        <div className="p-3 rounded-xl bg-emerald-200">
                          <Zap className="w-6 h-6 text-emerald-600" />
                        </div>
                        <span className="absolute -top-1 -right-1 w-3 h-3 bg-emerald-500 rounded-full animate-ping" />
                      </div>
                    ) : (
                      <div className="p-3 rounded-xl bg-slate-200">
                        <Square className="w-6 h-6 text-slate-500" />
                      </div>
                    )}
                    <div>
                      <p className="font-bold text-slate-800 text-lg">
                        {details.status === 'running' ? 'Publishing Data' : 'Stopped'}
                      </p>
                      <p className="text-sm text-slate-600">
                        {details.status === 'running' 
                          ? `Updating every ${details.update_interval_ms}ms`
                          : 'Start the simulator to begin publishing'}
                      </p>
                    </div>
                  </div>
                  {details.started_at && (
                    <div className="text-right">
                      <p className="text-xs text-slate-500 font-medium">Started at</p>
                      <p className="text-sm text-slate-700 font-mono font-semibold">
                        {new Date(details.started_at).toLocaleTimeString()}
                      </p>
                    </div>
                  )}
                </div>
              </div>

              {/* Connection Info */}
              <div className="space-y-4">
                <div className="flex items-center gap-2">
                  <Wifi className="w-5 h-5 text-cyan-600" />
                  <h3 className="text-lg font-bold text-slate-800">Connection Details</h3>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  {details.connection.protocol && (
                    <InfoBox label="Protocol" value={details.connection.protocol} />
                  )}
                  {details.connection.host && (
                    <InfoBox label="Host" value={details.connection.host} />
                  )}
                  {details.connection.port && (
                    <InfoBox label="Port" value={String(details.connection.port)} highlight />
                  )}
                  {details.connection.endpoint && (
                    <InfoBox label="Endpoint" value={details.connection.endpoint} fullWidth />
                  )}
                  {details.connection.broker && (
                    <InfoBox label="Broker" value={details.connection.broker} />
                  )}
                  {details.connection.namespace && (
                    <InfoBox label="Namespace" value={details.connection.namespace} />
                  )}
                  {details.connection.connection_string && (
                    <InfoBox 
                      label="Connection String" 
                      value={details.connection.connection_string} 
                      fullWidth 
                      copyable
                    />
                  )}
                </div>
                {details.connection.description && (
                  <p className="text-sm text-slate-600 italic bg-slate-100 p-3 rounded-xl">
                    {details.connection.description}
                  </p>
                )}
              </div>

              {/* Live Tags */}
              <div className="space-y-4">
                <div className="flex items-center gap-2">
                  <Activity className="w-5 h-5 text-purple-600" />
                  <h3 className="text-lg font-bold text-slate-800">Live Tag Values</h3>
                  {details.status === 'running' && (
                    <div className="live-indicator ml-2">
                      <span>Live</span>
                    </div>
                  )}
                </div>
                <div className="glass rounded-xl overflow-hidden">
                  <table className="table">
                    <thead>
                      <tr>
                        <th>Tag</th>
                        <th>Type</th>
                        <th className="text-right">Value</th>
                        <th>Quality</th>
                        <th className="text-right">Last Update</th>
                      </tr>
                    </thead>
                    <tbody>
                      {details.tags.map((tag) => {
                        const live = liveValues[tag.name]
                        return (
                          <tr key={tag.name}>
                            <td>
                              <span className="font-mono text-slate-800 font-semibold">{tag.name}</span>
                              {tag.unit && (
                                <span className="ml-1 text-xs text-slate-500">({tag.unit})</span>
                              )}
                            </td>
                            <td>
                              <span className="badge badge-info text-xs">
                                {tag.data_type}
                              </span>
                            </td>
                            <td className="text-right">
                              <span className="font-mono font-bold text-cyan-600">
                                {typeof live?.value === 'number' 
                                  ? live.value.toFixed(3) 
                                  : String(live?.value ?? '-')}
                              </span>
                            </td>
                            <td>
                              <span className={`badge text-xs ${
                                tag.quality === 'good' 
                                  ? 'badge-success' 
                                  : 'badge-warning'
                              }`}>
                                {tag.quality}
                              </span>
                            </td>
                            <td className="text-right text-xs text-slate-500 font-mono">
                              {live?.timestamp 
                                ? new Date(live.timestamp).toLocaleTimeString()
                                : '-'}
                            </td>
                          </tr>
                        )
                      })}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* MQTT Topics */}
              {details.connection.topics && details.connection.topics.length > 0 && (
                <div className="space-y-4">
                  <div className="flex items-center gap-2">
                    <Database className="w-5 h-5 text-amber-600" />
                    <h3 className="text-lg font-bold text-slate-800">MQTT Topics</h3>
                  </div>
                  <div className="space-y-2">
                    {details.connection.topics.map((topic, i) => (
                      <div 
                        key={i}
                        className="font-mono text-sm bg-slate-100 px-4 py-3 rounded-xl ring-1 ring-slate-200 text-slate-700"
                      >
                        {topic}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          ) : null}
        </div>
      </div>
    </div>
  )
}


function InfoBox({ 
  label, 
  value, 
  highlight = false, 
  fullWidth = false,
  copyable = false
}: { 
  label: string
  value: string
  highlight?: boolean
  fullWidth?: boolean
  copyable?: boolean
}) {
  const [copied, setCopied] = useState(false)

  const handleCopy = () => {
    navigator.clipboard.writeText(value)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div className={`bg-slate-100 rounded-xl p-4 ring-1 ring-slate-200 ${fullWidth ? 'col-span-2' : ''}`}>
      <p className="text-xs text-slate-500 mb-1.5 font-medium">{label}</p>
      <div className="flex items-center justify-between gap-2">
        <p className={`font-mono text-sm ${highlight ? 'text-cyan-600 font-bold' : 'text-slate-800'} truncate`}>
          {value}
        </p>
        {copyable && (
          <button 
            onClick={handleCopy}
            className="p-1.5 text-slate-400 hover:text-cyan-600 hover:bg-cyan-100 rounded-lg transition-all"
          >
            {copied ? <Check className="w-4 h-4 text-emerald-600" /> : <Copy className="w-4 h-4" />}
          </button>
        )}
      </div>
    </div>
  )
}
