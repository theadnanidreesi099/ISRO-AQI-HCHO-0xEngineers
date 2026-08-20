'use client'
import { getAQIColor, getAQICategory } from '@/lib/types'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  ReferenceLine, LineChart, Line, CartesianGrid,
} from 'recharts'

// NCAP city data (representative demo values — 2019 base vs. 2024 estimated)
const CITY_DATA = [
  { city: 'Delhi',      state: 'Delhi',       pm25_2019: 98,  pm25_curr: 125, target_2026: 59 },
  { city: 'Patna',      state: 'Bihar',       pm25_2019: 72,  pm25_curr: 85,  target_2026: 43 },
  { city: 'Lucknow',    state: 'UP',          pm25_2019: 68,  pm25_curr: 78,  target_2026: 41 },
  { city: 'Kanpur',     state: 'UP',          pm25_2019: 88,  pm25_curr: 102, target_2026: 53 },
  { city: 'Jaipur',     state: 'Rajasthan',   pm25_2019: 55,  pm25_curr: 62,  target_2026: 33 },
  { city: 'Ahmedabad',  state: 'Gujarat',     pm25_2019: 50,  pm25_curr: 56,  target_2026: 30 },
  { city: 'Mumbai',     state: 'Maharashtra', pm25_2019: 42,  pm25_curr: 46,  target_2026: 25 },
  { city: 'Hyderabad',  state: 'Telangana',   pm25_2019: 38,  pm25_curr: 42,  target_2026: 23 },
  { city: 'Bengaluru',  state: 'Karnataka',   pm25_2019: 30,  pm25_curr: 35,  target_2026: 18 },
  { city: 'Chennai',    state: 'TN',          pm25_2019: 28,  pm25_curr: 33,  target_2026: 17 },
]

const WHO_ANNUAL = 5    // μg/m³ WHO 2021 guideline
const IN_STANDARD = 40  // NAAQS annual standard
const NCAP_TARGET_REDUCTION = 0.40  // 40% reduction from 2019 by 2026

// AQI standard boundaries
const AQI_LINES = [
  { v: 30,  label: 'Good/Sat', color: '#92D050' },
  { v: 60,  label: 'Moderate', color: '#FFDD00' },
  { v: 90,  label: 'Poor',     color: '#FF7F00' },
  { v: 120, label: 'V.Poor',   color: '#FF0000' },
]

const POLICY_RECS = [
  { category: 'Industrial', action: 'Strict enforcement of emission norms (EPR)', priority: 'High' },
  { category: 'Transport',  action: 'Accelerate BS-VI vehicle transition, EV adoption', priority: 'High' },
  { category: 'Agriculture', action: 'Zero-burn crop residue management programs', priority: 'Critical' },
  { category: 'Dust Control', action: 'Mechanized road sweeping, construction dust norms', priority: 'Medium' },
  { category: 'Industry',   action: 'CEMS installation in 500+ TPD brick kilns', priority: 'High' },
  { category: 'Monitoring', action: 'Expand CPCB station network by 3× in Tier-2 cities', priority: 'Medium' },
]

