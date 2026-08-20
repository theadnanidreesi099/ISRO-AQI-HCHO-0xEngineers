'use client'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { useDatasetStatus } from '@/lib/hooks'
import {
  Globe, BarChart2, Wind, Flame, Search,
  Cpu, ClipboardList, Satellite, Activity,
} from 'lucide-react'
import { Badge } from '@/components/ui/badge'

const NAV_ITEMS = [
  { path: '/',            label: 'Overview',        Icon: Globe,         desc: 'National summary' },
  { path: '/aqi',         label: 'AQI Analysis',    Icon: BarChart2,     desc: 'PM2.5 spatial map' },
  { path: '/hcho',        label: 'HCHO Hotspots',   Icon: Activity,      desc: 'Formaldehyde clusters' },
  { path: '/biomass',     label: 'Biomass Burning', Icon: Flame,         desc: 'Fire impact analysis' },
  { path: '/attribution', label: 'Attribution',     Icon: Search,        desc: 'Source identification' },
  { path: '/transport',   label: 'Transport',       Icon: Wind,          desc: 'Wind trajectory' },
  { path: '/models',      label: 'AI Models',       Icon: Cpu,           desc: 'ML performance' },
  { path: '/policy',      label: 'NCAP Policy',     Icon: ClipboardList, desc: 'Policy dashboard' },
  { path: '/data',        label: 'Data Status',     Icon: Satellite,     desc: 'Source health' },
]

export function Sidebar() {
  const pathname = usePathname()
  const { data: status } = useDatasetStatus()
  const isDemo = status?.demo_mode ?? true
  const healthyCount = status?.sources.filter(s => ['ok', 'demo'].includes(s.status)).length ?? 0
  const totalCount = status?.sources.length ?? 0

  return (
    <aside className="glass-panel w-72 shrink-0 flex flex-col h-[calc(100vh-32px)] my-4 ml-4 rounded-[2rem] overflow-hidden sticky top-4">
      {/* Logo Area */}
      <div className="p-6 pb-4">
        <div className="flex items-center gap-3 mb-3">
          <div className="w-10 h-10 rounded-2xl flex items-center justify-center text-sm font-bold shadow-[0_4px_20px_rgba(6,182,212,0.4)]"
            style={{ background: 'linear-gradient(135deg, #3b82f6, #06b6d4)' }}>
            AQ
          </div>
          <div className="flex-1">
            <div className="text-base font-bold text-white tracking-tight">ISRO AQI</div>
            <div className="text-xs text-white/50 tracking-wide font-medium">HCHO Platform</div>
          </div>
        </div>
        
        <div className="flex items-center justify-between mt-4 border-t border-white/5 pt-4">
          <div className="text-[10px] text-white/40 font-semibold tracking-widest uppercase">
            GGSIPU2603
          </div>
          {isDemo && (
            <Badge variant="outline" className="bg-amber-500/10 text-amber-500 border-amber-500/20 px-2 py-0">
              DEMO
            </Badge>
          )}
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-4 py-2 flex flex-col gap-1 overflow-y-auto">
        {NAV_ITEMS.map(({ path, label, Icon, desc }) => {
          const isActive = path === '/' ? pathname === '/' : pathname.startsWith(path)
          return (
            <Link
              key={path}
              href={path}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all duration-300 ${
                isActive 
                  ? 'bg-white/10 text-white shadow-[inset_0_1px_1px_rgba(255,255,255,0.1)]' 
                  : 'text-white/60 hover:bg-white/5 hover:text-white/90'
              }`}
            >
              <div className={`p-1.5 rounded-lg ${isActive ? 'bg-cyan-500/20 text-cyan-400' : 'bg-white/5 text-white/50'}`}>
                <Icon size={16} strokeWidth={2} />
              </div>
              <div className="min-w-0">
                <div className="text-sm font-semibold tracking-tight truncate">{label}</div>
                <div className={`text-[10px] truncate ${isActive ? 'text-cyan-400/70' : 'text-white/40'}`}>
                  {desc}
                </div>
              </div>
            </Link>
          )
        })}
      </nav>

      {/* Footer Status */}
      <div className="p-5 mt-auto bg-black/20 backdrop-blur-md border-t border-white/5">
        <div className="flex items-center gap-2.5 mb-1.5">
          <div className={`w-2 h-2 rounded-full ${
            healthyCount === totalCount && totalCount > 0 ? 'bg-emerald-400' : 'bg-amber-400'
          } animate-pulse shadow-[0_0_10px_currentColor]`} />
          <span className="text-xs font-semibold text-white/70">
            {healthyCount}/{totalCount} sources OK
          </span>
        </div>
        <div className="text-[9px] text-white/30 font-medium tracking-widest uppercase truncate">
          TROPOMI · ERA5 · FIRMS · CPCB
        </div>
      </div>
    </aside>
  )
}
