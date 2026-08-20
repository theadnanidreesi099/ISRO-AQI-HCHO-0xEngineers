'use client'
import { StatKPICard } from '@/components/StatKPICard'
import { useFireActivity, useHCHOHotspots } from '@/lib/hooks'
import { MapWrapper } from '@/components/MapWrapper'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, ScatterChart, Scatter, CartesianGrid,
} from 'recharts'

const SEASON_INFO = [
  { name: 'Kharif Residue (Oct–Nov)', region: 'Punjab, Haryana, UP',  severity: 85 },
  { name: 'Rabi Residue (Apr–May)',   region: 'Central India',        severity: 45 },
  { name: 'Forest Fires (Mar–May)',   region: 'Uttarakhand, NE India',severity: 60 },
  { name: 'Peat / Grassland (Dec)',   region: 'Assam, Odisha',        severity: 35 },
]

const NCAP_FIRE_ACTIONS = [
  'Ban on crop residue burning in stubble belt (PPCB mandate)',
  'Happy Seeder deployment subsidy for in-situ management',
  'Real-time fire alert dissemination to district officers',
  'HCHO satellite monitoring for compliance verification',
  'Compensation schemes for farmers adopting zero-burn',
]

const PIE_COLORS = ['#FF4500', '#FF6B35', '#FF8C00', '#FFB347', '#FFD700']

