'use client'
import { useState } from 'react'
import { useHCHOHotspots, useFireActivity } from '@/lib/hooks'
import { MapWrapper } from '@/components/MapWrapper'
import type { HCHOHotspot } from '@/lib/types'
import { ScatterChart, Scatter, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts'

function AnomalyBadge({ z }: { z: number }) {
  const color = z >= 4 ? '#FF0000' : z >= 3 ? '#FF7F00' : z >= 2 ? '#FFDD00' : '#94a3b8'
  return (
    <span className="text-[10px] px-2 py-0.5 rounded-full font-bold mono"
      style={{ background: `${color}22`, color, border: `1px solid ${color}44` }}>
      Z={z.toFixed(1)}σ
    </span>
  )
}

export function HCHOClient() {
  const [selected, setSelected] = useState<HCHOHotspot | null>(null)
  const { data: hchoData, isLoading } = useHCHOHotspots()
  const { data: fireData } = useFireActivity()
  const hotspots = hchoData?.hotspots ?? []

  // Scatter data: HCHO vs fire FRP
  const scatterData = hotspots
    .filter(h => h.nearby_fire_frp_mean !== null && h.nearby_fire_count > 0)
    .map(h => ({
      hcho: +(h.mean_hcho * 1e4).toFixed(3),
      frp: h.nearby_fire_frp_mean ?? 0,
      name: h.state ?? 'Unknown',
    }))

  return (
    <div className="h-screen flex gap-4 p-4 overflow-hidden">
      {/* Sidebar */}
      <div className="w-80 flex flex-col gap-3 shrink-0 overflow-y-auto">
        <div className="glass-card p-4">
          <h1 className="text-sm font-bold text-white mb-1">HCHO Hotspot Detection</h1>
          <p className="text-[11px] text-slate-500">
            TROPOMI HCHO anomaly detection (Z-score ≥ 2σ) and DBSCAN spatial clustering 
            with FIRMS fire correlation.
          </p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 gap-2">
          <div className="glass-card p-3">
            <div className="label-text mb-1">Hotspots</div>
            <div className="text-2xl font-extrabold text-orange-400 mono">{hchoData?.total_hotspots ?? 0}</div>
          </div>
          <div className="glass-card p-3">
            <div className="label-text mb-1">Max HCHO</div>
            <div className="text-xl font-extrabold text-white mono">
              {hchoData?.max_hcho_value ? (hchoData.max_hcho_value * 1e4).toFixed(2) : '—'}
              <span className="text-[11px] text-slate-500 ml-1">×10⁻⁴</span>
            </div>
          </div>
        </div>

        {/* HCHO vs FRP scatter */}
        {scatterData.length > 0 && (
          <div className="glass-card p-3">
            <div className="label-text mb-2">HCHO vs Fire Radiative Power</div>
            <ResponsiveContainer width="100%" height={140}>
              <ScatterChart>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="hcho" name="HCHO ×10⁻⁴" tick={{ fill: '#64748b', fontSize: 9 }}
                  label={{ value: 'HCHO ×10⁻⁴', fill: '#4b5563', fontSize: 8, dy: 10 }} />
                <YAxis dataKey="frp" name="FRP (MW)" tick={{ fill: '#64748b', fontSize: 9 }}
                  label={{ value: 'FRP MW', fill: '#4b5563', fontSize: 8, angle: -90, dx: -10 }} />
                <Tooltip
                  contentStyle={{ background: '#0D1526', border: '1px solid rgba(255,107,53,0.3)', borderRadius: 8 }}
                  formatter={(v: any, n: any) => [v, n]}
                />
                <Scatter data={scatterData} fill="#FF6B35" opacity={0.85} />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        )}

        {/* Hotspot list */}
        <div className="label-text">Detected Hotspots ({hotspots.length})</div>
        {isLoading ? (
          <div className="glass-card p-4 text-center">
            <div className="skeleton h-4 w-3/4 mx-auto mb-2" />
            <div className="skeleton h-4 w-1/2 mx-auto" />
          </div>
        ) : hotspots.length === 0 ? (
          <div className="glass-card p-4 text-center text-slate-500 text-sm">
            No hotspots detected for this period
          </div>
        ) : (
          <div className="flex flex-col gap-2">
            {hotspots.map(h => {
              const fireColor = h.nearby_fire_count > 10 ? 'text-red-400'
                : h.nearby_fire_count > 0 ? 'text-orange-400' : 'text-slate-500'
              const isSelected = selected?.hotspot_id === h.hotspot_id
              return (
                <button
                  key={h.hotspot_id}
                  onClick={() => setSelected(h === selected ? null : h)}
                  className={`w-full text-left glass-card p-3 transition-all ${
                    isSelected ? 'border-orange-500/50 bg-orange-900/10' : 'hover:bg-white/5'
                  }`}
                >
                  <div className="flex items-center justify-between mb-1">
                    <div className="text-[11px] text-slate-400 font-medium">{h.state || 'Unknown'}</div>
                    <AnomalyBadge z={h.hcho_anomaly} />
                  </div>
                  <div className="text-xs text-white mono mb-1">
                    {h.centroid_lat.toFixed(2)}°N, {h.centroid_lon.toFixed(2)}°E
                  </div>
                  <div className="grid grid-cols-2 gap-x-3 text-[10px] text-slate-400">
                    <span>HCHO: {(h.mean_hcho * 1e4).toFixed(2)}×10⁻⁴</span>
                    <span className={fireColor}>🔥 {h.nearby_fire_count} fires</span>
                    <span>{h.cluster_size} cells</span>
                    <span className="text-orange-400">{h.fire_association_confidence || '—'}</span>
                  </div>
                </button>
              )
            })}
          </div>
        )}

        {/* Selected detail */}
        {selected && (
          <div className="glass-card p-4 border-orange-500/20 animate-fade-in">
            <div className="label-text mb-2">Hotspot Detail</div>
            <div className="space-y-2 text-[11px]">
              {[
                ['Mean HCHO', `${(selected.mean_hcho * 1e4).toFixed(3)} ×10⁻⁴ mol/m²`],
                ['Anomaly', `${selected.hcho_anomaly.toFixed(2)}σ`],
                ['Nearby Fires', `${selected.nearby_fire_count}`],
                ['Mean FRP', `${selected.nearby_fire_frp_mean?.toFixed(0) ?? '—'} MW`],
              ].map(([k, v]) => (
                <div key={k} className="flex justify-between items-center">
                  <span className="text-slate-500">{k}</span>
                  <span className="text-white mono font-medium">{v}</span>
                </div>
              ))}
              <div className="border-t border-white/5 pt-2">
                <div className="text-slate-500 mb-1">Fire Association</div>
                <div className="text-orange-400 text-[11px]">{selected.fire_association || 'None'}</div>
                <div className="text-slate-600 text-[10px] mt-0.5">
                  Confidence: {selected.fire_association_confidence || 'N/A'}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Map */}
      <div className="flex-1 glass-card overflow-hidden">
        <MapWrapper
          hotspots={hotspots}
          fires={fireData?.fires ?? []}
          selectedLocation={selected ? {
            lat: selected.centroid_lat,
            lon: selected.centroid_lon,
          } : null}
          showLayers={{ aqi: false, hcho: true, fires: true }}
        />
      </div>
    </div>
  )
}
