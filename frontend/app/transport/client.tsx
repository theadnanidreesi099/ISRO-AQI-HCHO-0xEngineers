'use client'
import { useState } from 'react'
import { useTransport } from '@/lib/hooks'
import { MapWrapper } from '@/components/MapWrapper'

const QUICK_ROUTES = [
  { label: 'Punjab → Delhi', src_lat: 30.5, src_lon: 75.5, dst_lat: 28.6, dst_lon: 77.2 },
  { label: 'Haryana → Delhi', src_lat: 29.0, src_lon: 76.1, dst_lat: 28.6, dst_lon: 77.2 },
  { label: 'UP → Delhi', src_lat: 27.5, src_lon: 78.5, dst_lat: 28.6, dst_lon: 77.2 },
]

export function TransportClient() {
  const [sourceLat, setSourceLat] = useState('30.5')
  const [sourceLon, setSourceLon] = useState('75.5')
  const [destLat, setDestLat] = useState('28.6')
  const [destLon, setDestLon] = useState('77.2')
  const [queryParams, setQueryParams] = useState<{
    source_lat: number; source_lon: number; dest_lat: number; dest_lon: number
  } | undefined>(undefined)

  const { data: transport, isLoading } = useTransport(queryParams)

  const handleCompute = () => {
    setQueryParams({
      source_lat: parseFloat(sourceLat),
      source_lon: parseFloat(sourceLon),
      dest_lat: parseFloat(destLat),
      dest_lon: parseFloat(destLon),
    })
  }

  const loadRoute = (r: typeof QUICK_ROUTES[0]) => {
    setSourceLat(String(r.src_lat)); setSourceLon(String(r.src_lon))
    setDestLat(String(r.dst_lat)); setDestLon(String(r.dst_lon))
    setQueryParams({ source_lat: r.src_lat, source_lon: r.src_lon, dest_lat: r.dst_lat, dest_lon: r.dst_lon })
  }

  const alignScore = transport?.alignment_score ?? 0
  const alignColor = alignScore > 0.6 ? '#22c55e' : alignScore > 0.3 ? '#f59e0b' : '#ef4444'

  return (
    <div className="h-screen flex gap-4 p-4 overflow-hidden">
      {/* Sidebar */}
      <div className="w-72 flex flex-col gap-3 shrink-0 overflow-y-auto">
        <div className="glass-card p-4">
          <h1 className="text-sm font-bold text-white mb-1">💨 Wind Transport Analysis</h1>
          <p className="text-[11px] text-slate-400">
            Kinematic trajectory using ERA5 wind vectors. 
            NOT a full atmospheric dispersion simulation.
          </p>
        </div>

        {/* Quick routes */}
        <div className="glass-card p-3">
          <div className="label-text mb-2">Quick Routes (Stubble Belt)</div>
          <div className="flex flex-col gap-1.5">
            {QUICK_ROUTES.map(r => (
              <button key={r.label} onClick={() => loadRoute(r)}
                className="btn-secondary text-left text-[11px] py-1.5">
                🌾 {r.label}
              </button>
            ))}
          </div>
        </div>

        {/* Manual input */}
        <div className="glass-card p-4">
          <div className="label-text mb-3">Source Location</div>
          <div className="flex gap-2 mb-3">
            <div className="flex-1">
              <label className="text-[10px] text-slate-500 mb-1 block">Latitude</label>
              <input type="number" value={sourceLat} onChange={e => setSourceLat(e.target.value)}
                className="input-field" />
            </div>
            <div className="flex-1">
              <label className="text-[10px] text-slate-500 mb-1 block">Longitude</label>
              <input type="number" value={sourceLon} onChange={e => setSourceLon(e.target.value)}
                className="input-field" />
            </div>
          </div>
          <div className="label-text mb-3">Destination</div>
          <div className="flex gap-2 mb-3">
            <div className="flex-1">
              <label className="text-[10px] text-slate-500 mb-1 block">Latitude</label>
              <input type="number" value={destLat} onChange={e => setDestLat(e.target.value)}
                className="input-field" />
            </div>
            <div className="flex-1">
              <label className="text-[10px] text-slate-500 mb-1 block">Longitude</label>
              <input type="number" value={destLon} onChange={e => setDestLon(e.target.value)}
                className="input-field" />
            </div>
          </div>
          <button onClick={handleCompute} className="btn-primary w-full">
            Compute Transport Path
          </button>
        </div>

        {isLoading && (
          <div className="glass-card p-3 flex items-center gap-2 text-slate-400 text-sm">
            <div className="w-4 h-4 border-2 border-cyan-500/30 border-t-cyan-400 rounded-full animate-spin" />
            Computing trajectory…
          </div>
        )}

        {transport && (
          <div className="glass-card p-4 animate-fade-in">
            <div className="label-text mb-3">Transport Results</div>
            <div className="space-y-2.5 text-[11px]">
              {[
                ['Distance', `${transport.distance_km?.toFixed(0)} km`],
                ['Travel Time', `${transport.travel_time_hours?.toFixed(1)} hrs`],
                ['Wind Speed (mean)', `${transport.wind_speed_mean?.toFixed(1)} m/s`],
                ['Wind Direction', `${transport.wind_direction_mean?.toFixed(0)}° FROM`],
              ].map(([k, v]) => (
                <div key={k} className="flex justify-between">
                  <span className="text-slate-500">{k}</span>
                  <span className="text-white mono font-semibold">{v}</span>
                </div>
              ))}
              <div className="flex justify-between items-center">
                <span className="text-slate-500">Alignment Score</span>
                <span className="font-bold text-base mono" style={{ color: alignColor }}>
                  {(alignScore * 100).toFixed(0)}%
                </span>
              </div>
              <div className="progress-bar mt-1">
                <div className="progress-fill" style={{ width: `${alignScore * 100}%`, background: alignColor }} />
              </div>
            </div>
            <div className="mt-3 text-[10px] text-slate-600 border-t border-white/5 pt-2">
              Convention: angle FROM which wind blows. 0° = FROM north.
              Computed as 270° − atan2(v, u) mod 360°.
            </div>
          </div>
        )}
      </div>

      {/* Map */}
      <div className="flex-1 glass-card overflow-hidden">
        <MapWrapper
          transport={transport ?? null}
          selectedLocation={queryParams ? { lat: queryParams.dest_lat, lon: queryParams.dest_lon } : null}
          showLayers={{ aqi: false, hcho: false, fires: false, transport: true }}
        />
      </div>
    </div>
  )
}
