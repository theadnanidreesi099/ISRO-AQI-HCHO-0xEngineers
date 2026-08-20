'use client'
import { useModels } from '@/lib/hooks'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, Legend, ResponsiveContainer,
} from 'recharts'
import type { ModelMetrics } from '@/lib/types'

const MODEL_COLORS = ['#3b82f6', '#f59e0b', '#10b981']

const ARCH_LABELS: Record<string, { tag: string; desc: string }> = {
  RandomForest:       { tag: 'RF',   desc: 'Ensemble of 100 decision trees. Baseline.' },
  XGBoost:            { tag: 'XGB',  desc: 'Gradient boosting. Best temporal R². Production.' },
  'CNN-LSTM':         { tag: 'CNN',  desc: 'Conv1D + LSTM on 7-day sequences.' },
  'Attention-BiLSTM': { tag: 'ATT',  desc: 'Bidirectional LSTM with self-attention.' },
}

function ModelCard({ model, color }: { model: ModelMetrics; color: string }) {
  const arch = ARCH_LABELS[model.model_name] ?? { tag: 'ML', desc: '' }
  return (
    <div className={`glass-card p-4 ${model.is_production ? 'border border-green-500/30' : ''} animate-fade-in`}>
      <div className="flex items-start justify-between mb-2">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg flex items-center justify-center text-[10px] font-bold mono shrink-0"
            style={{ background: `${color}22`, color, border: `1px solid ${color}44` }}>
            {arch.tag}
          </div>
          <div>
            <div className="font-bold text-white text-sm">{model.model_name}</div>
            <div className="text-[10px] text-slate-500">v{model.model_version}</div>
          </div>
        </div>
        {model.is_production && (
          <span className="text-[10px] bg-green-500/15 text-green-400 border border-green-500/30 px-2 py-0.5 rounded-full font-bold">
            PRODUCTION
          </span>
        )}
      </div>

      <div className="text-[10px] text-slate-500 mb-3">{arch.desc}</div>

      <div className="grid grid-cols-2 gap-2 text-[11px]">
        {[
          ['R²',          model.r2?.toFixed(4)],
          ['MAE',         model.mae ? `${model.mae.toFixed(2)} μg/m³` : null],
          ['RMSE',        model.rmse ? `${model.rmse.toFixed(2)} μg/m³` : null],
          ['Correlation', model.correlation?.toFixed(4)],
          ['Bias',        model.bias !== null ? `${model.bias > 0 ? '+' : ''}${model.bias?.toFixed(2)} μg/m³` : null],
          ['Trained',     model.trained_at ? new Date(model.trained_at).toLocaleDateString() : null],
        ].map(([k, v]) => (
          <div key={k}>
            <div className="text-slate-600">{k}</div>
            <div className="mono font-semibold" style={{ color: k === 'R²' ? color : '#f1f5f9' }}>{v ?? '—'}</div>
          </div>
        ))}
      </div>

      <div className="mt-3">
        <div className="flex justify-between text-[10px] mb-1">
          <span className="text-slate-600">Model skill (R²)</span>
          <span className="mono" style={{ color }}>{model.r2?.toFixed(3)}</span>
        </div>
        <div className="progress-bar">
          <div className="progress-fill" style={{ width: `${(model.r2 ?? 0) * 100}%`, background: color }} />
        </div>
      </div>

      {model.notes && (
        <div className="mt-2 text-[10px] text-slate-500 border-t border-white/5 pt-2">{model.notes}</div>
      )}
    </div>
  )
}

