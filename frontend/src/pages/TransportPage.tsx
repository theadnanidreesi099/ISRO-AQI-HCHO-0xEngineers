/**
 * Wind Transport visualization page.
 */
import { useState } from 'react'
import { useTransport } from '../hooks/useData'
import { IndiaMap } from '../maps/IndiaMap'

export function TransportPage() {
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

  return (
    <div className="h-[calc(100vh-60px)] flex gap-4 p-4">
      <div className="w-80 flex flex-col gap-3 shrink-0 overflow-y-auto">
        <div className="glass-card p-4">
          <div className="text-sm font-bold text-white mb-1">Wind Transport Analysis</div>
          <div className="text-xs text-gray-400">
            Simplified kinematic trajectory model using ERA5 wind vectors.
            NOT a full atmospheric chemistry simulation.
          </div>
        </div>

        <div className="glass-card p-4">
          <div className="label-text mb-3">Source Location</div>
          <div className="flex gap-2 mb-3">
            <div className="flex-1">
              <label className="text-xs text-gray-500 mb-1 block">Latitude</label>
              <input type="number" value={sourceLat} onChange={e => setSourceLat(e.target.value)}
                className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-sm text-white" />
            </div>
            <div className="flex-1">
              <label className="text-xs text-gray-500 mb-1 block">Longitude</label>
              <input type="number" value={sourceLon} onChange={e => setSourceLon(e.target.value)}
                className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-sm text-white" />
            </div>
          </div>

          <div className="label-text mb-3">Destination</div>
          <div className="flex gap-2 mb-3">
            <div className="flex-1">
              <label className="text-xs text-gray-500 mb-1 block">Latitude</label>
              <input type="number" value={destLat} onChange={e => setDestLat(e.target.value)}
                className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-sm text-white" />
            </div>
            <div className="flex-1">
              <label className="text-xs text-gray-500 mb-1 block">Longitude</label>
              <input type="number" value={destLon} onChange={e => setDestLon(e.target.value)}
                className="w-full bg-gray-800 border border-gray-700 rounded px-2 py-1.5 text-sm text-white" />
            </div>
          </div>

          <button onClick={handleCompute} className="btn-primary w-full">
            Compute Transport Path
          </button>
        </div>

        {isLoading && (
          <div className="glass-card p-3 text-center text-gray-500 text-sm">Computing…</div>
        )}

        {transport && (
          <div className="glass-card p-4">
            <div className="label-text mb-3">Transport Results</div>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between">
                <span className="text-gray-400">Distance</span>
                <span className="text-white font-mono">{transport.distance_km?.toFixed(0)} km</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Travel Time</span>
                <span className="text-white font-mono">{transport.travel_time_hours?.toFixed(1)} hrs</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Wind Speed</span>
                <span className="text-white font-mono">{transport.wind_speed_mean?.toFixed(1)} m/s</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Wind Direction</span>
                <span className="text-white font-mono">{transport.wind_direction_mean?.toFixed(0)}° (FROM)</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Alignment Score</span>
                <span className={`font-mono font-bold ${
                  (transport.alignment_score ?? 0) > 0.6 ? 'text-green-400' :
                  (transport.alignment_score ?? 0) > 0.3 ? 'text-yellow-400' : 'text-red-400'
                }`}>
                  {((transport.alignment_score ?? 0) * 100).toFixed(0)}%
                </span>
              </div>
            </div>

            <div className="mt-3 text-xs text-gray-500">
              Wind direction uses meteorological convention: angle FROM which wind blows.
              0° = FROM north. Computed as 270° − atan2(v, u) mod 360°.
            </div>
          </div>
        )}
      </div>

      {/* Map */}
      <div className="flex-1 glass-card overflow-hidden">
        <IndiaMap
          transport={transport ?? null}
          selectedLocation={queryParams ? { lat: queryParams.dest_lat, lon: queryParams.dest_lon } : null}
          showLayers={{ aqi: false, hcho: false, fires: false, transport: true }}
        />
      </div>
    </div>
  )
}
