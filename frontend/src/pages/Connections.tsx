import { useState, useEffect } from 'react'
import { 
  Plug, 
  CheckCircle, 
  XCircle, 
  Loader2,
  Send,
  RefreshCw,
  Trash2,
  ArrowRight,
  ArrowLeft,
  Wifi,
  WifiOff,
  Database,
  Server,
  Zap,
  Eye,
  Plus,
  Radio,
  Cpu,
  Activity,
  Globe,
  Clock
} from 'lucide-react'
import { 
  api, 
  DataSourceConnection, 
  ConnectionTestResult,
  DataValidationResultItem,
  CommunicationLog,
  Simulator
} from '../hooks/useApi'

const protocolConfig = {
  opcua: { 
    color: 'bg-blue-100 text-blue-700 ring-1 ring-blue-200', 
    icon: Database,
    label: 'OPC UA'
  },
  modbus: { 
    color: 'bg-emerald-100 text-emerald-700 ring-1 ring-emerald-200', 
    icon: Cpu,
    label: 'Modbus'
  },
  mqtt: { 
    color: 'bg-purple-100 text-purple-700 ring-1 ring-purple-200', 
    icon: Radio,
    label: 'MQTT'
  },
  rest: { 
    color: 'bg-orange-100 text-orange-700 ring-1 ring-orange-200', 
    icon: Globe,
    label: 'REST'
  },
}

const defaultPorts = {
  opcua: 4840,
  modbus: 5020,
  mqtt: 1883,
  rest: 8080,
}

export default function Connections() {
  const [activeTab, setActiveTab] = useState<'connect' | 'validate' | 'publish' | 'logs'>('connect')
  const [simulators, setSimulators] = useState<Simulator[]>([])

  useEffect(() => {
    loadSimulators()
  }, [])

  const loadSimulators = async () => {
    try {
      const res = await api.getSimulators()
      if (res.data) {
        setSimulators(res.data.simulators)
      }
    } catch (error) {
      console.error('Failed to load simulators:', error)
    }
  }

  const tabs = [
    { id: 'connect', label: 'Test Connection', icon: Wifi, description: 'Test connectivity to data sources' },
    { id: 'validate', label: 'Validate Data', icon: CheckCircle, description: 'Validate data against schemas' },
    { id: 'publish', label: 'Publish Data', icon: Send, description: 'Publish data to simulators' },
    { id: 'logs', label: 'Communication Logs', icon: Eye, description: 'View client-server messages' },
  ]

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-emerald-100 to-cyan-100 ring-1 ring-emerald-200">
            <Plug className="w-6 h-6 text-emerald-600" />
          </div>
          <div>
            <h1 className="text-3xl font-bold text-slate-800">Connections</h1>
            <p className="text-slate-500 mt-0.5">Connect, validate, and publish data to simulators</p>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="glass rounded-2xl p-2">
        <div className="flex flex-wrap gap-2">
          {tabs.map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as typeof activeTab)}
              className={`flex items-center gap-2 px-5 py-3 rounded-xl text-sm font-semibold transition-all duration-300 ${
                activeTab === tab.id
                  ? 'bg-white text-cyan-600 shadow-md ring-1 ring-slate-200/60'
                  : 'text-slate-500 hover:text-slate-700 hover:bg-white/60'
              }`}
            >
              <tab.icon className="w-4 h-4" />
              <span className="hidden sm:inline">{tab.label}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Tab Content */}
      <div className="animate-fade-in">
        {activeTab === 'connect' && <ConnectionTester simulators={simulators} />}
        {activeTab === 'validate' && <DataValidator simulators={simulators} />}
        {activeTab === 'publish' && <DataPublisher simulators={simulators} onPublish={loadSimulators} />}
        {activeTab === 'logs' && <CommunicationLogs />}
      </div>
    </div>
  )
}


