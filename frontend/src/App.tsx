import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import { OverviewPage } from './pages/OverviewPage'
import { AQIPage } from './pages/AQIPage'
import { HCHOPage } from './pages/HCHOPage'
import { AttributionPage } from './pages/AttributionPage'
import { TransportPage } from './pages/TransportPage'
import { ModelsPage } from './pages/ModelsPage'
import { DataStatusPage } from './pages/DataStatusPage'
import { useDatasetStatus } from './hooks/useData'

const NAV_ITEMS = [
  { path: '/', label: 'Overview', icon: '🌍' },
  { path: '/aqi', label: 'AQI Analysis', icon: '📊' },
  { path: '/hcho', label: 'HCHO Hotspots', icon: '🔥' },
  { path: '/attribution', label: 'Source Attribution', icon: '🔍' },
  { path: '/transport', label: 'Transport', icon: '💨' },
  { path: '/models', label: 'Models', icon: '🤖' },
  { path: '/data', label: 'Data Status', icon: '📡' },
]

function Navbar() {
  const { data: status } = useDatasetStatus()
  const isDemo = status?.demo_mode ?? true

  return (
    <nav className="bg-gray-900/95 backdrop-blur-sm border-b border-gray-800 sticky top-0 z-50">
      <div className="flex items-center gap-4 px-4 py-3">
        {/* Logo */}
        <div className="flex items-center gap-2 mr-4">
          <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-cyan-400 rounded-lg flex items-center justify-center text-sm font-bold">
            AQ
          </div>
          <div className="hidden md:block">
            <div className="text-sm font-bold text-white leading-none">AQI & HCHO Platform</div>
            <div className="text-xs text-gray-400 leading-none">India Air Quality Investigation</div>
          </div>
        </div>

        {/* Nav links */}
        <div className="flex items-center gap-1 flex-1 overflow-x-auto">
          {NAV_ITEMS.map(item => (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === '/'}
              className={({ isActive }) =>
                `flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium whitespace-nowrap transition-colors ${
                  isActive
                    ? 'bg-blue-600/20 text-blue-400 border border-blue-600/30'
                    : 'text-gray-400 hover:text-gray-200 hover:bg-gray-800'
                }`
              }
            >
              <span>{item.icon}</span>
              <span className="hidden lg:inline">{item.label}</span>
            </NavLink>
          ))}
        </div>

        {/* Demo badge */}
        {isDemo && (
          <span className="badge-demo shrink-0">DEMO DATA</span>
        )}
      </div>
    </nav>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-950 flex flex-col">
        <Navbar />
        <main className="flex-1 overflow-hidden">
          <Routes>
            <Route path="/" element={<OverviewPage />} />
            <Route path="/aqi" element={<AQIPage />} />
            <Route path="/hcho" element={<HCHOPage />} />
            <Route path="/attribution" element={<AttributionPage />} />
            <Route path="/transport" element={<TransportPage />} />
            <Route path="/models" element={<ModelsPage />} />
            <Route path="/data" element={<DataStatusPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}
