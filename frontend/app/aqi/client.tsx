'use client'
import { useState } from 'react'
import { useAQIMap, useAQILocation } from '@/lib/hooks'
import { MapWrapper } from '@/components/MapWrapper'
import { AQIGauge } from '@/components/AQIGauge'
import { getAQIColor } from '@/lib/types'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell,
} from 'recharts'

export function AQIClient() {
  const [selectedLocation, setSelectedLocation] = useState<{ lat: number; lon: number } | null>(null)
  const { data: aqiMap, isLoading } = useAQIMap()
  const { data: locationAQI } = useAQILocation(
    selectedLocation?.lat ?? 0,
    selectedLocation?.lon ?? 0,
  )

  const categoryDist = (aqiMap?.cells ?? []).reduce((acc, cell) => {
    const cat = cell.aqi_category || 'Unknown'
    acc[cat] = (acc[cat] || 0) + 1
    return acc
  }, {} as Record<string, number>)

  const chartData = Object.entries(categoryDist)
    .sort(([a], [b]) => {
      const order = ['Good', 'Satisfactory', 'Moderate', 'Poor', 'Very Poor', 'Severe', 'Unknown']
      return order.indexOf(a) - order.indexOf(b)
    })
    .map(([name, count]) => ({ name, count, fill: getAQIColor(name) }))

  return (
    <div className="h-screen flex gap-4 p-4 overflow-hidden">
      {/* Sidebar */}
      <div className="w-72 flex flex-col gap-3 shrink-0 overflow-y-auto">
        <div className="glass-card p-4">
          <h1 className="text-sm font-bold text-white mb-1">AQI Analysis</h1>
          <p className="text-[11px] text-slate-500">
            Click on the map to inspect PM2.5/AQI at any grid cell.
            Predictions from {aqiMap?.data_mode === 'demo' ? 'demo' : 'production'} pipeline.
          </p>
        </div>

        {/* Grid coverage */}
        <div className="glass-card p-3">
          <div className="label-text mb-1">Grid Coverage</div>
          <div className="text-2xl font-extrabold text-white mono">{aqiMap?.total_cells ?? 0}</div>
          <div className="text-[11px] text-slate-600 mt-0.5">cells with predictions</div>
          <div className="text-[11px] text-slate-600 mt-1">
            Resolution: {aqiMap?.resolution ?? 0.1}° × {aqiMap?.resolution ?? 0.1}° (~11km)
          </div>
        </div>

        {/* Category distribution */}
        {chartData.length > 0 && (
          <div className="glass-card p-3">
            <div className="label-text mb-2">AQI Category Distribution</div>
            <ResponsiveContainer width="100%" height={160}>
              <BarChart data={chartData} layout="vertical">
                <XAxis type="number" tick={{ fill: '#64748b', fontSize: 9 }} />
                <YAxis type="category" dataKey="name" tick={{ fill: '#64748b', fontSize: 9 }} width={72} />
                <Tooltip
                  contentStyle={{ background: '#0D1526', border: '1px solid rgba(0,212,255,0.2)', borderRadius: 8, color: '#e2e8f0' }}
                  formatter={(v) => [`${v} cells`, 'Count']}
                />
                <Bar dataKey="count" radius={[0, 4, 4, 0]}>
                  {chartData.map((entry, i) => (
                    <Cell key={i} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}

        {/* Selected location */}
        {locationAQI ? (
          <div className="glass-card p-4 animate-fade-in">
            <div className="label-text mb-3">Selected Location</div>
            {/* Gauge */}
            <div className="flex justify-center mb-2">
              <AQIGauge aqi={locationAQI.aqi} size={160} />
            </div>

            <div className="grid grid-cols-2 gap-2 text-[11px] mt-2">
              <div>
                <div className="text-slate-500">PM2.5</div>
                <div className="text-white mono font-semibold">{locationAQI.pm25_predicted?.toFixed(1)} μg/m³</div>
              </div>
              <div>
                <div className="text-slate-500">Uncertainty</div>
                <div className="text-white mono">±{locationAQI.pm25_uncertainty?.toFixed(1)} μg/m³</div>
              </div>
              <div>
                <div className="text-slate-500">Model</div>
                <div className="text-white">{locationAQI.model_name}</div>
              </div>
              <div>
                <div className="text-slate-500">Confidence</div>
                <div className="text-white">{locationAQI.confidence}</div>
              </div>
              <div className="col-span-2">
                <div className="text-slate-500">Coordinates</div>
                <div className="text-white mono">
                  {locationAQI.latitude.toFixed(2)}°N, {locationAQI.longitude.toFixed(2)}°E
                </div>
              </div>
            </div>

            <div className="mt-3 text-[10px] text-slate-600 border-t border-white/5 pt-2">
              {locationAQI.scientific_disclaimer}
            </div>
          </div>
        ) : (
          <div className="glass-card p-4 text-center text-slate-600 text-sm">
            <div className="text-2xl mb-2">📍</div>
            Click on the map to inspect a grid cell
          </div>
        )}

        {isLoading && (
          <div className="glass-card p-3 flex items-center gap-2 text-slate-500 text-sm">
            <div className="w-4 h-4 border-2 border-cyan-500/30 border-t-cyan-400 rounded-full animate-spin" />
            Loading AQI data…
          </div>
        )}
      </div>

      {/* Map */}
      <div className="flex-1 glass-card overflow-hidden">
        <MapWrapper
          aqiCells={aqiMap?.cells ?? []}
          selectedLocation={selectedLocation}
          onLocationClick={(lat, lon) => setSelectedLocation({ lat, lon })}
          showLayers={{ aqi: true }}
        />
      </div>
    </div>
  )
}
