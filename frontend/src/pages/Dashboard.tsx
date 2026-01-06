import { useState, useEffect } from 'react'
import { 
  Activity, 
  Server, 
  Play, 
  Pause,
  Square,
  AlertTriangle,
  CheckCircle,
  Clock,
  Zap,
  TrendingUp,
  ArrowUpRight,
  ArrowDownRight,
  Sparkles
} from 'lucide-react'
import { LineChart, Line, XAxis, YAxis, ResponsiveContainer, Tooltip, Area, AreaChart } from 'recharts'
import { useWebSocket } from '../hooks/useWebSocket'
import { api, Simulator, HealthStatus } from '../hooks/useApi'

export default function Dashboard() {
  const { isConnected, dataPoints, latestData, engineState } = useWebSocket()
  const [simulators, setSimulators] = useState<Simulator[]>([])
  const [health, setHealth] = useState<HealthStatus | null>(null)
  const [chartData, setChartData] = useState<{ time: string; value: number }[]>([])

  useEffect(() => {
    loadData()
    const interval = setInterval(loadData, 5000)
    return () => clearInterval(interval)
  }, [])

  useEffect(() => {
    if (latestData.length > 0) {
      const numericData = latestData
        .filter(dp => typeof dp.value === 'number')
        .slice(0, 20)
        .reverse()
        .map(dp => ({
          time: new Date(dp.timestamp).toLocaleTimeString(),
          value: dp.value as number
        }))
      setChartData(numericData)
    }
  }, [latestData])

  async function loadData() {
    try {
      const [simRes, healthRes] = await Promise.all([
        api.getSimulators(),
        api.getHealth()
      ])
      if (simRes.data) setSimulators(simRes.data.simulators)
      if (healthRes.data) setHealth(healthRes.data)
    } catch (e) {
      console.error('Failed to load data:', e)
    }
  }

  const runningSimulators = simulators.filter(s => s.status === 'running').length
  const totalTags = simulators.reduce((acc, s) => acc + s.tags_count, 0)

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-gradient-to-br from-cyan-100 to-blue-100 ring-1 ring-cyan-200">
              <Sparkles className="w-6 h-6 text-cyan-600" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-slate-800">Dashboard</h1>
              <p className="text-slate-500 mt-0.5">Real-time system overview and metrics</p>
            </div>
          </div>
        </div>
        <div className="flex items-center gap-3">
          {engineState?.status === 'running' ? (
            <div className="flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-100 ring-1 ring-emerald-200 shadow-sm">
              <span className="relative flex h-2.5 w-2.5">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500"></span>
              </span>
              <span className="text-sm font-semibold text-emerald-700">Scenario Running</span>
            </div>
          ) : (
            <div className="flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-100 ring-1 ring-slate-200 shadow-sm">
              <span className="w-2.5 h-2.5 rounded-full bg-slate-400"></span>
              <span className="text-sm font-semibold text-slate-600">Idle</span>
            </div>
          )}
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 stagger-children">
        <StatCard
          title="Simulators"
          value={`${runningSimulators}/${simulators.length}`}
          subtitle="Active / Total"
          icon={<Server className="w-5 h-5" />}
          trend={runningSimulators > 0 ? 'up' : 'neutral'}
          color="cyan"
        />
        <StatCard
          title="Data Points"
          value={dataPoints.size.toString()}
          subtitle="Live streaming"
          icon={<Activity className="w-5 h-5" />}
          trend={dataPoints.size > 0 ? 'up' : 'neutral'}
          color="purple"
        />
        <StatCard
          title="Total Tags"
          value={totalTags.toString()}
          subtitle="Configured"
          icon={<Zap className="w-5 h-5" />}
          trend="neutral"
          color="amber"
        />
        <StatCard
          title="Engine"
          value={engineState?.status || 'idle'}
          subtitle={engineState?.scenario || 'No scenario'}
          icon={<Play className="w-5 h-5" />}
          trend={engineState?.status === 'running' ? 'up' : 'neutral'}
          color="emerald"
        />
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Live Chart */}
        <div className="lg:col-span-2 glass rounded-2xl overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-200/60 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-lg bg-cyan-100">
                <TrendingUp className="w-5 h-5 text-cyan-600" />
              </div>
              <div>
                <h2 className="text-lg font-semibold text-slate-800">Live Data Stream</h2>
                <p className="text-xs text-slate-500">Real-time value monitoring</p>
              </div>
            </div>
            {chartData.length > 0 && (
              <div className="live-indicator">
                <span>Live</span>
              </div>
            )}
          </div>
          <div className="p-6 h-72">
            {chartData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData}>
                  <defs>
                    <linearGradient id="colorValue" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#0891b2" stopOpacity={0.3}/>
                      <stop offset="95%" stopColor="#0891b2" stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <XAxis 
                    dataKey="time" 
                    stroke="#94a3b8" 
                    fontSize={11}
                    tickLine={false}
                    axisLine={false}
                  />
                  <YAxis 
                    stroke="#94a3b8" 
                    fontSize={11}
                    tickLine={false}
                    axisLine={false}
                    width={40}
                  />
                  <Tooltip 
                    contentStyle={{ 
                      backgroundColor: 'rgba(255, 255, 255, 0.95)', 
                      border: '1px solid rgba(0, 0, 0, 0.1)',
                      borderRadius: '12px',
                      backdropFilter: 'blur(10px)',
                      boxShadow: '0 10px 40px rgba(0, 0, 0, 0.1)'
                    }}
                    labelStyle={{ color: '#64748b', marginBottom: '4px' }}
                    itemStyle={{ color: '#0891b2' }}
                  />
                  <Area 
                    type="monotone" 
                    dataKey="value" 
                    stroke="#0891b2" 
                    strokeWidth={2}
                    fill="url(#colorValue)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center">
                <div className="text-center">
                  <div className="w-16 h-16 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto mb-4">
                    <Activity className="w-8 h-8 text-slate-400" />
                  </div>
                  <p className="text-slate-600 font-medium">No data yet</p>
                  <p className="text-slate-500 text-sm mt-1">Start a simulator to see live data</p>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Engine State */}
        <div className="glass rounded-2xl overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-200/60 flex items-center gap-3">
            <div className="p-2 rounded-lg bg-purple-100">
              <Clock className="w-5 h-5 text-purple-600" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-slate-800">Scenario Engine</h2>
              <p className="text-xs text-slate-500">Execution status</p>
            </div>
          </div>
          <div className="p-6 space-y-5">
            {engineState ? (
              <>
                <div className="flex items-center justify-between">
                  <span className="text-slate-500 text-sm font-medium">Status</span>
                  <StatusBadge status={engineState.status} />
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-500 text-sm font-medium">Scenario</span>
                  <span className="text-slate-800 font-mono text-sm bg-slate-100 px-3 py-1 rounded-lg">
                    {engineState.scenario || '-'}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-500 text-sm font-medium">Progress</span>
                  <span className="text-slate-800 font-mono text-sm font-semibold">
                    {engineState.current_step}/{engineState.total_steps}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-500 text-sm font-medium">Elapsed</span>
                  <span className="text-slate-800 font-mono text-sm font-semibold">
                    {engineState.elapsed_time.toFixed(1)}s
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-500 text-sm font-medium">Time Scale</span>
                  <span className="text-slate-800 font-mono text-sm font-semibold">
                    {engineState.time_scale}x
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-500 text-sm font-medium">Patterns</span>
                  <span className="text-slate-800 font-mono text-sm font-semibold">
                    {engineState.active_patterns}
                  </span>
                </div>

                {/* Progress bar */}
                {engineState.total_steps > 0 && (
                  <div className="pt-2">
                    <div className="flex items-center justify-between text-xs text-slate-500 mb-2">
                      <span>Progress</span>
                      <span>{Math.round((engineState.current_step / engineState.total_steps) * 100)}%</span>
                    </div>
                    <div className="h-2 bg-slate-200 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-cyan-500 to-purple-500 transition-all duration-500"
                        style={{ width: `${(engineState.current_step / engineState.total_steps) * 100}%` }}
                      />
                    </div>
                  </div>
                )}
              </>
            ) : (
              <div className="text-center py-8">
                <div className="w-16 h-16 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto mb-4">
                  <Clock className="w-8 h-8 text-slate-400" />
                </div>
                <p className="text-slate-600 font-medium">No engine data</p>
                <p className="text-slate-500 text-sm mt-1">Start a scenario to see status</p>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Recent Data Points */}
      <div className="glass rounded-2xl overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200/60 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-emerald-100">
              <Activity className="w-5 h-5 text-emerald-600" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-slate-800">Recent Data Points</h2>
              <p className="text-xs text-slate-500">Latest values from all sources</p>
            </div>
          </div>
          <span className="badge badge-primary">
            {latestData.length} updates
          </span>
        </div>
        <div className="p-6">
          {latestData.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="table">
                <thead>
                  <tr>
                    <th>Source</th>
                    <th>Tag</th>
                    <th className="text-right">Value</th>
                    <th className="text-center">Quality</th>
                    <th className="text-right">Time</th>
                  </tr>
                </thead>
                <tbody>
                  {latestData.slice(0, 10).map((dp, i) => (
                    <tr
                      key={`${dp.source}-${dp.tag}-${dp.timestamp}`}
                      className="animate-fade-in"
                      style={{ animationDelay: `${i * 50}ms` }}
                    >
                      <td className="text-slate-600 font-mono text-sm">
                        {dp.source}
                      </td>
                      <td className="text-slate-800 font-mono text-sm font-semibold">
                        {dp.tag}
                      </td>
                      <td className="text-right font-mono text-cyan-600 font-semibold">
                        {typeof dp.value === 'number' 
                          ? dp.value.toFixed(2) 
                          : String(dp.value)}
                      </td>
                      <td className="text-center">
                        <QualityBadge quality={dp.quality} />
                      </td>
                      <td className="text-right text-slate-500 font-mono text-xs">
                        {new Date(dp.timestamp).toLocaleTimeString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="text-center py-12">
              <div className="w-16 h-16 rounded-2xl bg-slate-100 flex items-center justify-center mx-auto mb-4">
                <Activity className="w-8 h-8 text-slate-400" />
              </div>
              <p className="text-slate-600 font-medium">No data points yet</p>
              <p className="text-slate-500 text-sm mt-1">Data will appear here when simulators are running</p>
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
  subtitle, 
  icon, 
  trend,
  color 
}: { 
  title: string
  value: string
  subtitle: string
  icon: React.ReactNode
  trend: 'up' | 'down' | 'neutral'
  color: 'cyan' | 'purple' | 'amber' | 'emerald'
}) {
  const colorClasses = {
    cyan: {
      icon: 'bg-cyan-100 text-cyan-600',
      glow: 'shadow-cyan-200',
      ring: 'ring-cyan-200',
    },
    purple: {
      icon: 'bg-purple-100 text-purple-600',
      glow: 'shadow-purple-200',
      ring: 'ring-purple-200',
    },
    amber: {
      icon: 'bg-amber-100 text-amber-600',
      glow: 'shadow-amber-200',
      ring: 'ring-amber-200',
    },
    emerald: {
      icon: 'bg-emerald-100 text-emerald-600',
      glow: 'shadow-emerald-200',
      ring: 'ring-emerald-200',
    },
  }

  const classes = colorClasses[color]

  return (
    <div className={`glass rounded-2xl p-5 hover:ring-1 ${classes.ring} transition-all duration-300 group`}>
      <div className="flex items-start justify-between">
        <div className={`p-2.5 rounded-xl ${classes.icon}`}>
          {icon}
        </div>
        {trend !== 'neutral' && (
          <div className={`flex items-center gap-1 text-xs font-semibold ${
            trend === 'up' ? 'text-emerald-600' : 'text-red-600'
          }`}>
            {trend === 'up' ? <ArrowUpRight size={14} /> : <ArrowDownRight size={14} />}
          </div>
        )}
      </div>
      <div className="mt-4">
        <p className="text-3xl font-bold text-slate-800 font-mono">{value}</p>
        <p className="text-slate-600 text-sm mt-1 font-medium">{title}</p>
        <p className="text-slate-500 text-xs mt-0.5">{subtitle}</p>
      </div>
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
    <span className={`badge ${config.className}`}>
      {config.icon}
      {status}
    </span>
  )
}

function QualityBadge({ quality }: { quality: string }) {
  const qualityConfig: Record<string, string> = {
    Good: 'badge-success',
    Bad: 'badge-danger',
    Uncertain: 'badge-warning',
    NotAvailable: 'badge-info',
  }

  return (
    <span className={`badge ${qualityConfig[quality] || 'badge-info'}`}>
      {quality}
    </span>
  )
}
