'use client'
import { useEffect, useRef, useState } from 'react'
import { Card, CardContent } from "@/components/ui/card"

interface StatKPICardProps {
  label: string
  value: number | string | null
  unit?: string
  sub?: string
  color?: string
  icon?: string
  trend?: 'up' | 'down' | 'neutral'
}

export function StatKPICard({ label, value, unit, sub, color = '#06b6d4', icon, trend }: StatKPICardProps) {
  const [display, setDisplay] = useState<number | string | null>(null)
  const prevValue = useRef<number | null>(null)

  useEffect(() => {
    if (value === null || value === undefined) { setDisplay(null); return }
    if (typeof value === 'string') { setDisplay(value); return }
    // Count-up animation
    const target = value
    const start = prevValue.current ?? 0
    const duration = 800
    const startTime = performance.now()
    const tick = (now: number) => {
      const elapsed = now - startTime
      const progress = Math.min(elapsed / duration, 1)
      const eased = 1 - Math.pow(1 - progress, 3)
      setDisplay(Math.round(start + (target - start) * eased))
      if (progress < 1) requestAnimationFrame(tick)
      else prevValue.current = target
    }
    requestAnimationFrame(tick)
  }, [value])

  const trendIcon = trend === 'up' ? '↑' : trend === 'down' ? '↓' : null
  const trendColor = trend === 'up' ? '#ef4444' : trend === 'down' ? '#10b981' : '#64748b'

  return (
    <Card className="glass-card border-none bg-white/[0.02] shadow-none group hover:bg-white/[0.04] transition-colors relative overflow-hidden">
      {/* Accent glow line at the top */}
      <div 
        className="absolute top-0 left-0 w-full h-[2px] opacity-50 group-hover:opacity-100 transition-opacity" 
        style={{ background: `linear-gradient(90deg, ${color}, transparent)` }} 
      />
      
      <CardContent className="p-4 flex flex-col justify-between h-full relative z-10">
        <div>
          <div className="flex items-center justify-between mb-1">
            <div className="text-[11px] font-bold tracking-wider text-white/50 uppercase">{label}</div>
            {icon && <span className="text-white/40">{icon}</span>}
          </div>
          
          <div className="flex items-baseline gap-1.5 mt-1">
            <span className="text-2xl font-bold tracking-tight text-white font-mono" style={{ textShadow: `0 0 20px ${color}40` }}>
              {display ?? '—'}
            </span>
            {unit && <span className="text-xs font-semibold text-white/40">{unit}</span>}
            {trendIcon && (
              <span className="text-xs font-bold ml-1" style={{ color: trendColor }}>
                {trendIcon}
              </span>
            )}
          </div>
        </div>
        
        {sub && (
          <div className="text-[10px] font-medium tracking-wide text-white/30 uppercase mt-3 pt-3 border-t border-white/5">
            {sub}
          </div>
        )}
      </CardContent>
    </Card>
  )
}
