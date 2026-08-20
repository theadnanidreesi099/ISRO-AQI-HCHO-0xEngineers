'use client'
import { useDatasetStatus } from '@/lib/hooks'
import type { DataSourceStatus } from '@/lib/types'

const STATUS_CONFIG: Record<string, { icon: string; color: string }> = {
  ok:      { icon: '✅', color: '#22c55e' },
  demo:    { icon: '🔵', color: '#3b82f6' },
  error:   { icon: '❌', color: '#ef4444' },
  warning: { icon: '⚠️', color: '#f59e0b' },
  pending: { icon: '⏳', color: '#64748b' },
}

const PIPELINE_STEPS = [
  'Ingestion', 'Validation', 'Quality Filtering', 'Normalization',
  'CRS Alignment', 'Spatial Regridding', 'Temporal Alignment',
  'Missing Data', 'Feature Engineering', 'Model-Ready Dataset',
]

function SourceCard({ source }: { source: DataSourceStatus }) {
  const cfg = STATUS_CONFIG[source.status] ?? STATUS_CONFIG.pending
  return (
    <div className="glass-card p-4">
      <div className="flex items-start justify-between mb-3">
        <div>
          <div className="font-bold text-white">{source.source}</div>
          <div className="text-[11px] text-slate-500">{source.product || '—'}</div>
        </div>
        <div className="flex items-center gap-1.5 text-sm" style={{ color: cfg.color }}>
          <span>{cfg.icon}</span>
          <span className="capitalize text-[11px] font-semibold">{source.status}</span>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2 text-[11px]">
        <div>
          <div className="text-slate-500">Latest Acquisition</div>
          <div className="text-white">
            {source.latest_acquisition
              ? new Date(source.latest_acquisition).toLocaleDateString()
              : '—'}
          </div>
        </div>
        <div>
          <div className="text-slate-500">Record Count</div>
          <div className="text-white mono">{source.record_count?.toLocaleString() ?? '—'}</div>
        </div>
        {source.coverage_pct !== null && (
          <div className="col-span-2">
            <div className="text-slate-500 mb-1">Coverage</div>
            <div className="flex items-center gap-2">
              <div className="flex-1 progress-bar">
                <div className="progress-fill"
                  style={{ width: `${source.coverage_pct}%`, background: cfg.color }} />
              </div>
              <span className="mono text-white text-[11px]">{source.coverage_pct?.toFixed(0)}%</span>
            </div>
          </div>
        )}
      </div>

      {source.error_message && (
        <div className="mt-2 text-[10px] text-red-400 border-t border-white/5 pt-2">
          {source.error_message}
        </div>
      )}
    </div>
  )
}

export function DataClient() {
  const { data: status, isLoading, dataUpdatedAt } = useDatasetStatus()
  const healthyCount = status?.sources.filter(s => ['ok', 'demo'].includes(s.status)).length ?? 0
  const totalCount = status?.sources.length ?? 0

  return (
    <div className="h-screen overflow-y-auto p-4">
      <div className="max-w-4xl mx-auto space-y-4">
        {/* Header */}
        <div className="glass-card p-5">
          <div className="flex items-center justify-between mb-2">
            <h1 className="text-sm font-bold text-white">📡 Data Source Status</h1>
            {status?.demo_mode && <span className="badge-demo">DEMO MODE</span>}
          </div>
          <div className="flex items-center gap-4 text-sm">
            <div className={`flex items-center gap-2 ${healthyCount === totalCount ? 'text-green-400' : 'text-yellow-400'}`}>
              <div className={`w-2 h-2 rounded-full animate-pulse ${
                healthyCount === totalCount ? 'bg-green-400' : 'bg-yellow-400'
              }`} />
              {healthyCount}/{totalCount} sources operational
            </div>
            {dataUpdatedAt && (
              <div className="text-slate-500 text-[11px]">
                Updated: {new Date(dataUpdatedAt).toLocaleTimeString()}
              </div>
            )}
          </div>
        </div>

        {/* Pipeline flow */}
        <div className="glass-card p-4">
          <div className="label-text mb-3">Data Pipeline Architecture</div>
          <div className="flex flex-wrap gap-2 items-center">
            {PIPELINE_STEPS.map((step, i) => (
              <div key={step} className="flex items-center gap-1.5">
                <div className="bg-slate-800/80 border border-slate-700 px-2.5 py-1 rounded-lg text-[10px] text-slate-300 font-medium">
                  {step}
                </div>
                {i < PIPELINE_STEPS.length - 1 && (
                  <span className="text-slate-600 text-xs">→</span>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Source cards */}
        {isLoading ? (
          <div className="grid grid-cols-2 gap-4">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="glass-card p-4 space-y-2">
                <div className="skeleton h-4 w-1/2" />
                <div className="skeleton h-3 w-3/4" />
                <div className="skeleton h-2 w-full mt-2" />
              </div>
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-4">
            {status?.sources.map(s => (
              <SourceCard key={`${s.source}-${s.product}`} source={s} />
            ))}
          </div>
        )}

        {/* Scientific limitations */}
        <div className="glass-card p-4 border border-amber-900/30">
          <div className="label-text mb-2">Scientific Limitations</div>
          <div className="space-y-1.5 text-[11px] text-slate-400">
            {[
              'Satellite observations measure atmospheric columns, not direct surface concentrations',
              'PM2.5 is estimated via supervised ML against CPCB ground observations',
              'HCHO/fire association is correlative, not causal proof',
              'Wind transport is an approximate trajectory, not a full dispersion simulation',
              'Uncertainty increases where training/observational coverage is sparse',
              'Cloud fraction and satellite quality flags affect data coverage',
              'Spatial resolution (0.1° ≈ 11km) limits sub-city interpretation',
            ].map((l, i) => (
              <div key={i} className="flex gap-2">
                <span className="text-amber-500/60 shrink-0">•</span>
                <span>{l}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Failure handling */}
        <div className="glass-card p-4">
          <div className="label-text mb-2">Failure Handling Policy</div>
          <div className="text-[11px] text-slate-400">
            If any external provider fails: error is recorded in dataset metadata, processing continues
            with available data, and a data-status warning is shown. Real data is never silently
            replaced with fabricated values.
          </div>
        </div>
      </div>
    </div>
  )
}
