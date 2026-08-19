/**
 * Model Performance comparison page.
 */
import { useModels } from '../hooks/useData'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, Legend, ResponsiveContainer,
  RadarChart, PolarGrid, PolarAngleAxis, Radar,
} from 'recharts'
import type { ModelMetrics } from '../types'

function MetricCard({ label, value, unit, isProduction }: {
  label: string; value: number | null; unit?: string; isProduction?: boolean
}) {
  return (
    <div className={`glass-card p-3 ${isProduction ? 'border-green-500/30' : ''}`}>
      <div className="label-text mb-1">{label}</div>
      <div className="text-xl font-bold text-white font-mono">
        {value !== null ? value.toFixed(3) : '—'}
        {unit && <span className="text-xs text-gray-400 ml-1">{unit}</span>}
      </div>
    </div>
  )
}

function ModelCard({ model }: { model: ModelMetrics }) {
  const color = model.is_production ? '#22c55e' : '#6b7280'

  return (
    <div className={`glass-card p-4 ${model.is_production ? 'border-green-500/30' : ''}`}>
      <div className="flex items-center justify-between mb-3">
        <div className="font-bold text-white">{model.model_name}</div>
        {model.is_production && (
          <span className="text-xs bg-green-500/20 text-green-400 border border-green-500/30 px-2 py-0.5 rounded-full">
            PRODUCTION
          </span>
        )}
      </div>
      <div className="text-xs text-gray-500 mb-3">v{model.model_version}</div>

      <div className="grid grid-cols-2 gap-2 text-xs">
        <div>
          <div className="text-gray-500">MAE</div>
          <div className="text-white font-mono">{model.mae?.toFixed(2) ?? '—'} μg/m³</div>
        </div>
        <div>
          <div className="text-gray-500">RMSE</div>
          <div className="text-white font-mono">{model.rmse?.toFixed(2) ?? '—'} μg/m³</div>
        </div>
        <div>
          <div className="text-gray-500">R²</div>
          <div className="font-mono" style={{ color }}>
            {model.r2?.toFixed(4) ?? '—'}
          </div>
        </div>
        <div>
          <div className="text-gray-500">Correlation</div>
          <div className="text-white font-mono">{model.correlation?.toFixed(4) ?? '—'}</div>
        </div>
        <div>
          <div className="text-gray-500">Bias</div>
          <div className={`font-mono ${(model.bias ?? 0) > 0 ? 'text-orange-400' : 'text-blue-400'}`}>
            {model.bias !== null ? `${model.bias > 0 ? '+' : ''}${model.bias.toFixed(2)}` : '—'} μg/m³
          </div>
        </div>
        <div>
          <div className="text-gray-500">Trained</div>
          <div className="text-white">
            {model.trained_at ? new Date(model.trained_at).toLocaleDateString() : '—'}
          </div>
        </div>
      </div>

      {model.notes && (
        <div className="mt-2 text-xs text-gray-500 border-t border-gray-700 pt-2">
          {model.notes}
        </div>
      )}
    </div>
  )
}

export function ModelsPage() {
  const { data: modelData, isLoading } = useModels()

  if (isLoading) {
    return (
      <div className="h-[calc(100vh-60px)] flex items-center justify-center text-gray-500">
        Loading model data…
      </div>
    )
  }

  if (!modelData) {
    return (
      <div className="h-[calc(100vh-60px)] flex items-center justify-center text-gray-500">
        No model data available
      </div>
    )
  }

  const models = modelData.models

  // Comparison chart data
  const comparisonData = [
    { metric: 'R²', ...Object.fromEntries(models.map(m => [m.model_name, m.r2 ?? 0])) },
    { metric: 'MAE (÷20)', ...Object.fromEntries(models.map(m => [m.model_name, (m.mae ?? 0) / 20])) },
    { metric: 'Correlation', ...Object.fromEntries(models.map(m => [m.model_name, m.correlation ?? 0])) },
  ]

  // Feature importance chart
  const featData = modelData.feature_importance
    ? Object.entries(modelData.feature_importance)
        .sort(([, a], [, b]) => b - a)
        .map(([name, value]) => ({ name, value: Math.round(value * 100) }))
    : []

  const MODEL_COLORS = ['#3b82f6', '#f59e0b', '#10b981']

  return (
    <div className="h-[calc(100vh-60px)] overflow-y-auto p-4">
      <div className="max-w-6xl mx-auto space-y-4">
        {/* Header */}
        <div className="glass-card p-4">
          <div className="text-sm font-bold text-white mb-1">Model Performance Comparison</div>
          <div className="text-xs text-gray-400">{modelData.selection_basis}</div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          {models.map(m => <ModelCard key={m.model_name} model={m} />)}
        </div>

        {/* Comparison chart */}
        <div className="glass-card p-4">
          <div className="label-text mb-3">Model Comparison (Temporal Holdout Validation)</div>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={comparisonData}>
              <XAxis dataKey="metric" tick={{ fill: '#9ca3af', fontSize: 12 }} />
              <YAxis tick={{ fill: '#9ca3af', fontSize: 12 }} domain={[0, 1]} />
              <Tooltip
                contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: 8 }}
              />
              <Legend wrapperStyle={{ color: '#9ca3af' }} />
              {models.map((m, i) => (
                <Bar key={m.model_name} dataKey={m.model_name} fill={MODEL_COLORS[i]} radius={[4, 4, 0, 0]} />
              ))}
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Feature importance */}
        {featData.length > 0 && (
          <div className="glass-card p-4">
            <div className="label-text mb-3">Feature Importance (XGBoost Production Model)</div>
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={featData} layout="vertical">
                <XAxis type="number" tick={{ fill: '#9ca3af', fontSize: 10 }} unit="%" />
                <YAxis type="category" dataKey="name" tick={{ fill: '#9ca3af', fontSize: 11 }} width={160} />
                <Tooltip
                  contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: 8 }}
                  formatter={(v) => [`${v}%`, 'Importance']}
                />
                <Bar dataKey="value" fill="#3b82f6" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
            <div className="text-xs text-gray-500 mt-2">
              Boundary layer height and AOD are the strongest predictors of surface PM2.5,
              consistent with aerosol vertical mixing dynamics.
            </div>
          </div>
        )}

        {/* Methodology note */}
        <div className="glass-card p-4 border-amber-800/30">
          <div className="label-text mb-2">Validation Methodology</div>
          <div className="text-xs text-gray-400 space-y-1">
            <p>• <strong>Temporal holdout:</strong> Last 20% of day-of-year as test set. No temporal leakage.</p>
            <p>• <strong>Target:</strong> CPCB measured surface PM2.5 (μg/m³). Ground truth, not synthetic.</p>
            <p>• <strong>Features:</strong> AOD, HCHO, NO2, meteorology (ERA5), fire (FIRMS). PM2.5 never used as input.</p>
            <p>• <strong>Production selection:</strong> Highest R² on temporal holdout determines production model.</p>
            <p>• <strong>CNN-LSTM:</strong> Conv1D + LSTM on 7-day sequences. Pseudo-sequences from tabular data in demo mode;
              in production uses full spatial grid sequences.</p>
          </div>
        </div>
      </div>
    </div>
  )
}
