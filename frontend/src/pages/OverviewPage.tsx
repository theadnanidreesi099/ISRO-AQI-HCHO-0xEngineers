/**
 * Overview dashboard - national summary with key statistics.
 */
import { useState } from 'react'
import { useOverview, useAQIMap, useHCHOHotspots, useFireActivity } from '../hooks/useData'
import { IndiaMap } from '../maps/IndiaMap'
import { getAQIColor } from '../types'
import { format } from 'date-fns'

function StatCard({ label, value, unit, sub, color }: {
  label: string; value: string | number | null; unit?: string
  sub?: string; color?: string
}) {
  return (
    <div className="stat-card">
      <span className="label-text">{label}</span>
      <div className="flex items-baseline gap-1">
        <span className="value-text" style={color ? { color } : {}}>
          {value ?? '—'}
        </span>
        {unit && <span className="text-sm text-gray-400">{unit}</span>}
      </div>
      {sub && <span className="text-xs text-gray-500">{sub}</span>}
    </div>
  )
}

function AQILegend() {
  const items = [
    { label: 'Good', color: '#00B050', range: '0–50' },
    { label: 'Satisfactory', color: '#92D050', range: '51–100' },
    { label: 'Moderate', color: '#FFFF00', range: '101–200' },
    { label: 'Poor', color: '#FF7F00', range: '201–300' },
    { label: 'Very Poor', color: '#FF0000', range: '301–400' },
    { label: 'Severe', color: '#7030A0', range: '401–500' },
  ]
  return (
    <div className="glass-card p-3">
      <div className="label-text mb-2">AQI Legend (Indian Standard)</div>
      <div className="flex flex-col gap-1">
        {items.map(item => (
          <div key={item.label} className="flex items-center gap-2 text-xs">
            <div className="w-3 h-3 rounded-sm" style={{ background: item.color }} />
            <span className="text-gray-300 flex-1">{item.label}</span>
            <span className="text-gray-500 font-mono">{item.range}</span>
          </div>
        ))}
      </div>
    </div>
  )
}

export function OverviewPage() {
  const [date] = useState<string | undefined>(undefined)
  const { data: overview, isLoading } = useOverview(date)
  const { data: aqiMap } = useAQIMap(date)
  const { data: hchoData } = useHCHOHotspots(date)
  const { data: fireData } = useFireActivity(date)

  return (
    <div className="h-[calc(100vh-60px)] flex gap-4 p-4">
      {/* Left sidebar */}
      <div className="w-80 flex flex-col gap-3 shrink-0 overflow-y-auto">
        {/* Header */}
        <div className="glass-card p-4">
          <div className="text-sm font-bold text-white mb-1">
            India Air Quality Overview
          </div>
          {overview?.demo_mode && (
            <span className="badge-demo text-xs">DEMO DATA — Nov 15, 2024</span>
          )}
          {overview?.date && (
            <div className="text-xs text-gray-400 mt-1">
              Date: {overview.date}
            </div>
          )}
          <div className="text-xs text-gray-500 mt-2">
            PM2.5 predicted from satellite + weather + fire features
            via supervised ML (not direct measurement)
          </div>
        </div>

        {/* Stats grid */}
        <div className="grid grid-cols-2 gap-2">
          <StatCard
            label="Avg AQI"
            value={overview?.national_avg_aqi ? Math.round(overview.national_avg_aqi) : null}
            color={overview?.national_avg_aqi ? getAQIColor(
              overview.national_avg_aqi <= 50 ? 'Good' :
              overview.national_avg_aqi <= 100 ? 'Satisfactory' :
              overview.national_avg_aqi <= 200 ? 'Moderate' :
              overview.national_avg_aqi <= 300 ? 'Poor' :
              overview.national_avg_aqi <= 400 ? 'Very Poor' : 'Severe'
            ) : undefined}
          />
          <StatCard
            label="Avg PM2.5"
            value={overview?.national_avg_pm25?.toFixed(1) ?? null}
            unit="μg/m³"
          />
          <StatCard
            label="HCHO Hotspots"
            value={overview?.hotspot_count ?? 0}
            sub="detected clusters"
          />
          <StatCard
            label="Active Fires"
            value={overview?.total_fires ?? 0}
            sub="FIRMS detections"
          />
          <StatCard
            label="Max AQI"
            value={overview?.max_aqi ?? null}
            color={overview?.max_aqi ? '#FF0000' : undefined}
          />
          <StatCard
            label="Grid Cells"
            value={overview?.total_aqi_cells ?? 0}
            sub="with predictions"
          />
        </div>

        {/* Data source health */}
        <div className="glass-card p-3">
          <div className="label-text mb-2">Data Sources</div>
          <div className="flex items-center gap-2">
            <div className={`w-2 h-2 rounded-full ${
              (overview?.data_sources_healthy ?? 0) > 0 ? 'bg-green-400' : 'bg-red-400'
            }`} />
            <span className="text-sm text-gray-300">
              {overview?.data_sources_healthy ?? 0}/{overview?.data_sources_total ?? 0} operational
            </span>
          </div>
          <div className="text-xs text-gray-500 mt-1">
            TROPOMI · MODIS · ERA5 · FIRMS · CPCB
          </div>
        </div>

        <AQILegend />

        {/* Disclaimer */}
        <div className="glass-card p-3 border-amber-800/30">
          <div className="text-xs text-amber-400/80 leading-relaxed">
            ⚠️ Satellite PM2.5 is an estimate from machine learning models.
            It is not a direct surface measurement. Uncertainty increases where
            training data coverage is weak.
          </div>
        </div>
      </div>

      {/* Map */}
      <div className="flex-1 glass-card overflow-hidden">
        <IndiaMap
          aqiCells={aqiMap?.cells ?? []}
          hotspots={hchoData?.hotspots ?? []}
          fires={fireData?.fires ?? []}
          showLayers={{ aqi: true, hcho: true, fires: true }}
        />
      </div>
    </div>
  )
}
