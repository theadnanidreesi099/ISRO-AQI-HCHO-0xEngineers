'use client'
import { getAQIColor, getAQICategory } from '@/lib/types'

interface AQIGaugeProps {
  aqi: number | null
  size?: number
}

export function AQIGauge({ aqi, size = 180 }: AQIGaugeProps) {
  const category = aqi !== null ? getAQICategory(aqi) : null
  const color = getAQIColor(category)

  // Semi-circle gauge: 0 AQI = -180° (-π), 500 AQI = 0° (0)
  const clampedAQI = Math.min(500, Math.max(0, aqi ?? 0))
  const angle = -180 + (clampedAQI / 500) * 180
  const cx = size / 2
  const cy = size * 0.6
  const r = size * 0.38

  // Arc path helper
  function polarToXY(deg: number, radius: number) {
    const rad = (deg * Math.PI) / 180
    return {
      x: cx + radius * Math.cos(rad),
      y: cy + radius * Math.sin(rad),
    }
  }

  function arc(startDeg: number, endDeg: number, radius: number) {
    const s = polarToXY(startDeg, radius)
    const e = polarToXY(endDeg, radius)
    const large = endDeg - startDeg > 180 ? 1 : 0
    return `M ${s.x} ${s.y} A ${radius} ${radius} 0 ${large} 1 ${e.x} ${e.y}`
  }

  const trackThick = size * 0.06
  const needle = polarToXY(angle, r * 0.78)

  const segments = [
    { start: -180, end: -144, color: '#00B050' },
    { start: -144, end: -108, color: '#92D050' },
    { start: -108, end: -72,  color: '#FFDD00' },
    { start: -72,  end: -36,  color: '#FF7F00' },
    { start: -36,  end: 0,    color: '#FF0000' },
  ]

  return (
    <div className="flex flex-col items-center">
      <svg width={size} height={size * 0.65} viewBox={`0 0 ${size} ${size * 0.65}`}>
        {/* Background track */}
        <path
          d={arc(-180, 0, r)}
          fill="none"
          stroke="rgba(255,255,255,0.06)"
          strokeWidth={trackThick}
          strokeLinecap="round"
        />
        {/* Color segments */}
        {segments.map(seg => (
          <path
            key={seg.start}
            d={arc(seg.start, seg.end, r)}
            fill="none"
            stroke={seg.color}
            strokeWidth={trackThick * 0.6}
            strokeLinecap="round"
            opacity={0.8}
          />
        ))}
        {/* Active fill */}
        {aqi !== null && (
          <path
            d={arc(-180, angle, r)}
            fill="none"
            stroke={color}
            strokeWidth={trackThick}
            strokeLinecap="round"
            style={{ filter: `drop-shadow(0 0 6px ${color})` }}
          />
        )}
        {/* Needle */}
        {aqi !== null && (
          <>
            <line
              x1={cx} y1={cy}
              x2={needle.x} y2={needle.y}
              stroke={color}
              strokeWidth={2.5}
              strokeLinecap="round"
            />
            <circle cx={cx} cy={cy} r={size * 0.04} fill={color} opacity={0.9} />
          </>
        )}
        {/* Center text */}
        <text x={cx} y={cy + size * 0.02} textAnchor="middle" fill="white"
          fontSize={size * 0.18} fontWeight="800" fontFamily="JetBrains Mono, monospace">
          {aqi ?? '—'}
        </text>
        <text x={cx} y={cy + size * 0.11} textAnchor="middle" fill={color}
          fontSize={size * 0.065} fontWeight="600" fontFamily="Inter, sans-serif">
          {category ?? 'No data'}
        </text>
        {/* Min/Max labels */}
        <text x={size * 0.06} y={cy + size * 0.04} fill="#4b5563" fontSize={size * 0.055}
          fontFamily="JetBrains Mono, monospace">0</text>
        <text x={size * 0.82} y={cy + size * 0.04} fill="#4b5563" fontSize={size * 0.055}
          fontFamily="JetBrains Mono, monospace">500</text>
      </svg>
    </div>
  )
}
