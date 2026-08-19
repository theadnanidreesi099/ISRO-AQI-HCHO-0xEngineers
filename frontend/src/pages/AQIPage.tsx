/**
 * AQI Analysis page - PM2.5/AQI spatial map with station observations.
 */
import { useState } from 'react'
import { useAQIMap, useAQILocation } from '../hooks/useData'
import { IndiaMap } from '../maps/IndiaMap'
import { getAQIColor } from '../types'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell,
} from 'recharts'

export function AQIPage() {
  const [selectedLocation, setSelectedLocation] = useState<{ lat: number; lon: number } | null>(null)
  const { data: aqiMap, isLoading } = useAQIMap()
  const { data: locationAQI } = useAQILocation(
    selectedLocation?.lat ?? 0,
    selectedLocation?.lon ?? 0,
  )

  // Category distribution
  const categoryDist = (aqiMap?.cells ?? []).reduce((acc, cell) => {
    const cat = cell.aqi_category || 'Unknown'
    acc[cat] = (acc[cat] || 0) + 1
    return acc
  }, {} as Record<string, number>)

  const chartData = Object.entries(categoryDist).map(([name, count]) => ({
    name,
    count,
    fill: getAQIColor(name),
  }))

  return (
    <div className="h-[calc(100vh-60px)] flex gap-4 p-4">
      {/* Sidebar */}
      <div className="w-80 flex flex-col gap-3 shrink-0 overflow-y-auto">
        <div className="glass-card p-4">
          <div className="text-sm font-bold text-white mb-1">AQI Analysis</div>
          <div className="text-xs text-gray-400">
            Click on the map to inspect PM2.5/AQI at any grid cell.
            Predictions from {aqiMap?.data_mode === 'demo' ? 'demo' : 'production'} pipeline.
          </div>
        </div>

        {/* Summary */}
        <div className="glass-card p-3">
          <div className="label-text mb-2">Grid Coverage</div>
          <div className="text-2xl font-bold text-white">{aqiMap?.total_cells ?? 0}</div>
          <div className="text-xs text-gray-500">cells with predictions</div>
          <div className="text-xs text-gray-500 mt-1">
            Resolution: {aqiMap?.resolution ?? 0.1}° × {aqiMap?.resolution ?? 0.1}°
          </div>
        </div>

        {/* Category distribution */}
        {chartData.length > 0 && (
          <div className="glass-card p-3">
            <div className="label-text mb-2">AQI Category Distribution</div>
            <ResponsiveContainer width="100%" height={180}>
              <BarChart data={chartData} layout="vertical">
                <XAxis type="number" tick={{ fill: '#9ca3af', fontSize: 10 }} />
                <YAxis type="category" dataKey="name" tick={{ fill: '#9ca3af', fontSize: 10 }} width={80} />
                <Tooltip
                  contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: 8 }}
                  formatter={(v) => [`${v} cells`, 'Count']}
                />
                <Bar dataKey="count">
                  {chartData.map((entry, i) => (
                    <Cell key={i} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}

        {/* Selected location info */}
        {locationAQI && (
          <div className="glass-card p-4">
            <div className="label-text mb-3">Selected Location</div>
            <div
              className="text-3xl font-bold mb-1"
              style={{ color: getAQIColor(locationAQI.aqi_category) }}
            >
              {locationAQI.aqi ?? '—'}
            </div>
            <div className="text-sm font-medium mb-3">{locationAQI.aqi_category}</div>

            <div className="grid grid-cols-2 gap-2 text-xs">
              <div>
                <div className="text-gray-500">PM2.5</div>
                <div className="text-white font-mono">{locationAQI.pm25_predicted?.toFixed(1)} μg/m³</div>
              </div>
              <div>
                <div className="text-gray-500">Uncertainty</div>
                <div className="text-white font-mono">±{locationAQI.pm25_uncertainty?.toFixed(1)} μg/m³</div>
              </div>
              <div>
                <div className="text-gray-500">Model</div>
                <div className="text-white">{locationAQI.model_name}</div>
              </div>
              <div>
                <div className="text-gray-500">Confidence</div>
                <div className="text-white">{locationAQI.confidence}</div>
              </div>
              <div className="col-span-2">
                <div className="text-gray-500">Coordinates</div>
                <div className="text-white font-mono">
                  {locationAQI.latitude.toFixed(2)}°N, {locationAQI.longitude.toFixed(2)}°E
                </div>
              </div>
            </div>

            <div className="mt-3 text-xs text-gray-500 border-t border-gray-700 pt-2">
              {locationAQI.scientific_disclaimer}
            </div>
          </div>
        )}

        {!selectedLocation && (
          <div className="glass-card p-3 text-center text-gray-500 text-sm">
            Click on the map to inspect a grid cell
          </div>
        )}
      </div>

      {/* Map */}
      <div className="flex-1 glass-card overflow-hidden relative">
        {isLoading && (
          <div className="absolute inset-0 flex items-center justify-center bg-gray-950/80 z-10">
            <div className="text-gray-400">Loading AQI data…</div>
          </div>
        )}
        <IndiaMap
          aqiCells={aqiMap?.cells ?? []}
          selectedLocation={selectedLocation}
          onLocationClick={(lat, lon) => setSelectedLocation({ lat, lon })}
          showLayers={{ aqi: true }}
        />
      </div>
    </div>
  )
}
