import { useState, useMemo } from 'react'
import { 
  Database, 
  Search,
  Filter,
  Download,
  RefreshCw,
  Clock,
  Zap,
  Server,
  Activity,
  ChevronDown
} from 'lucide-react'
import { useWebSocket, DataPoint } from '../hooks/useWebSocket'

export default function DataInspector() {
  const { dataPoints, latestData, isConnected, requestCurrentValues } = useWebSocket()
  const [searchTerm, setSearchTerm] = useState('')
  const [qualityFilter, setQualityFilter] = useState<string>('all')
  const [sourceFilter, setSourceFilter] = useState<string>('all')
  const [showExportMenu, setShowExportMenu] = useState(false)

  // Get unique sources
  const sources = useMemo(() => {
    const sourceSet = new Set<string>()
    dataPoints.forEach(dp => sourceSet.add(dp.source))
    return Array.from(sourceSet)
  }, [dataPoints])

  // Filter data points
  const filteredData = useMemo(() => {
    return Array.from(dataPoints.values()).filter(dp => {
      const matchesSearch = searchTerm === '' || 
        dp.tag.toLowerCase().includes(searchTerm.toLowerCase()) ||
        dp.source.toLowerCase().includes(searchTerm.toLowerCase())
      
      const matchesQuality = qualityFilter === 'all' || dp.quality === qualityFilter
      const matchesSource = sourceFilter === 'all' || dp.source === sourceFilter
      
      return matchesSearch && matchesQuality && matchesSource
    })
  }, [dataPoints, searchTerm, qualityFilter, sourceFilter])

  // Export data
  function handleExport(format: 'json' | 'csv') {
    const data = Array.from(dataPoints.values())
    
    if (format === 'json') {
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
      downloadBlob(blob, 'data-export.json')
    } else {
      const headers = ['source', 'tag', 'value', 'quality', 'timestamp']
      const rows = data.map(dp => [
        dp.source,
        dp.tag,
        String(dp.value),
        dp.quality,
        dp.timestamp
      ])
      const csv = [headers.join(','), ...rows.map(r => r.join(','))].join('\n')
      const blob = new Blob([csv], { type: 'text/csv' })
      downloadBlob(blob, 'data-export.csv')
    }
    setShowExportMenu(false)
  }

  function downloadBlob(blob: Blob, filename: string) {
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-pink-100 to-rose-100 ring-1 ring-pink-200">
            <Database className="w-6 h-6 text-pink-600" />
          </div>
          <div>
            <h1 className="text-3xl font-bold text-slate-800">Data Inspector</h1>
            <p className="text-slate-500 mt-0.5">Real-time view of all data points</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={requestCurrentValues}
            className="btn btn-secondary flex items-center gap-2"
          >
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
          <div className="relative">
            <button 
              onClick={() => setShowExportMenu(!showExportMenu)}
              className="btn btn-primary flex items-center gap-2"
            >
              <Download className="w-4 h-4" />
              Export
              <ChevronDown className="w-4 h-4" />
            </button>
            {showExportMenu && (
              <div className="absolute right-0 mt-2 w-40 glass rounded-xl shadow-xl z-10 overflow-hidden animate-fade-in">
                <button
                  onClick={() => handleExport('json')}
                  className="w-full px-4 py-3 text-left text-sm text-slate-700 hover:bg-slate-100 transition-colors"
                >
                  Export JSON
                </button>
                <button
                  onClick={() => handleExport('csv')}
                  className="w-full px-4 py-3 text-left text-sm text-slate-700 hover:bg-slate-100 transition-colors"
                >
                  Export CSV
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 stagger-children">
        <StatCard
          title="Total Data Points"
          value={dataPoints.size}
          icon={<Database className="w-5 h-5" />}
          color="cyan"
        />
        <StatCard
          title="Sources"
          value={sources.length}
          icon={<Server className="w-5 h-5" />}
          color="purple"
        />
        <StatCard
          title="Recent Updates"
          value={latestData.length}
          icon={<Clock className="w-5 h-5" />}
          color="amber"
        />
        <StatCard
          title="Connection"
          value={isConnected ? 'Live' : 'Offline'}
          icon={<Zap className="w-5 h-5" />}
          color={isConnected ? 'emerald' : 'red'}
          highlight={isConnected}
        />
      </div>

      {/* Filters */}
      <div className="glass rounded-2xl p-5">
        <div className="flex flex-wrap items-center gap-4">
          {/* Search */}
          <div className="flex-1 min-w-[200px]">
            <div className="relative">
              <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
              <input
                type="text"
                value={searchTerm}
                onChange={e => setSearchTerm(e.target.value)}
                placeholder="Search tags or sources..."
                className="input pl-11"
              />
            </div>
          </div>

          {/* Quality Filter */}
          <div className="flex items-center gap-2">
            <Filter className="w-4 h-4 text-slate-400" />
            <select
              value={qualityFilter}
              onChange={e => setQualityFilter(e.target.value)}
              className="input w-auto py-2"
            >
              <option value="all">All Quality</option>
              <option value="Good">Good</option>
              <option value="Bad">Bad</option>
              <option value="Uncertain">Uncertain</option>
              <option value="NotAvailable">Not Available</option>
            </select>
          </div>

          {/* Source Filter */}
          <div>
            <select
              value={sourceFilter}
              onChange={e => setSourceFilter(e.target.value)}
              className="input w-auto py-2"
            >
              <option value="all">All Sources</option>
              {sources.map(source => (
                <option key={source} value={source}>{source}</option>
              ))}
            </select>
          </div>

          {/* Results count */}
          <div className="text-sm text-slate-500 bg-slate-100 px-4 py-2 rounded-lg ring-1 ring-slate-200">
            <span className="text-slate-800 font-bold">{filteredData.length}</span> of {dataPoints.size} points
          </div>
        </div>
      </div>

      {/* Data Table */}
      <div className="glass rounded-2xl overflow-hidden">
        {filteredData.length > 0 ? (
          <div className="overflow-x-auto max-h-[500px] overflow-y-auto">
            <table className="table">
              <thead className="sticky top-0 bg-white/95 backdrop-blur-sm">
                <tr>
                  <th>Source</th>
                  <th>Tag</th>
                  <th className="text-right">Value</th>
                  <th className="text-center">Quality</th>
                  <th className="text-right">Timestamp</th>
                </tr>
              </thead>
              <tbody>
                {filteredData.map((dp, i) => (
                  <DataRow key={`${dp.source}.${dp.tag}`} dataPoint={dp} index={i} />
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="text-center py-16">
            <div className="w-16 h-16 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto mb-4">
              <Database className="w-8 h-8 text-slate-400" />
            </div>
            <p className="text-slate-600 font-medium">No data points match your filters</p>
            <p className="text-slate-500 text-sm mt-1">Try adjusting your search criteria</p>
          </div>
        )}
      </div>

      {/* Recent Activity */}
      <div className="glass rounded-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200/60 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-cyan-100">
              <Activity className="w-5 h-5 text-cyan-600" />
            </div>
            <div>
              <h2 className="font-semibold text-slate-800">Recent Activity</h2>
              <p className="text-xs text-slate-500">Last {Math.min(latestData.length, 50)} updates</p>
            </div>
          </div>
          {latestData.length > 0 && (
            <div className="live-indicator">
              <span>Live</span>
            </div>
          )}
        </div>
        <div className="max-h-64 overflow-auto">
          {latestData.length > 0 ? (
            <div className="divide-y divide-slate-200/60">
              {latestData.slice(0, 50).map((dp, i) => (
                <div
                  key={`${dp.source}-${dp.tag}-${dp.timestamp}-${i}`}
                  className="flex items-center justify-between px-6 py-3 hover:bg-slate-50 transition-colors animate-fade-in"
                  style={{ animationDelay: `${i * 20}ms` }}
                >
                  <div className="flex items-center gap-4">
                    <span className="text-slate-400 text-xs font-mono w-20">
                      {new Date(dp.timestamp).toLocaleTimeString()}
                    </span>
                    <span className="text-slate-500">{dp.source}</span>
                    <span className="text-slate-800 font-mono font-semibold">{dp.tag}</span>
                  </div>
                  <div className="flex items-center gap-4">
                    <span className="font-mono text-cyan-600 font-bold">
                      {typeof dp.value === 'number' ? dp.value.toFixed(2) : String(dp.value)}
                    </span>
                    <QualityDot quality={dp.quality} />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-12">
              <p className="text-slate-500">No recent activity</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

function StatCard({ 
  title, 
  value, 
  icon,
  color,
  highlight = false
}: { 
  title: string
  value: number | string
  icon: React.ReactNode
  color: 'cyan' | 'purple' | 'amber' | 'emerald' | 'red'
  highlight?: boolean
}) {
  const colorClasses = {
    cyan: { icon: 'bg-cyan-100 text-cyan-600', ring: 'ring-cyan-200' },
    purple: { icon: 'bg-purple-100 text-purple-600', ring: 'ring-purple-200' },
    amber: { icon: 'bg-amber-100 text-amber-600', ring: 'ring-amber-200' },
    emerald: { icon: 'bg-emerald-100 text-emerald-600', ring: 'ring-emerald-200' },
    red: { icon: 'bg-red-100 text-red-600', ring: 'ring-red-200' },
  }

  const classes = colorClasses[color]

  return (
    <div className={`glass rounded-2xl p-5 hover:ring-1 ${classes.ring} transition-all duration-300`}>
      <div className="flex items-center justify-between">
        <div>
          <p className="text-slate-500 text-sm font-medium">{title}</p>
          <p className={`text-3xl font-bold mt-2 font-mono ${
            highlight ? 'text-emerald-600' : 'text-slate-800'
          }`}>
            {value}
          </p>
        </div>
        <div className={`p-3 rounded-xl ${classes.icon}`}>
          {icon}
        </div>
      </div>
    </div>
  )
}

function DataRow({ dataPoint, index }: { dataPoint: DataPoint; index: number }) {
  return (
    <tr
      className="animate-fade-in"
      style={{ animationDelay: `${index * 10}ms` }}
    >
      <td className="text-slate-500 font-mono text-sm">
        {dataPoint.source}
      </td>
      <td className="text-slate-800 font-mono font-semibold">
        {dataPoint.tag}
      </td>
      <td className="text-right font-mono text-cyan-600 font-bold">
        {typeof dataPoint.value === 'number' 
          ? dataPoint.value.toFixed(3) 
          : String(dataPoint.value)}
      </td>
      <td className="text-center">
        <QualityBadge quality={dataPoint.quality} />
      </td>
      <td className="text-right text-slate-500 font-mono text-xs">
        {new Date(dataPoint.timestamp).toLocaleString()}
      </td>
    </tr>
  )
}

function QualityBadge({ quality }: { quality: string }) {
  const config: Record<string, string> = {
    Good: 'badge-success',
    Bad: 'badge-danger',
    Uncertain: 'badge-warning',
    NotAvailable: 'badge-info',
  }

  return (
    <span className={`badge ${config[quality] || 'badge-info'}`}>
      {quality}
    </span>
  )
}

function QualityDot({ quality }: { quality: string }) {
  const colors: Record<string, string> = {
    Good: 'bg-emerald-500',
    Bad: 'bg-red-500',
    Uncertain: 'bg-amber-500',
    NotAvailable: 'bg-slate-400',
  }

  return (
    <span 
      className={`w-2.5 h-2.5 rounded-full ${colors[quality] || colors.NotAvailable}`}
      title={quality}
    />
  )
}