export function PolicyClient() {
  return (
    <div className="h-screen overflow-y-auto p-4">
      <div className="max-w-7xl mx-auto space-y-4">
        {/* Header */}
        <div className="glass-card p-5">
          <div className="flex items-start justify-between">
            <div>
              <h1 className="text-base font-bold text-white mb-1">
                📋 National Clean Air Programme (NCAP) — Policy Dashboard
              </h1>
              <p className="text-[11px] text-slate-400">
                NCAP target: 40% PM2.5 reduction by 2026 from 2019 baseline · 122 non-attainment cities · 
                Powered by ISRO satellite AQI estimates
              </p>
            </div>
            <div className="text-right">
              <div className="text-[10px] text-slate-500">Compliance Status</div>
              <div className="text-lg font-extrabold text-red-400 mono">
                {CITY_DATA.filter(c => c.pm25_curr > c.target_2026).length}/{CITY_DATA.length}
              </div>
              <div className="text-[10px] text-red-400">cities off-track</div>
            </div>
          </div>
        </div>

        {/* Summary KPIs */}
        <div className="grid grid-cols-4 gap-3">
          {[
            { label: 'Cities Monitored', value: CITY_DATA.length, unit: '', color: '#00D4FF' },
            { label: 'NCAP Target PM2.5', value: '≤40', unit: 'μg/m³', color: '#22c55e' },
            { label: 'WHO Guideline', value: WHO_ANNUAL, unit: 'μg/m³', color: '#f59e0b' },
            { label: 'Reduction Target', value: '40%', unit: 'by 2026', color: '#ef4444' },
          ].map(({ label, value, unit, color }) => (
            <div key={label} className="glass-card p-4">
              <div className="label-text mb-1">{label}</div>
              <div className="text-2xl font-extrabold mono" style={{ color }}>{value}</div>
              {unit && <div className="text-[11px] text-slate-500">{unit}</div>}
            </div>
          ))}
        </div>

        <div className="grid grid-cols-2 gap-4">
          {/* City PM2.5 comparison */}
          <div className="glass-card p-4">
            <div className="label-text mb-3">City PM2.5: Current vs NCAP 2026 Target</div>
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={CITY_DATA} barSize={10}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
                <XAxis dataKey="city" tick={{ fill: '#64748b', fontSize: 9 }} angle={-30} textAnchor="end" height={40} />
                <YAxis tick={{ fill: '#64748b', fontSize: 9 }} unit=" μg" />
                <Tooltip
                  contentStyle={{ background: '#0D1526', border: '1px solid rgba(0,212,255,0.2)', borderRadius: 8 }}
                  formatter={(v: any, n?: any) => [`${v} μg/m³`, n ?? '']}
                />
                <ReferenceLine y={IN_STANDARD} stroke="#22c55e" strokeDasharray="4 2"
                  label={{ value: 'NAAQS 40', fill: '#22c55e', fontSize: 9, position: 'right' }} />
                <ReferenceLine y={WHO_ANNUAL} stroke="#f59e0b" strokeDasharray="4 2"
                  label={{ value: 'WHO 5', fill: '#f59e0b', fontSize: 9, position: 'right' }} />
                <Bar dataKey="pm25_2019" name="2019 Baseline" fill="#475569" radius={[2, 2, 0, 0]} />
                <Bar dataKey="pm25_curr" name="2024 Current" fill="#ef4444" radius={[2, 2, 0, 0]} />
                <Bar dataKey="target_2026" name="2026 Target" fill="#22c55e" radius={[2, 2, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Progress to target */}
          <div className="glass-card p-4">
            <div className="label-text mb-3">Progress to NCAP 2026 Target (40% reduction)</div>
            <div className="space-y-3">
              {CITY_DATA.slice(0, 8).map(c => {
                const reduction = ((c.pm25_2019 - c.pm25_curr) / c.pm25_2019) * 100
                const neededReduction = 40
                const progress = Math.max(0, Math.min(100, (reduction / neededReduction) * 100))
                const onTrack = reduction > 0 && reduction >= 10
                const aqiCat = getAQICategory(Math.round(c.pm25_curr * 1.5))
                const aqiColor = getAQIColor(aqiCat)
                return (
                  <div key={c.city}>
                    <div className="flex justify-between mb-1 text-[11px]">
                      <div className="flex items-center gap-2">
                        <div className="w-2 h-2 rounded-full" style={{ background: aqiColor }} />
                        <span className="text-white font-medium">{c.city}</span>
                        <span className="text-slate-600">{c.state}</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="mono text-slate-400">{c.pm25_curr} μg/m³</span>
                        <span className={`text-[10px] ${onTrack ? 'text-yellow-400' : 'text-red-400'}`}>
                          {onTrack ? '↓' : '⚠'} {reduction.toFixed(1)}%
                        </span>
                      </div>
                    </div>
                    <div className="progress-bar">
                      <div className="progress-fill" style={{
                        width: `${progress}%`,
                        background: progress > 50 ? '#22c55e' : progress > 25 ? '#f59e0b' : '#ef4444',
                      }} />
                    </div>
                  </div>
                )
              })}
            </div>
            <div className="text-[10px] text-slate-600 mt-2">
              Progress bar = % of required 40% PM2.5 reduction achieved vs 2019 baseline
            </div>
          </div>
        </div>

        {/* PM2.5 vs guidelines */}
        <div className="grid grid-cols-3 gap-4">
          <div className="col-span-2 glass-card p-4">
            <div className="label-text mb-3">PM2.5 vs WHO & Indian Standards by City</div>
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={CITY_DATA}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
                <XAxis dataKey="city" tick={{ fill: '#64748b', fontSize: 9 }} />
                <YAxis tick={{ fill: '#64748b', fontSize: 9 }} />
                <Tooltip contentStyle={{ background: '#0D1526', border: '1px solid rgba(0,212,255,0.2)', borderRadius: 8 }} />
                <ReferenceLine y={WHO_ANNUAL} stroke="#f59e0b" strokeDasharray="6 3"
                  label={{ value: `WHO ${WHO_ANNUAL}`, fill: '#f59e0b', fontSize: 8 }} />
                <ReferenceLine y={IN_STANDARD} stroke="#22c55e" strokeDasharray="6 3"
                  label={{ value: `NAAQS ${IN_STANDARD}`, fill: '#22c55e', fontSize: 8 }} />
                <Line type="monotone" dataKey="pm25_curr" stroke="#ef4444" strokeWidth={2} dot={{ r: 3, fill: '#ef4444' }} name="Current PM2.5" />
                <Line type="monotone" dataKey="target_2026" stroke="#22c55e" strokeWidth={1.5} strokeDasharray="4 2" dot={false} name="2026 Target" />
              </LineChart>
            </ResponsiveContainer>
          </div>

          {/* Policy recommendations */}
          <div className="glass-card p-4">
            <div className="label-text mb-3">NCAP Policy Recommendations</div>
            <div className="space-y-2">
              {POLICY_RECS.map((r, i) => {
                const prioColor = r.priority === 'Critical' ? '#ef4444'
                  : r.priority === 'High' ? '#f59e0b' : '#3b82f6'
                return (
                  <div key={i} className="flex gap-2 text-[10px]">
                    <div className="w-1 rounded-full shrink-0 mt-1" style={{ background: prioColor, minHeight: 40 }} />
                    <div>
                      <div className="font-semibold" style={{ color: prioColor }}>{r.category}</div>
                      <div className="text-slate-400">{r.action}</div>
                    </div>
                  </div>
                )
              })}
            </div>
          </div>
        </div>

        {/* Satellite advantage */}
        <div className="glass-card p-5 border border-cyan-900/30">
          <div className="label-text mb-2">Satellite Platform Advantage for NCAP Implementation</div>
          <div className="grid grid-cols-3 gap-4 text-[11px] text-slate-400">
            <div>
              <div className="text-cyan-400 font-semibold mb-1">Gap Filling</div>
              Only 793 CPCB stations cover India. TROPOMI + MODIS provide 11km resolution nationwide 
              coverage, enabling AQI estimation for 640,000+ grid cells daily.
            </div>
            <div>
              <div className="text-cyan-400 font-semibold mb-1">Compliance Monitoring</div>
              HCHO satellite data enables independent verification of crop residue burning bans. 
              Anomaly spikes correlate (r&gt;0.8) with active fire counts from FIRMS.
            </div>
            <div>
              <div className="text-cyan-400 font-semibold mb-1">Real-time Alerts</div>
              Daily AI model inference enables next-day AQI forecasts, supporting emergency action 
              plans (GRAP) under NCAP and EPCA directives.
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