function ConnectionTester({ simulators }: { simulators: Simulator[] }) {
  const [connection, setConnection] = useState<DataSourceConnection>({
    name: 'TestConnection',
    type: 'opcua',
    host: 'localhost',
    port: 4840,
  })
  const [testing, setTesting] = useState(false)
  const [result, setResult] = useState<ConnectionTestResult | null>(null)

  const handleTypeChange = (type: DataSourceConnection['type']) => {
    setConnection(prev => ({
      ...prev,
      type,
      port: defaultPorts[type],
    }))
    setResult(null)
  }

  const testConnection = async () => {
    setTesting(true)
    setResult(null)
    
    try {
      const res = await api.testConnection(connection)
      if (res.data) {
        setResult(res.data)
      }
    } catch (error) {
      setResult({
        success: false,
        connection_name: connection.name,
        protocol: connection.type,
        host: connection.host,
        port: connection.port,
        error: error instanceof Error ? error.message : 'Connection test failed'
      })
    } finally {
      setTesting(false)
    }
  }

  const connectToSimulator = (sim: Simulator) => {
    const type = sim.type as DataSourceConnection['type']
    setConnection({
      name: sim.name,
      type,
      host: 'localhost',
      port: defaultPorts[type],
    })
    setResult(null)
  }

  const runningSimulators = simulators.filter(s => s.status === 'running')

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      {/* Connection Form */}
      <div className="glass rounded-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200/60 flex items-center gap-3">
          <div className="p-2 rounded-lg bg-cyan-100">
            <Wifi className="w-5 h-5 text-cyan-600" />
          </div>
          <div>
            <h2 className="font-semibold text-slate-800">Test Data Source Connection</h2>
            <p className="text-xs text-slate-500">Verify connectivity to your data sources</p>
          </div>
        </div>
        <div className="p-6 space-y-5">
          {/* Quick Connect */}
          {runningSimulators.length > 0 && (
            <div>
              <label className="block text-sm font-semibold text-slate-600 mb-3">Quick Connect</label>
              <div className="flex flex-wrap gap-2">
                {runningSimulators.map(sim => {
                  const config = protocolConfig[sim.type as keyof typeof protocolConfig]
                  return (
                    <button
                      key={sim.name}
                      onClick={() => connectToSimulator(sim)}
                      className={`px-4 py-2 rounded-xl text-sm font-semibold ${config.color} hover:opacity-80 transition-all flex items-center gap-2`}
                    >
                      <config.icon className="w-4 h-4" />
                      {sim.name}
                    </button>
                  )
                })}
              </div>
            </div>
          )}

          {runningSimulators.length === 0 && (
            <div className="bg-amber-100 ring-1 ring-amber-200 rounded-xl p-4 text-sm text-amber-700">
              <p className="font-semibold">No running simulators</p>
              <p className="text-amber-600 mt-1">Start a simulator to quick connect</p>
            </div>
          )}

          <div>
            <label className="block text-sm font-semibold text-slate-600 mb-2">Connection Name</label>
            <input
              type="text"
              value={connection.name}
              onChange={e => setConnection(prev => ({ ...prev, name: e.target.value }))}
              className="input"
              placeholder="MyConnection"
            />
          </div>

          <div>
            <label className="block text-sm font-semibold text-slate-600 mb-3">Protocol</label>
            <div className="grid grid-cols-4 gap-2">
              {(Object.keys(protocolConfig) as Array<keyof typeof protocolConfig>).map(type => {
                const config = protocolConfig[type]
                return (
                  <button
                    key={type}
                    onClick={() => handleTypeChange(type)}
                    className={`p-3 rounded-xl text-center transition-all ${
                      connection.type === type
                        ? `${config.color}`
                        : 'bg-slate-100 text-slate-500 hover:bg-slate-200'
                    }`}
                  >
                    <config.icon className="w-5 h-5 mx-auto mb-1" />
                    <span className="text-xs font-bold">{config.label}</span>
                  </button>
                )
              })}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-semibold text-slate-600 mb-2">Host</label>
              <input
                type="text"
                value={connection.host}
                onChange={e => setConnection(prev => ({ ...prev, host: e.target.value }))}
                className="input"
                placeholder="localhost"
              />
            </div>
            <div>
              <label className="block text-sm font-semibold text-slate-600 mb-2">Port</label>
              <input
                type="number"
                value={connection.port}
                onChange={e => setConnection(prev => ({ ...prev, port: parseInt(e.target.value) || 0 }))}
                className="input"
              />
            </div>
          </div>

          <button
            onClick={testConnection}
            disabled={testing}
            className="btn btn-primary w-full flex items-center justify-center gap-2"
          >
            {testing ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Testing Connection...
              </>
            ) : (
              <>
                <Wifi className="w-4 h-4" />
                Test Connection
              </>
            )}
          </button>
        </div>
      </div>

      {/* Result Panel */}
      <div className="glass rounded-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200/60 flex items-center gap-3">
          <div className="p-2 rounded-lg bg-purple-100">
            <Activity className="w-5 h-5 text-purple-600" />
          </div>
          <div>
            <h2 className="font-semibold text-slate-800">Connection Result</h2>
            <p className="text-xs text-slate-500">Test results and diagnostics</p>
          </div>
        </div>
        <div className="p-6">
          {!result && !testing && (
            <div className="text-center py-16">
              <div className="w-16 h-16 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto mb-4">
                <WifiOff className="w-8 h-8 text-slate-400" />
              </div>
              <p className="text-slate-600 font-medium">No test results yet</p>
              <p className="text-slate-500 text-sm mt-1">Configure and test a connection</p>
            </div>
          )}

          {testing && (
            <div className="text-center py-16">
              <Loader2 className="w-12 h-12 mx-auto mb-4 text-cyan-600 animate-spin" />
              <p className="text-slate-600">Testing connection to {connection.host}:{connection.port}...</p>
            </div>
          )}

          {result && (
            <div className="space-y-5 animate-fade-in">
              {/* Status Banner */}
              <div className={`p-5 rounded-2xl flex items-center gap-4 ${
                result.success 
                  ? 'bg-gradient-to-r from-emerald-100 to-cyan-100 ring-1 ring-emerald-200' 
                  : 'bg-gradient-to-r from-red-100 to-orange-100 ring-1 ring-red-200'
              }`}>
                {result.success ? (
                  <div className="p-3 rounded-xl bg-emerald-200">
                    <CheckCircle className="w-8 h-8 text-emerald-600" />
                  </div>
                ) : (
                  <div className="p-3 rounded-xl bg-red-200">
                    <XCircle className="w-8 h-8 text-red-600" />
                  </div>
                )}
                <div>
                  <p className={`font-bold text-lg ${result.success ? 'text-emerald-700' : 'text-red-700'}`}>
                    {result.success ? 'Connection Successful!' : 'Connection Failed'}
                  </p>
                  <p className="text-sm text-slate-600">
                    {result.success 
                      ? `Connected to ${result.protocol.toUpperCase()} server` 
                      : result.error}
                  </p>
                </div>
              </div>

              {/* Connection Details */}
              <div className="space-y-3">
                <div className="flex justify-between py-3 border-b border-slate-200">
                  <span className="text-slate-500 font-medium">Protocol</span>
                  <span className={`badge ${protocolConfig[result.protocol as keyof typeof protocolConfig]?.color}`}>
                    {result.protocol.toUpperCase()}
                  </span>
                </div>
                <div className="flex justify-between py-3 border-b border-slate-200">
                  <span className="text-slate-500 font-medium">Host</span>
                  <span className="text-slate-800 font-mono">{result.host}</span>
                </div>
                <div className="flex justify-between py-3 border-b border-slate-200">
                  <span className="text-slate-500 font-medium">Port</span>
                  <span className="text-cyan-600 font-mono font-bold">{result.port}</span>
                </div>
                {result.latency_ms && (
                  <div className="flex justify-between py-3 border-b border-slate-200">
                    <span className="text-slate-500 font-medium">Latency</span>
                    <span className="text-slate-800">{result.latency_ms.toFixed(2)} ms</span>
                  </div>
                )}
              </div>

              {result.details && (
                <div>
                  <h4 className="text-sm text-slate-500 font-medium mb-2">Additional Details</h4>
                  <pre className="bg-slate-100 p-4 rounded-xl text-xs text-slate-700 overflow-auto ring-1 ring-slate-200">
                    {JSON.stringify(result.details, null, 2)}
                  </pre>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}


function DataValidator({ simulators }: { simulators: Simulator[] }) {
  const [selectedSimulator, setSelectedSimulator] = useState('')
  const [dataPoints, setDataPoints] = useState<Array<{ tag: string; value: string }>>([
    { tag: '', value: '' }
  ])
  const [validating, setValidating] = useState(false)
  const [results, setResults] = useState<DataValidationResultItem[]>([])

  const addDataPoint = () => {
    setDataPoints(prev => [...prev, { tag: '', value: '' }])
  }

  const removeDataPoint = (index: number) => {
    setDataPoints(prev => prev.filter((_, i) => i !== index))
  }

  const updateDataPoint = (index: number, field: 'tag' | 'value', value: string) => {
    setDataPoints(prev => prev.map((dp, i) => 
      i === index ? { ...dp, [field]: value } : dp
    ))
  }

  const validateData = async () => {
    if (!selectedSimulator) return
    
    setValidating(true)
    setResults([])
    
    try {
      const parsedDataPoints = dataPoints
        .filter(dp => dp.tag && dp.value)
        .map(dp => ({
          tag: dp.tag,
          value: parseValue(dp.value)
        }))

      const res = await api.validateData({
        simulator_name: selectedSimulator,
        data_points: parsedDataPoints
      })
      
      if (res.data) {
        setResults(res.data.results)
      }
    } catch (error) {
      console.error('Validation failed:', error)
    } finally {
      setValidating(false)
    }
  }

  const parseValue = (value: string): unknown => {
    const num = parseFloat(value)
    if (!isNaN(num)) return num
    if (value.toLowerCase() === 'true') return true
    if (value.toLowerCase() === 'false') return false
    return value
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      {/* Validation Form */}
      <div className="glass rounded-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200/60 flex items-center gap-3">
          <div className="p-2 rounded-lg bg-emerald-100">
            <CheckCircle className="w-5 h-5 text-emerald-600" />
          </div>
          <div>
            <h2 className="font-semibold text-slate-800">Validate Your Data</h2>
            <p className="text-xs text-slate-500">Check data against simulator schemas</p>
          </div>
        </div>
        <div className="p-6 space-y-5">
          <div>
            <label className="block text-sm font-semibold text-slate-600 mb-2">Target Simulator</label>
            <select
              value={selectedSimulator}
              onChange={e => setSelectedSimulator(e.target.value)}
              className="input"
            >
              <option value="">Select a simulator...</option>
              {simulators.map(sim => (
                <option key={sim.name} value={sim.name}>
                  {sim.name} ({sim.type.toUpperCase()}) - {sim.tags_count} tags
                </option>
              ))}
            </select>
          </div>

          <div>
            <div className="flex items-center justify-between mb-3">
              <label className="text-sm font-semibold text-slate-600">Data Points</label>
              <button
                onClick={addDataPoint}
                className="text-xs text-cyan-600 hover:text-cyan-700 flex items-center gap-1 font-semibold"
              >
                <Plus className="w-3 h-3" />
                Add Point
              </button>
            </div>
            <div className="space-y-2">
              {dataPoints.map((dp, index) => (
                <div key={index} className="flex gap-2 bg-slate-100 p-2 rounded-xl">
                  <input
                    type="text"
                    value={dp.tag}
                    onChange={e => updateDataPoint(index, 'tag', e.target.value)}
                    className="input flex-1 py-2"
                    placeholder="Tag name"
                  />
                  <input
                    type="text"
                    value={dp.value}
                    onChange={e => updateDataPoint(index, 'value', e.target.value)}
                    className="input flex-1 py-2"
                    placeholder="Value"
                  />
                  {dataPoints.length > 1 && (
                    <button
                      onClick={() => removeDataPoint(index)}
                      className="p-2 text-red-500 hover:text-red-600 hover:bg-red-100 rounded-lg transition-colors"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>

          <button
            onClick={validateData}
            disabled={validating || !selectedSimulator}
            className="btn btn-success w-full flex items-center justify-center gap-2"
          >
            {validating ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Validating...
              </>
            ) : (
              <>
                <CheckCircle className="w-4 h-4" />
                Validate Data
              </>
            )}
          </button>
        </div>
      </div>

      {/* Validation Results */}
      <div className="glass rounded-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200/60 flex items-center gap-3">
          <div className="p-2 rounded-lg bg-purple-100">
            <Database className="w-5 h-5 text-purple-600" />
          </div>
          <div>
            <h2 className="font-semibold text-slate-800">Validation Results</h2>
            <p className="text-xs text-slate-500">Schema validation feedback</p>
          </div>
        </div>
        <div className="p-6">
          {results.length === 0 && !validating && (
            <div className="text-center py-16">
              <div className="w-16 h-16 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto mb-4">
                <Database className="w-8 h-8 text-slate-400" />
              </div>
              <p className="text-slate-600 font-medium">No validation results</p>
              <p className="text-slate-500 text-sm mt-1">Enter data points and validate</p>
            </div>
          )}

          {validating && (
            <div className="text-center py-16">
              <Loader2 className="w-12 h-12 mx-auto mb-4 text-cyan-600 animate-spin" />
              <p className="text-slate-600">Validating data points...</p>
            </div>
          )}

          {results.length > 0 && (
            <div className="space-y-4 animate-fade-in">
              {/* Summary */}
              <div className="flex gap-3 mb-4">
                <div className="flex-1 bg-emerald-100 ring-1 ring-emerald-200 rounded-xl p-4 text-center">
                  <span className="text-2xl font-bold text-emerald-700">
                    {results.filter(r => r.is_valid).length}
                  </span>
                  <p className="text-xs text-emerald-600 mt-1 font-medium">Valid</p>
                </div>
                <div className="flex-1 bg-red-100 ring-1 ring-red-200 rounded-xl p-4 text-center">
                  <span className="text-2xl font-bold text-red-700">
                    {results.filter(r => !r.is_valid).length}
                  </span>
                  <p className="text-xs text-red-600 mt-1 font-medium">Invalid</p>
                </div>
              </div>

              {/* Results List */}
              <div className="space-y-3 max-h-[400px] overflow-y-auto pr-2">
                {results.map((result, index) => (
                  <div
                    key={index}
                    className={`p-4 rounded-xl ring-1 ${
                      result.is_valid
                        ? 'bg-emerald-50 ring-emerald-200'
                        : 'bg-red-50 ring-red-200'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-3">
                      <span className="font-mono font-bold text-slate-800">{result.tag}</span>
                      {result.is_valid ? (
                        <CheckCircle className="w-5 h-5 text-emerald-600" />
                      ) : (
                        <XCircle className="w-5 h-5 text-red-600" />
                      )}
                    </div>
                    <div className="text-sm space-y-2">
                      <div className="flex justify-between">
                        <span className="text-slate-500">Value:</span>
                        <span className="text-slate-800 font-mono">{String(result.provided_value)}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-slate-500">Type:</span>
                        <span className={result.expected_type === result.actual_type ? 'text-emerald-600' : 'text-amber-600'}>
                          {result.actual_type} → {result.expected_type}
                        </span>
                      </div>
                      {(result.min_value !== null || result.max_value !== null) && (
                        <div className="flex justify-between">
                          <span className="text-slate-500">Range:</span>
                          <span className={result.in_range ? 'text-emerald-600' : 'text-red-600'}>
                            [{result.min_value ?? '-∞'}, {result.max_value ?? '+∞'}]
                          </span>
                        </div>
                      )}
                    </div>
                    {result.errors.length > 0 && (
                      <div className="mt-3 text-sm text-red-600 space-y-1">
                        {result.errors.map((err, i) => (
                          <div key={i} className="flex items-start gap-2">
                            <XCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
                            {err}
                          </div>
                        ))}
                      </div>
                    )}
                    {result.warnings.length > 0 && (
                      <div className="mt-3 text-sm text-amber-600 space-y-1">
                        {result.warnings.map((warn, i) => (
                          <div key={i} className="flex items-start gap-2">
                            <Clock className="w-4 h-4 mt-0.5 flex-shrink-0" />
                            {warn}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}


function DataPublisher({ simulators, onPublish }: { simulators: Simulator[]; onPublish: () => void }) {
  const [selectedSimulator, setSelectedSimulator] = useState('')
  const [interval, setIntervalValue] = useState(1000)
  const [dataPoints, setDataPoints] = useState<Array<{ tag: string; value: string }>>([
    { tag: '', value: '' }
  ])
  const [publishing, setPublishing] = useState(false)
  const [autoPublish, setAutoPublish] = useState(false)
  const [publishCount, setPublishCount] = useState(0)

  const addDataPoint = () => {
    setDataPoints(prev => [...prev, { tag: '', value: '' }])
  }

  const removeDataPoint = (index: number) => {
    setDataPoints(prev => prev.filter((_, i) => i !== index))
  }

  const updateDataPoint = (index: number, field: 'tag' | 'value', value: string) => {
    setDataPoints(prev => prev.map((dp, i) => 
      i === index ? { ...dp, [field]: value } : dp
    ))
  }

  const parseValue = (value: string): unknown => {
    const num = parseFloat(value)
    if (!isNaN(num)) return num
    if (value.toLowerCase() === 'true') return true
    if (value.toLowerCase() === 'false') return false
    return value
  }

  const publishData = async () => {
    if (!selectedSimulator) return
    
    setPublishing(true)
    
    try {
      const parsedDataPoints = dataPoints
        .filter(dp => dp.tag && dp.value)
        .map(dp => ({
          tag: dp.tag,
          value: parseValue(dp.value)
        }))

      await api.publishData({
        simulator_name: selectedSimulator,
        interval_ms: interval,
        data_points: parsedDataPoints
      })
      
      setPublishCount(prev => prev + 1)
      onPublish()
    } catch (error) {
      console.error('Publish failed:', error)
    } finally {
      setPublishing(false)
    }
  }

  useEffect(() => {
    let timer: NodeJS.Timeout
    
    if (autoPublish && selectedSimulator) {
      timer = setInterval(() => {
        publishData()
      }, interval)
    }
    
    return () => {
      if (timer) clearInterval(timer)
    }
  }, [autoPublish, selectedSimulator, interval, dataPoints])

  const runningSimulators = simulators.filter(s => s.status === 'running')

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      {/* Publish Form */}
      <div className="glass rounded-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200/60 flex items-center gap-3">
          <div className="p-2 rounded-lg bg-amber-100">
            <Send className="w-5 h-5 text-amber-600" />
          </div>
          <div>
            <h2 className="font-semibold text-slate-800">Publish Data</h2>
            <p className="text-xs text-slate-500">Send data to running simulators</p>
          </div>
        </div>
        <div className="p-6 space-y-5">
          <div>
            <label className="block text-sm font-semibold text-slate-600 mb-2">Target Simulator</label>
            <select
              value={selectedSimulator}
              onChange={e => setSelectedSimulator(e.target.value)}
              className="input"
            >
              <option value="">Select a running simulator...</option>
              {runningSimulators.map(sim => (
                <option key={sim.name} value={sim.name}>
                  {sim.name} ({sim.type.toUpperCase()}) - {sim.tags_count} tags
                </option>
              ))}
            </select>
            {runningSimulators.length === 0 && (
              <p className="text-amber-600 text-sm mt-2 flex items-center gap-2 font-medium">
                <Clock className="w-4 h-4" />
                Start a simulator first
              </p>
            )}
          </div>

          <div>
            <label className="block text-sm font-semibold text-slate-600 mb-3">Publish Interval</label>
            <div className="flex flex-wrap gap-2">
              {[100, 500, 1000, 2000, 5000].map(ms => (
                <button
                  key={ms}
                  onClick={() => setIntervalValue(ms)}
                  className={`px-4 py-2 rounded-xl text-sm font-semibold transition-all ${
                    interval === ms
                      ? 'bg-cyan-100 text-cyan-700 ring-1 ring-cyan-200'
                      : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                  }`}
                >
                  {ms}ms
                </button>
              ))}
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-3">
              <label className="text-sm font-semibold text-slate-600">Data Points</label>
              <button
                onClick={addDataPoint}
                className="text-xs text-cyan-600 hover:text-cyan-700 flex items-center gap-1 font-semibold"
              >
                <Plus className="w-3 h-3" />
                Add Point
              </button>
            </div>
            <div className="space-y-2">
              {dataPoints.map((dp, index) => (
                <div key={index} className="flex gap-2 bg-slate-100 p-2 rounded-xl">
                  <input
                    type="text"
                    value={dp.tag}
                    onChange={e => updateDataPoint(index, 'tag', e.target.value)}
                    className="input flex-1 py-2"
                    placeholder="Tag name"
                  />
                  <input
                    type="text"
                    value={dp.value}
                    onChange={e => updateDataPoint(index, 'value', e.target.value)}
                    className="input flex-1 py-2"
                    placeholder="Value"
                  />
                  {dataPoints.length > 1 && (
                    <button
                      onClick={() => removeDataPoint(index)}
                      className="p-2 text-red-500 hover:text-red-600 hover:bg-red-100 rounded-lg transition-colors"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>

          <div className="flex gap-3">
            <button
              onClick={publishData}
              disabled={publishing || !selectedSimulator || runningSimulators.length === 0}
              className="btn btn-primary flex-1 flex items-center justify-center gap-2"
            >
              {publishing ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Send className="w-4 h-4" />
              )}
              Publish Once
            </button>
            <button
              onClick={() => setAutoPublish(!autoPublish)}
              disabled={!selectedSimulator || runningSimulators.length === 0}
              className={`btn flex-1 flex items-center justify-center gap-2 ${
                autoPublish ? 'btn-warning' : 'btn-success'
              }`}
            >
              {autoPublish ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Stop Auto
                </>
              ) : (
                <>
                  <Zap className="w-4 h-4" />
                  Auto Publish
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Status Panel */}
      <div className="glass rounded-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200/60 flex items-center gap-3">
          <div className="p-2 rounded-lg bg-purple-100">
            <Activity className="w-5 h-5 text-purple-600" />
          </div>
          <div>
            <h2 className="font-semibold text-slate-800">Publishing Status</h2>
            <p className="text-xs text-slate-500">Real-time publish metrics</p>
          </div>
        </div>
        <div className="p-6">
          <div className="grid grid-cols-2 gap-4 mb-6">
            <div className="bg-slate-100 rounded-xl p-5 text-center ring-1 ring-slate-200">
              <div className="text-4xl font-bold text-cyan-600 font-mono">{publishCount}</div>
              <div className="text-sm text-slate-500 mt-1 font-medium">Messages Published</div>
            </div>
            <div className="bg-slate-100 rounded-xl p-5 text-center ring-1 ring-slate-200">
              <div className="text-4xl font-bold text-slate-800 font-mono">{interval}</div>
              <div className="text-sm text-slate-500 mt-1 font-medium">Interval (ms)</div>
            </div>
          </div>

          {autoPublish && (
            <div className="bg-gradient-to-r from-emerald-100 to-cyan-100 ring-1 ring-emerald-200 rounded-xl p-5 mb-6 animate-fade-in">
              <div className="flex items-center gap-3">
                <div className="relative">
                  <div className="w-4 h-4 bg-emerald-500 rounded-full animate-pulse" />
                  <div className="absolute inset-0 w-4 h-4 bg-emerald-500 rounded-full animate-ping opacity-50" />
                </div>
                <div>
                  <span className="text-emerald-700 font-bold">Auto-Publishing Active</span>
                  <p className="text-sm text-slate-600 mt-0.5">
                    Publishing to {selectedSimulator} every {interval}ms
                  </p>
                </div>
              </div>
            </div>
          )}

          {selectedSimulator && (
            <div>
              <h4 className="text-sm text-slate-500 font-semibold mb-3">Target Simulator</h4>
              <div className="bg-slate-100 rounded-xl p-4 ring-1 ring-slate-200">
                <div className="flex items-center gap-3">
                  <Server className="w-6 h-6 text-cyan-600" />
                  <span className="font-bold text-slate-800">{selectedSimulator}</span>
                </div>
              </div>
            </div>
          )}

          {!selectedSimulator && (
            <div className="text-center py-8">
              <div className="w-16 h-16 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto mb-4">
                <Server className="w-8 h-8 text-slate-400" />
              </div>
              <p className="text-slate-600 font-medium">No simulator selected</p>
              <p className="text-slate-500 text-sm mt-1">Select a running simulator to publish</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}


function CommunicationLogs() {
  const [logs, setLogs] = useState<CommunicationLog[]>([])
  const [loading, setLoading] = useState(false)
  const [protocolFilter, setProtocolFilter] = useState<string>('')

  const loadLogs = async () => {
    setLoading(true)
    try {
      const res = await api.getCommunicationLogs(100, protocolFilter || undefined)
      if (res.data) {
        setLogs(res.data.logs)
      }
    } catch (error) {
      console.error('Failed to load logs:', error)
    } finally {
      setLoading(false)
    }
  }

  const clearLogs = async () => {
    try {
      await api.clearCommunicationLogs()
      setLogs([])
    } catch (error) {
      console.error('Failed to clear logs:', error)
    }
  }

  useEffect(() => {
    loadLogs()
    const interval = setInterval(loadLogs, 2000)
    return () => clearInterval(interval)
  }, [protocolFilter])

  return (
    <div className="glass rounded-2xl overflow-hidden">
      <div className="px-6 py-4 border-b border-slate-200/60 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-blue-100">
            <Eye className="w-5 h-5 text-blue-600" />
          </div>
          <div>
            <h2 className="font-semibold text-slate-800">Client ↔ Server Communication</h2>
            <p className="text-xs text-slate-500">{logs.length} messages captured</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={protocolFilter}
            onChange={e => setProtocolFilter(e.target.value)}
            className="input py-2 text-sm w-32"
          >
            <option value="">All</option>
            <option value="opcua">OPC UA</option>
            <option value="modbus">Modbus</option>
            <option value="mqtt">MQTT</option>
            <option value="rest">REST</option>
          </select>
          <button onClick={loadLogs} className="btn btn-secondary px-3 py-2">
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
          <button onClick={clearLogs} className="btn btn-danger px-3 py-2">
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      </div>
      <div className="p-6">
        {logs.length === 0 ? (
          <div className="text-center py-16">
            <div className="w-16 h-16 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto mb-4">
              <Eye className="w-8 h-8 text-slate-400" />
            </div>
            <p className="text-slate-600 font-medium">No communication logs yet</p>
            <p className="text-slate-500 text-sm mt-1">Publish data to see client-server communication</p>
          </div>
        ) : (
          <div className="space-y-3 max-h-[600px] overflow-auto pr-2">
            {logs.map((log, index) => (
              <div
                key={index}
                className={`p-4 rounded-xl ring-1 animate-fade-in ${
                  log.direction === 'client_to_server'
                    ? 'bg-blue-50 ring-blue-200'
                    : 'bg-emerald-50 ring-emerald-200'
                }`}
                style={{ animationDelay: `${index * 30}ms` }}
              >
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    {log.direction === 'client_to_server' ? (
                      <>
                        <span className="text-blue-700 font-mono text-sm font-semibold">{log.source}</span>
                        <ArrowRight className="w-4 h-4 text-blue-600" />
                        <span className="text-slate-800 font-mono text-sm font-semibold">{log.destination}</span>
                      </>
                    ) : (
                      <>
                        <span className="text-slate-800 font-mono text-sm font-semibold">{log.source}</span>
                        <ArrowLeft className="w-4 h-4 text-emerald-600" />
                        <span className="text-emerald-700 font-mono text-sm font-semibold">{log.destination}</span>
                      </>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    <span className={`badge ${protocolConfig[log.protocol as keyof typeof protocolConfig]?.color}`}>
                      {log.protocol.toUpperCase()}
                    </span>
                    <span className="text-xs text-slate-500">
                      {new Date(log.timestamp).toLocaleTimeString()}
                    </span>
                  </div>
                </div>
                <div className="flex flex-wrap items-center gap-4 text-sm">
                  <span className="text-slate-500">
                    Type: <span className="text-slate-800 font-medium">{log.message_type}</span>
                  </span>
                  <span className="text-slate-500">
                    Size: <span className="text-slate-800 font-medium">{log.size_bytes} bytes</span>
                  </span>
                  {log.latency_ms && (
                    <span className="text-slate-500">
                      Latency: <span className="text-cyan-600 font-semibold">{log.latency_ms.toFixed(2)}ms</span>
                    </span>
                  )}
                </div>
                {log.payload && (
                  <pre className="mt-3 bg-white/80 p-3 rounded-lg text-xs text-slate-700 overflow-auto max-h-24 ring-1 ring-slate-200">
                    {JSON.stringify(log.payload, null, 2)}
                  </pre>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