export function BiomassClient() {
  const { data: fireData } = useFireActivity()
  const { data: hchoData } = useHCHOHotspots()
  const fires = fireData?.fires ?? []
  const hotspots = hchoData?.hotspots ?? []

  const stateDist = fires.reduce((acc, f) => {
    const s = f.state ?? 'Other'
    acc[s] = (acc[s] || 0) + 1
    return acc
  }, {} as Record<string, number>)

  const stateData = Object.entries(stateDist)
    .sort(([, a], [, b]) => b - a)
    .slice(0, 6)
    .map(([name, count]) => ({ name, count }))

  const frpBins = [
    { range: '0–50',    count: 0 },
    { range: '50–100',  count: 0 },
    { range: '100–200', count: 0 },
    { range: '200–500', count: 0 },
    { range: '500+',    count: 0 },
  ]
  fires.forEach(f => {
    const frp = f.frp ?? 0
    if (frp < 50) frpBins[0].count++
    else if (frp < 100) frpBins[1].count++
    else if (frp < 200) frpBins[2].count++
    else if (frp < 500) frpBins[3].count++
    else frpBins[4].count++
  })

  const confDist = fires.reduce((acc, f) => {
    const c = f.confidence ?? 'unknown'
    acc[c] = (acc[c] || 0) + 1
    return acc
  }, {} as Record<string, number>)
  const pieData = Object.entries(confDist).map(([name, value]) => ({ name, value }))

  const meanFRP = fires.length > 0
    ? (fires.reduce((s, f) => s + (f.frp ?? 0), 0) / fires.length).toFixed(1)
    : null

  return (
    <div className="h-screen overflow-y-auto p-4">
      <div className="max-w-7xl mx-auto space-y-4">
        {/* Header */}
        <div className="glass-card p-5">
          <div className="flex items-start justify-between">
            <div>
              <h1 className="text-base font-bold text-white mb-1">Biomass Burning Impact Assessment</h1>
              <p className="text-[11px] text-slate-400">
                FIRMS VIIRS/MODIS active fire data · TROPOMI HCHO correlation · Stubble burning season analysis
              </p>
            </div>
            <div className="bg-red-500/10 border border-red-500/30 px-3 py-1.5 rounded-lg text-center">
              <div className="text-xs font-bold text-red-400 tracking-widest">FIRE SEASON</div>
              <div className="text-[10px] text-slate-500">Oct–Nov 2024</div>
            </div>
          </div>
        </div>

        {/* KPIs */}
        <div className="grid grid-cols-4 gap-3">
          <StatKPICard label="Total Fires"    value={fireData?.total_fires ?? 0} color="#FF4500" />
          <StatKPICard label="Mean FRP"       value={meanFRP}  unit="MW" />
          <StatKPICard label="Max FRP"        value={fireData?.max_frp?.toFixed(0) ?? null} unit="MW" color="#FF6B35" />
          <StatKPICard label="HCHO Hotspots"  value={hotspots.length} sub="Fire-linked" color="#FF6B35" />
        </div>

        <div className="grid grid-cols-3 gap-4">
          {/* State bar chart */}
          <div className="glass-card p-4">
            <div className="label-text mb-3">Fire Count by State</div>
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={stateData} layout="vertical">
                <XAxis type="number" tick={{ fill: '#64748b', fontSize: 9 }} />
                <YAxis type="category" dataKey="name" tick={{ fill: '#94a3b8', fontSize: 9 }} width={80} />
                <Tooltip contentStyle={{ background: '#0D1526', border: '1px solid rgba(255,69,0,0.3)', borderRadius: 8 }} />
                <Bar dataKey="count" fill="#FF4500" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* FRP histogram */}
          <div className="glass-card p-4">
            <div className="label-text mb-3">Fire Radiative Power Distribution</div>
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={frpBins}>
                <XAxis dataKey="range" tick={{ fill: '#64748b', fontSize: 9 }} />
                <YAxis tick={{ fill: '#64748b', fontSize: 9 }} />
                <Tooltip
                  contentStyle={{ background: '#0D1526', border: '1px solid rgba(255,107,53,0.3)', borderRadius: 8 }}
                  formatter={(v) => [`${v} fires`, 'Count']}
                />
                <Bar dataKey="count" fill="#FF6B35" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
            <div className="text-[10px] text-slate-600 mt-1">FRP in MW — Fire Radiative Power</div>
          </div>

          {/* Detection confidence pie */}
          <div className="glass-card p-4">
            <div className="label-text mb-3">VIIRS Detection Confidence</div>
            {pieData.length > 0 ? (
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%" cy="50%"
                    outerRadius={70}
                    dataKey="value"
                    label={({ name, percent }: { name?: string; percent?: number }) =>
                      `${name ?? ''} ${((percent ?? 0) * 100).toFixed(0)}%`
                    }
                    labelLine={false}
                  >
                    {pieData.map((_, i) => (
                      <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ background: '#0D1526', border: '1px solid rgba(255,107,53,0.3)', borderRadius: 8 }} />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-[200px] flex items-center justify-center text-slate-600 text-sm">No data</div>
            )}
          </div>
        </div>

        {/* Map + Season info */}
        <div className="grid grid-cols-3 gap-4">
          <div className="col-span-2 glass-card overflow-hidden" style={{ height: 340 }}>
            <MapWrapper
              fires={fires}
              hotspots={hotspots}
              showLayers={{ aqi: false, hcho: true, fires: true }}
            />
          </div>
          <div className="flex flex-col gap-3">
            <div className="glass-card p-4">
              <div className="label-text mb-3">Burning Seasons</div>
              <div className="space-y-3">
                {SEASON_INFO.map(s => (
                  <div key={s.name}>
                    <div className="flex justify-between mb-0.5">
                      <span className="text-[11px] text-white font-medium">{s.name}</span>
                      <span className="text-[10px] text-orange-400 mono">{s.severity}%</span>
                    </div>
                    <div className="text-[10px] text-slate-500 mb-1">{s.region}</div>
                    <div className="progress-bar">
                      <div className="progress-fill" style={{
                        width: `${s.severity}%`,
                        background: 'linear-gradient(90deg, #FF4500, #FF6B35)',
                      }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div className="glass-card p-4">
              <div className="label-text mb-2">NCAP Fire Interventions</div>
              <div className="space-y-1.5">
                {NCAP_FIRE_ACTIONS.map((action, i) => (
                  <div key={i} className="flex items-start gap-2 text-[10px] text-slate-400">
                    <span className="text-green-400 mt-0.5 shrink-0 font-bold">—</span>
                    <span>{action}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
