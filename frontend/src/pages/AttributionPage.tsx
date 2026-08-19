/**
 * Source Attribution page - investigate pollution origins.
 */
import { useState } from 'react'
import { useAttribution } from '../hooks/useData'
import { IndiaMap } from '../maps/IndiaMap'
import type { SourceAttribution } from '../types'
import { RadarChart, PolarGrid, PolarAngleAxis, Radar, ResponsiveContainer, Tooltip } from 'recharts'

function ConfidenceBadge({ confidence }: { confidence: string }) {
  const colors = {
    High: 'bg-green-500/20 text-green-400 border-green-500/30',
    Moderate: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
    Low: 'bg-gray-500/20 text-gray-400 border-gray-500/30',
  }
  return (
    <span className={`text-xs px-2 py-0.5 rounded-full border font-medium ${colors[confidence as keyof typeof colors] || colors.Low}`}>
      {confidence}
    </span>
  )
}

function EvidenceRadar({ evidence }: { evidence: SourceAttribution['evidence'] }) {
  const data = [
    { subject: 'HCHO', value: Math.round(evidence.hcho * 100) },
    { subject: 'Fire', value: Math.round(evidence.fire * 100) },
    { subject: 'Wind', value: Math.round(evidence.wind_alignment * 100) },
    { subject: 'Temporal', value: Math.round(evidence.temporal_alignment * 100) },
    { subject: 'Ground', value: Math.round(evidence.ground_observation * 100) },
  ]
  return (
    <ResponsiveContainer width="100%" height={160}>
      <RadarChart data={data}>
        <PolarGrid stroke="#374151" />
        <PolarAngleAxis dataKey="subject" tick={{ fill: '#9ca3af', fontSize: 10 }} />
        <Radar dataKey="value" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.3} />
        <Tooltip
          contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: 8 }}
          formatter={(v) => [`${v}%`, 'Score']}
        />
      </RadarChart>
    </ResponsiveContainer>
  )
}

export function AttributionPage() {
  const [destLat, setDestLat] = useState<number>(28.6)
  const [destLon, setDestLon] = useState<number>(77.2)
  const [inputLat, setInputLat] = useState('28.6')
  const [inputLon, setInputLon] = useState('77.2')
  const [selectedCandidate, setSelectedCandidate] = useState<SourceAttribution | null>(null)
  const [runQuery, setRunQuery] = useState(true)

  const { data: attribution, isLoading, error } = useAttribution(
    runQuery ? { dest_lat: destLat, dest_lon: destLon } : undefined
  )

  const handleSearch = () => {
    setDestLat(parseFloat(inputLat))
    setDestLon(parseFloat(inputLon))
    setSelectedCandidate(null)
    setRunQuery(true)
  }

  return (
    <div className="h-[calc(100vh-60px)] flex gap-4 p-4">
      {/* Sidebar */}
      <div className="w-96 flex flex-col gap-3 shrink-0 overflow-y-auto">
        <div className="glass-card p-4">
          <div className="text-sm font-bold text-white mb-2">Source Attribution</div>
          <div className="text-xs text-gray-400 mb-3">
            Select a destination. The system identifies candidate source regions based on
            HCHO, fire activity, wind alignment, and ground observations.
          </div>

          {/* Destination input */}
          <div className="flex gap-2 mb-2">
            <div className="flex-1">
              <label className="label-text mb-1 block">Destination Lat</label>
              <input
                type="number"
                value={inputLat}
                onChange={e => setInputLat(e.target.value)}
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white"
                step="0.1"
              />
            </div>
            <div className="flex-1">
              <label className="label-text mb-1 block">Destination Lon</label>
              <input
                type="number"
                value={inputLon}
                onChange={e => setInputLon(e.target.value)}
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white"
                step="0.1"
              />
            </div>
          </div>
          <button onClick={handleSearch} className="btn-primary w-full">
            Run Attribution
          </button>
        </div>

        {/* Results */}
        {isLoading && (
          <div className="glass-card p-4 text-center text-gray-500 text-sm">Computing attribution…</div>
        )}

        {error && (
          <div className="glass-card p-4 text-center text-red-400 text-sm">
            Attribution failed. Ensure data is available for the selected location.
          </div>
        )}

        {attribution && (
          <>
            <div className="glass-card p-3">
              <div className="label-text mb-1">Methodology</div>
              <div className="text-xs text-gray-400">{attribution.methodology}</div>
            </div>

            <div className="label-text">Candidate Sources (ranked)</div>
            {attribution.candidates.map(c => (
              <button
                key={c.rank}
                onClick={() => setSelectedCandidate(c === selectedCandidate ? null : c)}
                className={`w-full text-left glass-card p-3 transition-all ${
                  selectedCandidate?.rank === c.rank ? 'border-blue-500/50 bg-blue-900/20' : 'hover:bg-gray-800/50'
                }`}
              >
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs text-gray-500">#{c.rank}</span>
                  <ConfidenceBadge confidence={c.confidence} />
                </div>
                <div className="text-xs text-gray-300 mb-1 font-mono">{c.source_region}</div>
                <div className="flex items-center gap-2">
                  <div className="flex-1 bg-gray-700 rounded-full h-1.5">
                    <div
                      className="bg-blue-500 h-1.5 rounded-full"
                      style={{ width: `${c.likelihood_score * 100}%` }}
                    />
                  </div>
                  <span className="text-xs font-mono text-blue-400">
                    {(c.likelihood_score * 100).toFixed(0)}%
                  </span>
                </div>
              </button>
            ))}
          </>
        )}

        {/* Selected detail */}
        {selectedCandidate && (
          <div className="glass-card p-4 border-blue-500/30">
            <div className="label-text mb-2">Evidence Breakdown</div>
            <EvidenceRadar evidence={selectedCandidate.evidence} />

            <div className="space-y-1.5 text-xs mt-2">
              {Object.entries(selectedCandidate.evidence).map(([key, val]) => (
                <div key={key} className="flex items-center gap-2">
                  <span className="text-gray-500 w-24 capitalize">{key.replace('_', ' ')}</span>
                  <div className="flex-1 bg-gray-700 rounded-full h-1">
                    <div className="bg-blue-400 h-1 rounded-full" style={{ width: `${(val as number) * 100}%` }} />
                  </div>
                  <span className="text-gray-300 w-8 text-right">{((val as number) * 100).toFixed(0)}%</span>
                </div>
              ))}
            </div>

            {selectedCandidate.fire_association && (
              <div className="mt-2 text-xs text-orange-400">
                {selectedCandidate.fire_association}
              </div>
            )}

            <div className="mt-2 text-xs text-gray-500 border-t border-gray-700 pt-2">
              {selectedCandidate.scientific_note}
            </div>
          </div>
        )}
      </div>

      {/* Map */}
      <div className="flex-1 glass-card overflow-hidden">
        <IndiaMap
          selectedLocation={{ lat: destLat, lon: destLon }}
          transport={selectedCandidate?.transport ?? null}
          showLayers={{ aqi: false, hcho: false, fires: false, transport: true }}
        />
      </div>
    </div>
  )
}
