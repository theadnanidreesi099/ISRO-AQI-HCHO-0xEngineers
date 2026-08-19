/**
 * Data Source Status page.
 */
import { useDatasetStatus } from '../hooks/useData'
import type { DataSourceStatus } from '../types'

const STATUS_ICONS: Record<string, string> = {
  ok: '✅',
  demo: '🔵',
  error: '❌',
  warning: '⚠️',
  pending: '⏳',
}

const STATUS_COLORS: Record<string, string> = {
  ok: 'text-green-400',
  demo: 'text-blue-400',
  error: 'text-red-400',
  warning: 'text-yellow-400',
  pending: 'text-gray-400',
}

function DataSourceCard({ source }: { source: DataSourceStatus }) {
  const statusColor = STATUS_COLORS[source.status] || 'text-gray-400'
  const statusIcon = STATUS_ICONS[source.status] || '❓'

  return (
    <div className="glass-card p-4">
      <div className="flex items-start justify-between mb-2">
        <div>
          <div className="font-bold text-white">{source.source}</div>
          <div className="text-xs text-gray-500">{source.product || '—'}</div>
        </div>
        <div className={`flex items-center gap-1 text-sm ${statusColor}`}>
          <span>{statusIcon}</span>
          <span className="capitalize">{source.status}</span>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2 text-xs mt-2">
        <div>
          <div className="text-gray-500">Latest Acquisition</div>
          <div className="text-white">
            {source.latest_acquisition
              ? new Date(source.latest_acquisition).toLocaleDateString()
              : '—'}
          </div>
        </div>
        <div>
          <div className="text-gray-500">Record Count</div>
          <div className="text-white font-mono">
            {source.record_count?.toLocaleString() ?? '—'}
          </div>
        </div>
        {source.coverage_pct !== null && (
          <div className="col-span-2">
            <div className="text-gray-500 mb-1">Coverage</div>
            <div className="flex items-center gap-2">
              <div className="flex-1 bg-gray-700 rounded-full h-1.5">
                <div
                  className="bg-blue-500 h-1.5 rounded-full"
                  style={{ width: `${source.coverage_pct}%` }}
                />
              </div>
              <span className="text-gray-300">{source.coverage_pct?.toFixed(0)}%</span>
            </div>
          </div>
        )}
      </div>

      {source.error_message && (
        <div className="mt-2 text-xs text-red-400 border-t border-gray-700 pt-2">
          {source.error_message}
        </div>
      )}
    </div>
  )
}

export function DataStatusPage() {
  const { data: status, isLoading, dataUpdatedAt } = useDatasetStatus()

  const healthyCount = status?.sources.filter(s => ['ok', 'demo'].includes(s.status)).length ?? 0
  const totalCount = status?.sources.length ?? 0

  return (
    <div className="h-[calc(100vh-60px)] overflow-y-auto p-4">
      <div className="max-w-4xl mx-auto space-y-4">
        {/* Header */}
        <div className="glass-card p-4">
          <div className="flex items-center justify-between mb-2">
            <div className="text-sm font-bold text-white">Data Source Status</div>
            {status?.demo_mode && <span className="badge-demo">DEMO MODE</span>}
          </div>
          <div className="flex items-center gap-4 text-sm">
            <div className={`flex items-center gap-1 ${healthyCount === totalCount ? 'text-green-400' : 'text-yellow-400'}`}>
              <div className={`w-2 h-2 rounded-full ${healthyCount === totalCount ? 'bg-green-400' : 'bg-yellow-400'} animate-pulse`} />
              {healthyCount}/{totalCount} sources operational
            </div>
            {dataUpdatedAt && (
              <div className="text-gray-500 text-xs">
                Updated: {new Date(dataUpdatedAt).toLocaleTimeString()}
              </div>
            )}
          </div>
        </div>

        {/* Architecture note */}
        <div className="glass-card p-4">
          <div className="label-text mb-2">Data Pipeline Architecture</div>
          <div className="flex flex-wrap gap-2 text-xs">
            {['Ingestion', 'Validation', 'Quality Filtering', 'Normalization', 'CRS Norm',
              'Spatial Regridding', 'Temporal Alignment', 'Missing Data Handling',
              'Feature Engineering', 'Model-Ready Dataset'].map((step, i) => (
              <div key={step} className="flex items-center gap-1">
                <span className="bg-gray-800 border border-gray-700 px-2 py-1 rounded text-gray-300">
                  {step}
                </span>
                {i < 9 && <span className="text-gray-600">→</span>}
              </div>
            ))}
          </div>
        </div>

        {/* Source cards */}
        {isLoading ? (
          <div className="text-center text-gray-500 py-8">Loading data status…</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {status?.sources.map(s => (
              <DataSourceCard key={`${s.source}-${s.product}`} source={s} />
            ))}
          </div>
        )}

        {/* Satellite limitations */}
        <div className="glass-card p-4 border-amber-800/30">
          <div className="label-text mb-2">Scientific Limitations</div>
          <div className="text-xs text-gray-400 space-y-1">
            <p>• Satellite observations measure <strong>atmospheric columns</strong>, not direct surface concentrations</p>
            <p>• PM2.5 is <strong>estimated</strong> via supervised ML against CPCB ground observations</p>
            <p>• HCHO/fire association is <strong>correlative</strong>, not causal proof</p>
            <p>• Wind transport is an <strong>approximate trajectory</strong>, not a full dispersion simulation</p>
            <p>• Uncertainty increases where training/observational coverage is sparse</p>
            <p>• Cloud fraction and satellite quality flags affect data coverage</p>
            <p>• Spatial resolution (0.1° ≈ 11km) limits sub-city interpretation</p>
          </div>
        </div>

        {/* Failure handling note */}
        <div className="glass-card p-4">
          <div className="label-text mb-2">Failure Handling Policy</div>
          <div className="text-xs text-gray-400">
            If any external provider fails: error is recorded in dataset metadata, processing continues
            with available data, and a data-status warning is shown. Real data is never silently
            replaced with fabricated values.
          </div>
        </div>
      </div>
    </div>
  )
}
