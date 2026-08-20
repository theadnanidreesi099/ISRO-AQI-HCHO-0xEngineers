'use client'
import { useOverview, useAQIMap, useHCHOHotspots, useFireActivity } from '@/lib/hooks'
import { StatKPICard } from '@/components/StatKPICard'
import { MapWrapper } from '@/components/MapWrapper'
import { getAQIColor, getAQICategory } from '@/lib/types'

const AQI_LEGEND = [
  { label: 'Good',         color: '#00B050', range: '0–50' },
  { label: 'Satisfactory', color: '#92D050', range: '51–100' },
  { label: 'Moderate',     color: '#FFDD00', range: '101–200' },
  { label: 'Poor',         color: '#FF7F00', range: '201–300' },
  { label: 'Very Poor',    color: '#FF0000', range: '301–400' },
  { label: 'Severe',       color: '#7030A0', range: '401–500' },
]

export function OverviewClient() {
  const { data: overview, isLoading } = useOverview()
  const { data: aqiMap } = useAQIMap()
  const { data: hchoData } = useHCHOHotspots()
  const { data: fireData } = useFireActivity()

  const avgAQI = overview?.national_avg_aqi ?? null
  const avgCategory = avgAQI ? getAQICategory(avgAQI) : null
  const avgColor = getAQIColor(avgCategory)

  return (
    <div className="h-screen flex gap-6 p-4 overflow-hidden bg-black/40">
      {/* Sidebar */}
      <div className="w-80 flex flex-col gap-4 shrink-0 overflow-y-auto pr-2 pb-4">
        {/* Header */}
        <div className="glass-card p-6">
          <div className="flex items-start justify-between mb-4">
            <div>
              <h1 className="text-xl font-bold text-white tracking-tight mb-1">India Air Quality</h1>
              <div className="text-xs text-white/50 font-medium tracking-wide">National Overview Dashboard</div>
            </div>
            {overview?.demo_mode && (
              <span className="badge-demo shrink-0 mt-1">DEMO</span>
            )}
          </div>
          {overview?.date && (
            <div className="text-xs text-white/50 mb-4">
              Data: <span className="text-white/80 font-mono tracking-wider bg-white/5 px-2 py-1 rounded-md">{overview.date}</span>
            </div>
          )}
          <div className="text-xs text-white/40 leading-relaxed border-t border-white/5 pt-4 font-medium">
            PM2.5 estimated from AOD + meteorology + fire via XGBoost/CNN-LSTM
          </div>
        </div>

        {/* KPI Grid */}
        <div className="grid grid-cols-2 gap-3">
          <StatKPICard label="Avg AQI"       value={avgAQI ? Math.round(avgAQI) : null}                color={avgColor}   sub={avgCategory ?? undefined} />
          <StatKPICard label="Avg PM2.5"     value={overview?.national_avg_pm25?.toFixed(1) ?? null}   unit="μg/m³" />
          <StatKPICard label="HCHO Hotspots" value={overview?.hotspot_count ?? 0}                      sub="clusters"     color="#f97316" />
          <StatKPICard label="Active Fires"  value={overview?.total_fires ?? 0}                        sub="FIRMS"        color="#ef4444" />
          <StatKPICard label="Max AQI"       value={overview?.max_aqi ?? null}                         color="#ef4444" />
          <StatKPICard label="Grid Cells"    value={overview?.total_aqi_cells ?? 0}                    sub="predictions" />
        </div>

        {/* Data source health */}
        <div className="glass-card p-5">
          <div className="label-text mb-4">Data Sources</div>
          <div className="flex items-center gap-3 mb-3 bg-white/5 p-3 rounded-xl border border-white/5">
            <div className={`w-2.5 h-2.5 rounded-full shadow-[0_0_10px_currentColor] animate-pulse ${
              (overview?.data_sources_healthy ?? 0) > 0 ? 'bg-emerald-400' : 'bg-red-400'
            }`} />
            <span className="text-sm font-semibold text-white/90">
              {overview?.data_sources_healthy ?? 0}/{overview?.data_sources_total ?? 0} operational
            </span>
          </div>
          <div className="text-[10px] text-white/40 font-medium tracking-widest uppercase">
            TROPOMI · MODIS · ERA5 · FIRMS · CPCB
          </div>
        </div>

        {/* AQI Legend */}
        <div className="glass-card p-5">
          <div className="label-text mb-5">AQI Legend — Indian Standard</div>
          <div className="flex flex-col gap-3">
            {AQI_LEGEND.map(item => (
              <div key={item.label} className="flex items-center gap-4 text-xs">
                <div className="w-3 h-3 rounded-full shrink-0 shadow-[0_0_8px_currentColor]" style={{ background: item.color, color: item.color }} />
                <span className="text-white/80 font-medium flex-1">{item.label}</span>
                <span className="text-white/40 mono bg-white/5 px-2 py-0.5 rounded text-[10px]">{item.range}</span>
              </div>
            ))}
          </div>
        </div>

        {/* AQI gradient bar */}
        <div className="px-2 mt-2">
          <div className="aqi-gradient-bar h-1.5 w-full rounded-full shadow-[0_0_15px_rgba(255,255,255,0.1)]" />
          <div className="flex justify-between text-[9px] font-bold tracking-widest text-white/30 mt-3 uppercase">
            <span>Good</span><span>Moderate</span><span>Poor</span><span>Severe</span>
          </div>
        </div>

        {/* Disclaimer */}
        <div className="glass-card p-5 border-amber-500/20 bg-amber-500/5 mt-auto shadow-[inset_0_0_20px_rgba(245,158,11,0.05)]">
          <div className="text-[11px] text-amber-500/80 leading-relaxed font-medium">
            Satellite PM2.5 is a machine learning estimate, not a direct surface measurement.
            Uncertainty increases in regions with sparse training data.
          </div>
        </div>
      </div>

      {/* Map */}
      <div className="flex-1 glass-card overflow-hidden relative my-4 mr-4 border-none shadow-[0_0_40px_rgba(0,0,0,0.5)] rounded-[2rem]">
        <MapWrapper
          aqiCells={aqiMap?.cells ?? []}
          hotspots={hchoData?.hotspots ?? []}
          fires={fireData?.fires ?? []}
          showLayers={{ aqi: true, hcho: true, fires: true }}
        />
      </div>
    </div>
  )
}
