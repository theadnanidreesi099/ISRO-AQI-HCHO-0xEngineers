/**
 * HCHO Hotspot Analysis page.
 */
import { useState } from 'react'
import { useHCHOHotspots, useFireActivity } from '../hooks/useData'
import { IndiaMap } from '../maps/IndiaMap'
import type { HCHOHotspot } from '../types'

function HotspotCard({ hotspot, selected, onClick }: {
  hotspot: HCHOHotspot
  selected: boolean
  onClick: () => void
}) {
  const fireColor = hotspot.nearby_fire_count > 10 ? 'text-red-400' :
    hotspot.nearby_fire_count > 0 ? 'text-orange-400' : 'text-gray-500'

  return (
    <button
      onClick={onClick}
      className={`w-full text-left glass-card p-3 transition-all ${
        selected ? 'border-cyan-500/50 bg-cyan-900/20' : 'hover:bg-gray-800/50'
      }`}
    >
      <div className="flex items-center justify-between mb-1">
        <div className="text-xs font-mono text-gray-400">{hotspot.state || 'Unknown state'}</div>
        <div className="text-xs bg-orange-500/20 text-orange-400 px-2 py-0.5 rounded-full">
          Z={hotspot.hcho_anomaly.toFixed(1)}σ
        </div>
      </div>
      <div className="text-sm text-white font-medium mb-1">
        {hotspot.centroid_lat.toFixed(2)}°N, {hotspot.centroid_lon.toFixed(2)}°E
      </div>
      <div className="grid grid-cols-2 gap-x-4 text-xs text-gray-400">
        <span>HCHO: {(hotspot.mean_hcho * 1e4).toFixed(2)}×10⁻⁴ mol/m²</span>
        <span className={fireColor}>🔥 {hotspot.nearby_fire_count} fires</span>
        <span>Cluster: {hotspot.cluster_size} cells</span>
        <span className="text-orange-400">{hotspot.fire_association_confidence || '—'}</span>
      </div>
    </button>
  )
}

export function HCHOPage() {
  const [selectedHotspot, setSelectedHotspot] = useState<HCHOHotspot | null>(null)
  const { data: hchoData, isLoading } = useHCHOHotspots()
  const { data: fireData } = useFireActivity()

  const hotspots = hchoData?.hotspots ?? []

  return (
    <div className="h-[calc(100vh-60px)] flex gap-4 p-4">
      {/* Sidebar */}
      <div className="w-80 flex flex-col gap-3 shrink-0 overflow-y-auto">
        <div className="glass-card p-4">
          <div className="text-sm font-bold text-white mb-1">HCHO Hotspot Detection</div>
          <div className="text-xs text-gray-400">
            TROPOMI HCHO column density anomaly detection using statistical thresholding (Z-score ≥ 2σ)
            and DBSCAN spatial clustering.
          </div>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 gap-2">
          <div className="stat-card">
            <span className="label-text">Hotspots</span>
            <span className="value-text text-orange-400">{hchoData?.total_hotspots ?? 0}</span>
          </div>
          <div className="stat-card">
            <span className="label-text">Max HCHO</span>
            <span className="value-text text-sm">
              {hchoData?.max_hcho_value ? (hchoData.max_hcho_value * 1e4).toFixed(2) : '—'}
              <span className="text-xs text-gray-400">×10⁻⁴</span>
            </span>
          </div>
        </div>

        {/* Hotspot list */}
        <div className="label-text">Detected Hotspots</div>
        {isLoading ? (
          <div className="glass-card p-4 text-center text-gray-500 text-sm">Loading…</div>
        ) : hotspots.length === 0 ? (
          <div className="glass-card p-4 text-center text-gray-500 text-sm">No hotspots detected</div>
        ) : (
          <div className="flex flex-col gap-2">
            {hotspots.map(h => (
              <HotspotCard
                key={h.hotspot_id}
                hotspot={h}
                selected={selectedHotspot?.hotspot_id === h.hotspot_id}
                onClick={() => setSelectedHotspot(h === selectedHotspot ? null : h)}
              />
            ))}
          </div>
        )}

        {/* Selected hotspot detail */}
        {selectedHotspot && (
          <div className="glass-card p-4 border-orange-500/30">
            <div className="label-text mb-2">Hotspot Detail</div>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between">
                <span className="text-gray-400">Mean HCHO</span>
                <span className="text-white font-mono">
                  {(selectedHotspot.mean_hcho * 1e4).toFixed(3)} ×10⁻⁴ mol/m²
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">HCHO Anomaly</span>
                <span className="text-orange-400 font-mono">{selectedHotspot.hcho_anomaly.toFixed(2)}σ</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Nearby Fires</span>
                <span className="text-red-400">{selectedHotspot.nearby_fire_count}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Mean Fire FRP</span>
                <span className="text-white">
                  {selectedHotspot.nearby_fire_frp_mean?.toFixed(0) ?? '—'} MW
                </span>
              </div>
              <div className="border-t border-gray-700 pt-2">
                <div className="text-gray-400 mb-1">Fire Association</div>
                <div className="text-orange-300">{selectedHotspot.fire_association || 'None'}</div>
                <div className="text-gray-500 text-xs mt-1">
                  Confidence: {selectedHotspot.fire_association_confidence || 'N/A'}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Map */}
      <div className="flex-1 glass-card overflow-hidden">
        <IndiaMap
          hotspots={hotspots}
          fires={fireData?.fires ?? []}
          selectedLocation={selectedHotspot ? {
            lat: selectedHotspot.centroid_lat,
            lon: selectedHotspot.centroid_lon,
          } : null}
          showLayers={{ hcho: true, fires: true, aqi: false }}
        />
      </div>
    </div>
  )
}
