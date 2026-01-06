import { useState, useEffect } from 'react'
import { 
  Settings, 
  RefreshCw,
  CheckCircle,
  AlertTriangle,
  XCircle,
  Loader2,
  ArrowRight,
  Play,
  Code,
  X,
  Sparkles
} from 'lucide-react'
import { api, Mapping, ValidationResult, ValidationSummary } from '../hooks/useApi'

export default function Mappings() {
  const [mappings, setMappings] = useState<Mapping[]>([])
  const [loading, setLoading] = useState(true)
  const [validating, setValidating] = useState(false)
  const [validationResults, setValidationResults] = useState<ValidationResult[]>([])
  const [validationSummary, setValidationSummary] = useState<ValidationSummary | null>(null)
  const [showTransformTest, setShowTransformTest] = useState(false)

  useEffect(() => {
    loadMappings()
  }, [])

  async function loadMappings() {
    setLoading(true)
    try {
      const res = await api.getMappings()
      if (res.data) setMappings(res.data.mappings)
    } catch (e) {
      console.error('Failed to load mappings:', e)
    } finally {
      setLoading(false)
    }
  }

  async function handleValidate() {
    setValidating(true)
    try {
      const res = await api.validateMappings()
      if (res.data) {
        setValidationResults(res.data.results)
        setValidationSummary(res.data.summary)
      }
    } catch (e) {
      console.error('Failed to validate mappings:', e)
    } finally {
      setValidating(false)
    }
  }

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-blue-100 to-indigo-100 ring-1 ring-blue-200">
            <Settings className="w-6 h-6 text-blue-600" />
          </div>
          <div>
            <h1 className="text-3xl font-bold text-slate-800">Data Mappings</h1>
            <p className="text-slate-500 mt-0.5">Configure data transformations and validations</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowTransformTest(true)}
            className="btn btn-secondary flex items-center gap-2"
          >
            <Code className="w-4 h-4" />
            Test Transform
          </button>
          <button
            onClick={handleValidate}
            disabled={validating}
            className="btn btn-warning flex items-center gap-2"
          >
            {validating ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Play className="w-4 h-4" />
            )}
            Validate All
          </button>
          <button
            onClick={loadMappings}
            className="btn btn-secondary flex items-center gap-2"
            disabled={loading}
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Validation Summary */}
      {validationSummary && (
        <div className="glass rounded-2xl overflow-hidden animate-fade-in">
          <div className="px-6 py-4 border-b border-slate-200/60 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-lg bg-emerald-100">
                <CheckCircle className="w-5 h-5 text-emerald-600" />
              </div>
              <h2 className="font-semibold text-slate-800">Validation Results</h2>
            </div>
            <span className={`badge ${
              validationSummary.validation_rate === 1 
                ? 'badge-success' 
                : validationSummary.validation_rate > 0.8 
                  ? 'badge-warning' 
                  : 'badge-danger'
            }`}>
              {(validationSummary.validation_rate * 100).toFixed(0)}% Valid
            </span>
          </div>
          <div className="p-6">
            <div className="grid grid-cols-4 gap-4">
              <div className="bg-slate-100 rounded-xl p-5 text-center ring-1 ring-slate-200">
                <p className="text-3xl font-bold text-slate-800 font-mono">{validationSummary.total}</p>
                <p className="text-sm text-slate-500 mt-1 font-medium">Total</p>
              </div>
              <div className="bg-emerald-100 rounded-xl p-5 text-center ring-1 ring-emerald-200">
                <p className="text-3xl font-bold text-emerald-700 font-mono">{validationSummary.valid}</p>
                <p className="text-sm text-emerald-600 mt-1 font-medium">Valid</p>
              </div>
              <div className="bg-red-100 rounded-xl p-5 text-center ring-1 ring-red-200">
                <p className="text-3xl font-bold text-red-700 font-mono">{validationSummary.invalid}</p>
                <p className="text-sm text-red-600 mt-1 font-medium">Invalid</p>
              </div>
              <div className="bg-amber-100 rounded-xl p-5 text-center ring-1 ring-amber-200">
                <p className="text-3xl font-bold text-amber-700 font-mono">{validationSummary.with_warnings}</p>
                <p className="text-sm text-amber-600 mt-1 font-medium">Warnings</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Mappings List */}
      <div className="glass rounded-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200/60 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-purple-100">
              <Sparkles className="w-5 h-5 text-purple-600" />
            </div>
            <div>
              <h2 className="font-semibold text-slate-800">Configured Mappings</h2>
              <p className="text-xs text-slate-500">{mappings.length} mappings loaded</p>
            </div>
          </div>
        </div>
        <div className="p-0">
          {loading ? (
            <div className="flex items-center justify-center py-16">
              <Loader2 className="w-8 h-8 animate-spin text-cyan-600" />
            </div>
          ) : mappings.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="table">
                <thead>
                  <tr>
                    <th>Source</th>
                    <th className="text-center w-12"></th>
                    <th>Target</th>
                    <th>Transform</th>
                    <th className="text-center">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {mappings.map((mapping, i) => {
                    const validation = validationResults.find(
                      r => r.mapping_id === mapping.id
                    )
                    
                    return (
                      <tr
                        key={mapping.id}
                        className="animate-fade-in"
                        style={{ animationDelay: `${i * 30}ms` }}
                      >
                        <td>
                          <div className="font-mono text-sm">
                            <span className="text-slate-500">{mapping.source.simulator}</span>
                            <span className="text-slate-400">.</span>
                            <span className="text-slate-800 font-semibold">{mapping.source.tag}</span>
                          </div>
                        </td>
                        <td className="text-center">
                          <ArrowRight className="w-4 h-4 text-cyan-600 mx-auto" />
                        </td>
                        <td>
                          <div className="space-y-1">
                            <div className="font-mono text-sm">
                              <span className="text-slate-500">server:</span>
                              <span className="text-slate-800 ml-1">{mapping.target.server_field}</span>
                            </div>
                            <div className="font-mono text-sm">
                              <span className="text-slate-500">client:</span>
                              <span className="text-slate-800 ml-1">{mapping.target.client_field}</span>
                            </div>
                          </div>
                        </td>
                        <td>
                          {mapping.transform ? (
                            <code className="text-xs bg-cyan-100 text-cyan-700 px-2.5 py-1 rounded-lg ring-1 ring-cyan-200">
                              {mapping.transform}
                            </code>
                          ) : (
                            <span className="text-slate-400">-</span>
                          )}
                        </td>
                        <td className="text-center">
                          {validation ? (
                            <ValidationBadge result={validation} />
                          ) : (
                            <span className={`badge ${mapping.enabled ? 'badge-info' : 'badge-danger'}`}>
                              {mapping.enabled ? 'Enabled' : 'Disabled'}
                            </span>
                          )}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="text-center py-16">
              <div className="w-16 h-16 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto mb-4">
                <Settings className="w-8 h-8 text-slate-400" />
              </div>
              <p className="text-slate-600 font-medium">No mappings configured</p>
              <p className="text-slate-500 text-sm mt-1">Upload a mapping YAML file to get started</p>
            </div>
          )}
        </div>
      </div>

      {/* Validation Details */}
      {validationResults.length > 0 && validationResults.some(r => !r.is_valid || r.warnings.length > 0) && (
        <div className="glass rounded-2xl overflow-hidden animate-fade-in">
          <div className="px-6 py-4 border-b border-slate-200/60 flex items-center gap-3">
            <div className="p-2 rounded-lg bg-amber-100">
              <AlertTriangle className="w-5 h-5 text-amber-600" />
            </div>
            <h2 className="font-semibold text-slate-800">Validation Details</h2>
          </div>
          <div className="max-h-96 overflow-auto divide-y divide-slate-200/60">
            {validationResults.filter(r => !r.is_valid || r.warnings.length > 0).map((result, i) => (
              <div key={i} className="p-5">
                <div className="flex items-start justify-between">
                  <div>
                    <span className="font-mono text-slate-800 font-bold">{result.source_tag}</span>
                    <div className="flex items-center gap-4 mt-2 text-sm">
                      <span className="text-slate-500">
                        Source: <span className="text-slate-800 font-mono">{result.source_value ?? 'null'}</span>
                      </span>
                      <ArrowRight className="w-3 h-3 text-slate-400" />
                      <span className="text-slate-500">
                        Transformed: <span className="text-cyan-600 font-mono font-semibold">{result.transformed_value ?? 'null'}</span>
                      </span>
                    </div>
                  </div>
                  <ValidationBadge result={result} />
                </div>
                {result.errors.length > 0 && (
                  <div className="mt-3 space-y-1.5">
                    {result.errors.map((error, j) => (
                      <div key={j} className="text-sm text-red-600 flex items-start gap-2">
                        <XCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
                        {error}
                      </div>
                    ))}
                  </div>
                )}
                {result.warnings.length > 0 && (
                  <div className="mt-3 space-y-1.5">
                    {result.warnings.map((warning, j) => (
                      <div key={j} className="text-sm text-amber-600 flex items-start gap-2">
                        <AlertTriangle className="w-4 h-4 flex-shrink-0 mt-0.5" />
                        {warning}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Transform Test Modal */}
      {showTransformTest && (
        <TransformTestModal onClose={() => setShowTransformTest(false)} />
      )}
    </div>
  )
}

function ValidationBadge({ result }: { result: ValidationResult }) {
  if (!result.is_valid) {
    return (
      <span className="badge badge-danger flex items-center gap-1.5">
        <XCircle className="w-3 h-3" />
        Invalid
      </span>
    )
  }
  
  if (result.warnings.length > 0) {
    return (
      <span className="badge badge-warning flex items-center gap-1.5">
        <AlertTriangle className="w-3 h-3" />
        Warning
      </span>
    )
  }
  
  return (
    <span className="badge badge-success flex items-center gap-1.5">
      <CheckCircle className="w-3 h-3" />
      Valid
    </span>
  )
}

function TransformTestModal({ onClose }: { onClose: () => void }) {
  const [value, setValue] = useState('100')
  const [transform, setTransform] = useState('value * 0.95')
  const [result, setResult] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  async function handleTest() {
    setLoading(true)
    setError(null)
    try {
      const res = await api.testTransform(parseFloat(value), transform)
      if (res.data) {
        setResult(res.data.output)
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Test failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div 
      className="modal-backdrop animate-fade-in"
      onClick={onClose}
    >
      <div
        className="modal max-w-md animate-scale-in"
        onClick={e => e.stopPropagation()}
      >
        <div className="modal-header">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-cyan-100">
              <Code className="w-5 h-5 text-cyan-600" />
            </div>
            <h2 className="text-xl font-bold text-slate-800">Test Transform</h2>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600 transition-colors">
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="modal-body space-y-5">
          <div>
            <label className="block text-sm font-semibold text-slate-600 mb-2">Input Value</label>
            <input
              type="number"
              value={value}
              onChange={e => setValue(e.target.value)}
              className="input font-mono"
            />
          </div>

          <div>
            <label className="block text-sm font-semibold text-slate-600 mb-2">Transform Expression</label>
            <input
              type="text"
              value={transform}
              onChange={e => setTransform(e.target.value)}
              placeholder="e.g., value * 0.95"
              className="input font-mono"
            />
            <p className="text-xs text-slate-500 mt-2">
              Use "value" to reference the input. Available: +, -, *, /, round(), abs(), min(), max()
            </p>
          </div>

          <button
            onClick={handleTest}
            disabled={loading}
            className="btn btn-success w-full flex items-center justify-center gap-2"
          >
            {loading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Play className="w-4 h-4" />
            )}
            Test Transform
          </button>

          {result !== null && (
            <div className="p-5 bg-slate-100 rounded-xl ring-1 ring-slate-200">
              <div className="flex items-center justify-between">
                <span className="text-slate-500 font-medium">Result:</span>
                <span className="text-3xl font-mono text-cyan-600 font-bold">{result}</span>
              </div>
              <div className="text-xs text-slate-500 mt-3 font-mono bg-white p-2 rounded ring-1 ring-slate-200">
                {value} → {transform} → {result}
              </div>
            </div>
          )}

          {error && (
            <div className="p-4 bg-red-100 ring-1 ring-red-200 rounded-xl text-sm text-red-700 flex items-start gap-2">
              <XCircle className="w-5 h-5 flex-shrink-0" />
              {error}
            </div>
          )}
        </div>
        <div className="modal-footer">
          <button onClick={onClose} className="btn btn-ghost">
            Close
          </button>
        </div>
      </div>
    </div>
  )
}
