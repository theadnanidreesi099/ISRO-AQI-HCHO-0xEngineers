'use client'
import dynamic from 'next/dynamic'
import type { ComponentProps } from 'react'
import type { IndiaMap as IndiaMapType } from './IndiaMap'

// SSR: false — MapLibre requires browser APIs
const IndiaMapDynamic = dynamic(
  () => import('./IndiaMap').then(m => m.IndiaMap),
  {
    ssr: false,
    loading: () => (
      <div className="w-full h-full flex items-center justify-center bg-black/20 rounded-lg">
        <div className="flex flex-col items-center gap-3">
          <div className="w-8 h-8 border-2 border-cyan-500/30 border-t-cyan-400 rounded-full animate-spin" />
          <span className="text-slate-500 text-sm">Loading map…</span>
        </div>
      </div>
    ),
  }
)

type IndiaMapProps = ComponentProps<typeof IndiaMapType>

export function MapWrapper(props: IndiaMapProps) {
  return <IndiaMapDynamic {...props} />
}
