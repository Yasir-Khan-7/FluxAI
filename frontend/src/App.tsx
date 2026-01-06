import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import { 
  Activity, 
  Server, 
  Play, 
  Settings, 
  Database,
  Wifi,
  WifiOff,
  Plug,
  Zap,
  Menu,
  X
} from 'lucide-react'
import { useState } from 'react'
import Dashboard from './pages/Dashboard'
import Simulators from './pages/Simulators'
import Scenarios from './pages/Scenarios'
import Mappings from './pages/Mappings'
import DataInspector from './pages/DataInspector'
import Connections from './pages/Connections'
import { useWebSocket } from './hooks/useWebSocket'

function App() {
  return (
    <BrowserRouter>
      <AppContent />
    </BrowserRouter>
  )
}

function AppContent() {
  const { isConnected, connectionStatus } = useWebSocket()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  const navItems = [
    { to: '/', icon: Activity, label: 'Dashboard' },
    { to: '/simulators', icon: Server, label: 'Simulators' },
    { to: '/scenarios', icon: Play, label: 'Scenarios' },
    { to: '/mappings', icon: Settings, label: 'Mappings' },
    { to: '/connections', icon: Plug, label: 'Connections' },
    { to: '/inspector', icon: Database, label: 'Inspector' },
  ]

  return (
    <div className="min-h-screen relative">
      {/* Animated Background */}
      <div className="bg-mesh" />
      <div className="bg-grid" />
      <div className="bg-noise" />

      {/* Header */}
      <header className="glass sticky top-0 z-50 border-b border-slate-200/60">
        <div className="max-w-7xl mx-auto px-4 lg:px-8">
          <div className="flex items-center justify-between h-16 lg:h-20">
            {/* Logo */}
            <div className="flex items-center gap-4">
              <div className="relative">
                <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-cyan-500 via-blue-500 to-purple-600 flex items-center justify-center shadow-lg shadow-cyan-500/30 animate-pulse-glow">
                  <Zap className="w-6 h-6 text-white" />
                </div>
                <div className="absolute -inset-1 rounded-2xl bg-gradient-to-br from-cyan-500 via-blue-500 to-purple-600 opacity-20 blur-lg -z-10" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-gradient">IDFS</h1>
                <p className="text-xs text-slate-500 hidden sm:block font-medium">Industrial Data Flow Simulator</p>
              </div>
            </div>

            {/* Desktop Navigation */}
            <nav className="hidden lg:flex items-center">
              <div className="flex items-center gap-1 p-1.5 rounded-2xl bg-slate-100/80 backdrop-blur-sm border border-slate-200/60 shadow-sm">
                {navItems.map((item) => (
                  <NavItem 
                    key={item.to} 
                    to={item.to} 
                    icon={<item.icon size={18} />} 
                    label={item.label} 
                  />
                ))}
              </div>
            </nav>

            {/* Right Side */}
            <div className="flex items-center gap-4">
              {/* Connection Status */}
              <div className={`
                flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold
                transition-all duration-300 shadow-sm
                ${isConnected 
                  ? 'bg-emerald-100 text-emerald-700 ring-1 ring-emerald-200' 
                  : 'bg-red-100 text-red-700 ring-1 ring-red-200'
                }
              `}>
                {isConnected ? (
                  <>
                    <Wifi size={16} />
                    <span className="relative flex h-2 w-2">
                      <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                      <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
                    </span>
                    <span className="hidden sm:inline">Live</span>
                  </>
                ) : (
                  <>
                    <WifiOff size={16} />
                    <span className="hidden sm:inline">{connectionStatus}</span>
                  </>
                )}
              </div>

              {/* Mobile Menu Button */}
              <button 
                onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
                className="lg:hidden p-2 rounded-xl bg-slate-100 hover:bg-slate-200 transition-colors text-slate-600"
              >
                {mobileMenuOpen ? <X size={20} /> : <Menu size={20} />}
              </button>
            </div>
          </div>
        </div>

        {/* Mobile Navigation */}
        {mobileMenuOpen && (
          <div className="lg:hidden border-t border-slate-200 animate-slide-up bg-white/90 backdrop-blur-sm">
            <nav className="p-4 space-y-1">
              {navItems.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={() => setMobileMenuOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium transition-all ${
                      isActive
                        ? 'bg-gradient-to-r from-cyan-100 to-blue-100 text-cyan-700'
                        : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
                    }`
                  }
                >
                  <item.icon size={20} />
                  {item.label}
                </NavLink>
              ))}
            </nav>
          </div>
        )}
      </header>

      {/* Main Content */}
      <main className="relative max-w-7xl mx-auto px-4 lg:px-8 py-8">
        <div className="animate-fade-in">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/simulators" element={<Simulators />} />
            <Route path="/scenarios" element={<Scenarios />} />
            <Route path="/mappings" element={<Mappings />} />
            <Route path="/connections" element={<Connections />} />
            <Route path="/inspector" element={<DataInspector />} />
          </Routes>
        </div>
      </main>

      {/* Footer Glow - Light Theme */}
      <div className="fixed bottom-0 left-1/2 -translate-x-1/2 w-[600px] h-[300px] bg-gradient-to-t from-cyan-200/30 via-transparent to-transparent blur-3xl pointer-events-none" />
    </div>
  )
}

function NavItem({ to, icon, label }: { to: string; icon: React.ReactNode; label: string }) {
  return (
    <NavLink
      to={to}
      className={({ isActive }) =>
        `flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-semibold transition-all duration-300 ${
          isActive
            ? 'bg-white text-cyan-600 shadow-md ring-1 ring-slate-200/60'
            : 'text-slate-500 hover:text-slate-700 hover:bg-white/60'
        }`
      }
    >
      {icon}
      <span>{label}</span>
    </NavLink>
  )
}

export default App