export function ModelsClient() {
  const { data: modelData, isLoading } = useModels()

  if (isLoading) return (
    <div className="h-screen flex items-center justify-center">
      <div className="flex flex-col items-center gap-3 text-slate-500">
        <div className="w-8 h-8 border-2 border-cyan-500/30 border-t-cyan-400 rounded-full animate-spin" />
        <span className="text-sm">Loading model data…</span>
      </div>
    </div>
  )
  if (!modelData) return (
    <div className="h-screen flex items-center justify-center text-slate-500 text-sm">No model data available</div>
  )

  const models = modelData.models
  const comparisonData = [
    { metric: 'R²',          ...Object.fromEntries(models.map(m => [m.model_name, +(m.r2 ?? 0).toFixed(3)])) },
    { metric: 'Correlation', ...Object.fromEntries(models.map(m => [m.model_name, +(m.correlation ?? 0).toFixed(3)])) },
    { metric: 'MAE÷20',      ...Object.fromEntries(models.map(m => [m.model_name, +((m.mae ?? 0) / 20).toFixed(3)])) },
  ]

  const featData = modelData.feature_importance
    ? Object.entries(modelData.feature_importance)
        .sort(([, a], [, b]) => b - a)
        .map(([name, value]) => ({ name, value: Math.round(value * 100) }))
    : []

  return (
    <div className="h-screen overflow-y-auto p-4">
      <div className="max-w-6xl mx-auto space-y-4">
        {/* Header */}
        <div className="glass-card p-5">
          <h1 className="text-base font-bold text-white mb-1">AI Model Performance</h1>
          <p className="text-[11px] text-slate-400">{modelData.selection_basis}</p>
          <div className="mt-2 flex items-center gap-2">
            <span className="text-[11px] text-slate-500">Production model:</span>
            <span className="text-[11px] font-bold text-cyan-400">{modelData.production_model}</span>
            <span className="text-[10px] bg-green-500/15 text-green-400 border border-green-500/30 px-2 py-0.5 rounded-full">ACTIVE</span>
          </div>
        </div>

        {/* Model cards */}
        <div className="grid grid-cols-3 gap-4">
          {models.map((m, i) => (
            <ModelCard key={m.model_name} model={m} color={MODEL_COLORS[i]} />
          ))}
        </div>

        {/* Comparison chart */}
        <div className="grid grid-cols-2 gap-4">
          <div className="glass-card p-4">
            <div className="label-text mb-3">Model Comparison (Temporal Holdout)</div>
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={comparisonData}>
                <XAxis dataKey="metric" tick={{ fill: '#64748b', fontSize: 11 }} />
                <YAxis tick={{ fill: '#64748b', fontSize: 11 }} domain={[0, 1]} />
                <Tooltip contentStyle={{ background: '#0D1526', border: '1px solid rgba(0,212,255,0.2)', borderRadius: 8 }} />
                <Legend wrapperStyle={{ color: '#94a3b8', fontSize: 11 }} />
                {models.map((m, i) => (
                  <Bar key={m.model_name} dataKey={m.model_name} fill={MODEL_COLORS[i]} radius={[4, 4, 0, 0]} />
                ))}
              </BarChart>
            </ResponsiveContainer>
          </div>

          {featData.length > 0 && (
            <div className="glass-card p-4">
              <div className="label-text mb-3">Feature Importance — XGBoost</div>
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={featData.slice(0, 8)} layout="vertical">
                  <XAxis type="number" tick={{ fill: '#64748b', fontSize: 9 }} unit="%" />
                  <YAxis type="category" dataKey="name" tick={{ fill: '#94a3b8', fontSize: 9 }} width={140} />
                  <Tooltip
                    contentStyle={{ background: '#0D1526', border: '1px solid rgba(0,212,255,0.2)', borderRadius: 8 }}
                    formatter={(v) => [`${v}%`, 'Importance']}
                  />
                  <Bar dataKey="value" fill="#3b82f6" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
              <div className="text-[10px] text-slate-600 mt-1">
                Boundary layer height and AOD are strongest predictors — consistent with aerosol vertical mixing.
              </div>
            </div>
          )}
        </div>

        {/* Architecture + Methodology */}
        <div className="grid grid-cols-2 gap-4">
          <div className="glass-card p-4">
            <div className="label-text mb-3">CNN-LSTM Architecture</div>
            <div className="flex flex-col gap-1.5">
              {[
                { layer: 'Input Features', shape: '(N, 7, 20)', color: '#3b82f6', desc: '7-day sequences, 20 features' },
                { layer: 'Conv1D + MaxPool', shape: '64 filters',  color: '#8b5cf6', desc: 'Spatial feature extraction' },
                { layer: 'BiLSTM × 2',     shape: '128 units',   color: '#06b6d4', desc: 'Temporal dependencies' },
                { layer: 'Self-Attention',  shape: '64 heads',    color: '#10b981', desc: 'Sequence weighting' },
                { layer: 'Dense + Dropout', shape: '32 units',    color: '#f59e0b', desc: 'Regularization' },
                { layer: 'Output: PM2.5',   shape: '1 value',     color: '#ef4444', desc: 'μg/m³ prediction' },
              ].map((item, i) => (
                <div key={i} className="flex items-center gap-2">
                  <div className="w-32 text-center text-[10px] py-1.5 rounded font-medium"
                    style={{ background: `${item.color}22`, color: item.color, border: `1px solid ${item.color}44` }}>
                    {item.layer}
                  </div>
                  <div className="text-[10px] text-slate-600 w-20 mono">{item.shape}</div>
                  <div className="text-[10px] text-slate-500">{item.desc}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="glass-card p-4">
            <div className="label-text mb-3">Validation Methodology</div>
            <div className="space-y-2 text-[11px] text-slate-400">
              <p><strong className="text-white">Temporal holdout:</strong> Last 20% of day-of-year as test set. No temporal leakage.</p>
              <p><strong className="text-white">Spatial block CV:</strong> Contiguous 2°×2° blocks as held-out folds. Guards against spatial autocorrelation leakage.</p>
              <p><strong className="text-white">Target:</strong> CPCB measured surface PM2.5 (μg/m³). Ground truth, not synthetic.</p>
              <p><strong className="text-white">Features:</strong> AOD, HCHO, NO₂, meteorology (ERA5), fire (FIRMS). PM2.5 never an input feature.</p>
              <p><strong className="text-white">Production selection:</strong> Highest temporal R² determines production model.</p>
              <p><strong className="text-white">Uncertainty:</strong> ±15% baseline + model-specific prediction intervals.</p>
            </div>
            <div className="mt-3 p-3 rounded-lg border border-amber-900/30 bg-amber-900/10">
              <div className="text-[10px] text-amber-400/80">
                Models trained on demo synthetic data. Production models require real CPCB-satellite paired datasets.
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
