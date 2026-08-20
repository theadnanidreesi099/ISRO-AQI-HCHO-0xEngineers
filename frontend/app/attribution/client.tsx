'use client'
import { useState } from 'react'
import { useAttribution } from '@/lib/hooks'
import { MapWrapper } from '@/components/MapWrapper'
import type { SourceAttribution } from '@/lib/types'
import { RadarChart, PolarGrid, PolarAngleAxis, Radar, ResponsiveContainer, Tooltip } from 'recharts'

function ConfidenceBadge({ confidence }: { confidence: string }) {
  const colors: Record<string, string> = {
    High: '#22c55e', Moderate: '#f59e0b', Low: '#6b7280',
  }
  const c = colors[confidence] ?? '#6b7280'
  return (
    <span className="text-[10px] px-2 py-0.5 rounded-full border font-semibold"
      style={{ color: c, borderColor: `${c}44`, background: `${c}18` }}>
      {confidence}
    </span>
  )
}

export function AttributionClient() {
  const [destLat, setDestLat] = useState(28.6)
  const [destLon, setDestLon] = useState(77.2)
  const [inputLat, setInputLat] = useState('28.6')
  const [inputLon, setInputLon] = useState('77.2')
  const [selected, setSelected] = useState<SourceAttribution | null>(null)
  const [runQuery, setRunQuery] = useState(true)

  const { data: attribution, isLoading, error } = useAttribution(
    runQuery ? { dest_lat: destLat, dest_lon: destLon } : undefined
  )

  const handleSearch = () => {
    setDestLat(parseFloat(inputLat))
    setDestLon(parseFloat(inputLon))
    setSelected(null)
    setRunQuery(true)
  }

  const radarData = selected ? [
    { subject: 'HCHO',     value: Math.round(selected.evidence.hcho * 100) },
    { subject: 'Fire',     value: Math.round(selected.evidence.fire * 100) },
    { subject: 'Wind',     value: Math.round(selected.evidence.wind_alignment * 100) },
    { subject: 'Temporal', value: Math.round(selected.evidence.temporal_alignment * 100) },
    { subject: 'Ground',   value: Math.round(selected.evidence.ground_observation * 100) },
  ] : []

  return (
    <div className="h-screen flex gap-4 p-4 overflow-hidden">
      {/* Sidebar */}
      <div className="w-96 flex flex-col gap-3 shrink-0 overflow-y-auto">
        <div className="glass-card p-4">
          <h1 className="text-sm font-bold text-white mb-1">🔍 Source Attribution</h1>
          <p className="text-[11px] text-slate-400 mb-3">
            Select a destination. Candidate source regions are ranked by multi-evidence scoring:
            HCHO anomaly, fire activity, wind alignment, and ground observations.
          </p>
          <div className="flex gap-2 mb-2">
            <div className="flex-1">
              <label className="label-text mb-1 block">Destination Lat</label>
              <input type="number" value={inputLat} onChange={e => setInputLat(e.target.value)}
                className="input-field" step="0.1" />
            </div>
            <div className="flex-1">
              <label className="label-text mb-1 block">Destination Lon</label>
              <input type="number" value={inputLon} onChange={e => setInputLon(e.target.value)}
                className="input-field" step="0.1" />
            </div>
          </div>
          <button onClick={handleSearch} className="btn-primary w-full">
            Run Attribution Analysis
          </button>
        </div>

        {isLoading && (
          <div className="glass-card p-3 flex items-center gap-2 text-slate-400 text-sm">
            <div className="w-4 h-4 border-2 border-cyan-500/30 border-t-cyan-400 rounded-full animate-spin" />
            Computing attribution…
          </div>
        )}
        {error && (
          <div className="glass-card p-3 text-red-400 text-sm">
            Attribution failed. Ensure data is available for the selected location.
          </div>
        )}

        {attribution && (
          <>
            <div className="glass-card p-3">
              <div className="label-text mb-1">Methodology</div>
              <div className="text-[11px] text-slate-400">{attribution.methodology}</div>
            </div>

            <div className="label-text">Candidate Sources (ranked by likelihood)</div>
            {attribution.candidates.map(c => (
              <button
                key={c.rank}
                onClick={() => setSelected(c === selected ? null : c)}
                className={`w-full text-left glass-card p-3 transition-all ${
                  selected?.rank === c.rank
                    ? 'border-blue-500/50 bg-blue-900/10'
                    : 'hover:bg-white/5'
                }`}
              >
                <div className="flex items-center justify-between mb-1.5">
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] text-slate-600 font-mono">#{c.rank}</span>
                    <ConfidenceBadge confidence={c.confidence} />
                  </div>
                  <span className="text-sm font-bold text-cyan-400 mono">
                    {(c.likelihood_score * 100).toFixed(0)}%
                  </span>
                </div>
                <div className="text-[11px] text-slate-300 mono mb-1.5">{c.source_region}</div>
                <div className="progress-bar">
                  <div className="progress-fill"
                    style={{ width: `${c.likelihood_score * 100}%`, background: 'linear-gradient(90deg, #0066CC, #00D4FF)' }} />
                </div>
              </button>
            ))}
          </>
        )}

        {selected && (
          <div className="glass-card p-4 border-blue-500/20 animate-fade-in">
            <div className="label-text mb-2">Evidence Breakdown</div>
            <ResponsiveContainer width="100%" height={160}>
              <RadarChart data={radarData}>
                <PolarGrid stroke="#1e293b" />
                <PolarAngleAxis dataKey="subject" tick={{ fill: '#64748b', fontSize: 9 }} />
                <Radar dataKey="value" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.25} />
                <Tooltip
                  contentStyle={{ background: '#0D1526', border: '1px solid rgba(59,130,246,0.3)', borderRadius: 8 }}
                  formatter={(v) => [`${v}%`, 'Score']}
                />
              </RadarChart>
            </ResponsiveContainer>

            <div className="space-y-2 text-[11px] mt-2">
              {Object.entries(selected.evidence).map(([key, val]) => (
                <div key={key} className="flex items-center gap-2">
                  <span className="text-slate-500 w-28 capitalize">{key.replace('_', ' ')}</span>
                  <div className="flex-1 progress-bar">
                    <div className="progress-fill"
                      style={{ width: `${(val as number) * 100}%`, background: '#3b82f6' }} />
                  </div>
                  <span className="text-slate-300 mono w-8 text-right">{((val as number) * 100).toFixed(0)}%</span>
                </div>
              ))}
            </div>

            {selected.fire_association && (
              <div className="mt-2 text-[11px] text-orange-400">{selected.fire_association}</div>
            )}
            <div className="mt-2 text-[10px] text-slate-600 border-t border-white/5 pt-2">
              {selected.scientific_note}
            </div>
          </div>
        )}
      </div>

      {/* Map */}
      <div className="flex-1 glass-card overflow-hidden">
        <MapWrapper
          selectedLocation={{ lat: destLat, lon: destLon }}
          transport={selected?.transport ?? null}
          showLayers={{ aqi: false, hcho: false, fires: false, transport: true }}
        />
      </div>
    </div>
  )
}
