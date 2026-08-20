'use client'
/**
 * India map using MapLibre GL JS.
 * Must be loaded with dynamic() + ssr: false because MapLibre uses browser APIs.
 */
import { useRef, useEffect, useCallback, useState } from 'react'
import { BarChart2, Activity, Flame, Wind } from 'lucide-react'
import type { AQICell, HCHOHotspot, FireEvent, TransportPath } from '@/lib/types'
import { getAQIColor } from '@/lib/types'

interface IndiaMapProps {
  aqiCells?: AQICell[]
  hotspots?: HCHOHotspot[]
  fires?: FireEvent[]
  transport?: TransportPath | null
  selectedLocation?: { lat: number; lon: number } | null
  onLocationClick?: (lat: number, lon: number) => void
  showLayers?: {
    aqi?: boolean
    hcho?: boolean
    fires?: boolean
    transport?: boolean
  }
}

const INDIA_CENTER: [number, number] = [82.0, 22.5]
const INDIA_ZOOM = 4.5

export function IndiaMap({
  aqiCells = [],
  hotspots = [],
  fires = [],
  transport,
  selectedLocation,
  onLocationClick,
  showLayers = { aqi: true, hcho: true, fires: true, transport: true },
}: IndiaMapProps) {
  const mapContainer = useRef<HTMLDivElement>(null)
  const map = useRef<any>(null)
  const markersRef = useRef<any[]>([])
  const [mapLoaded, setMapLoaded] = useState(false)
  const [layers, setLayers] = useState({
    aqi: showLayers.aqi ?? true,
    hcho: showLayers.hcho ?? true,
    fires: showLayers.fires ?? true,
    transport: showLayers.transport ?? true,
  })

  const clearMarkers = useCallback(() => {
    markersRef.current.forEach(m => m.remove())
    markersRef.current = []
  }, [])

  // Init map
  useEffect(() => {
    if (!mapContainer.current || map.current) return
    import('maplibre-gl').then((maplibregl) => {
      import('maplibre-gl/dist/maplibre-gl.css' as any)
      map.current = new maplibregl.Map({
        container: mapContainer.current!,
        style: {
          version: 8,
          sources: {
            'carto-dark': {
              type: 'raster',
              tiles: [
                'https://a.basemaps.cartocdn.com/dark_nolabels/{z}/{x}/{y}.png',
                'https://b.basemaps.cartocdn.com/dark_nolabels/{z}/{x}/{y}.png',
              ],
              tileSize: 256,
              attribution: '© CartoDB © OpenStreetMap',
            },
          },
          layers: [{
            id: 'carto-dark',
            type: 'raster',
            source: 'carto-dark',
            paint: { 'raster-opacity': 0.85 },
          }],
          glyphs: 'https://demotiles.maplibre.org/font/{fontstack}/{range}.pbf',
        },
        center: INDIA_CENTER,
        zoom: INDIA_ZOOM,
        minZoom: 3,
        maxZoom: 15,
      })

      map.current.addControl(new maplibregl.NavigationControl(), 'top-right')
      map.current.addControl(new maplibregl.ScaleControl(), 'bottom-left')

      if (onLocationClick) {
        map.current.on('click', (e: any) => {
          const { lat, lng } = e.lngLat
          onLocationClick(lat, lng)
        })
      }

      map.current.once('load', () => setMapLoaded(true))
    })

    return () => {
      map.current?.remove()
      map.current = null
    }
  }, [])

  // AQI layer
  useEffect(() => {
    const m = map.current
    if (!m || !mapLoaded) return
    if (m.getLayer('aqi-circles')) m.removeLayer('aqi-circles')
    if (m.getSource('aqi-data')) m.removeSource('aqi-data')
    if (!layers.aqi || aqiCells.length === 0) return

    const features = aqiCells
      .filter(c => c.aqi !== null && c.pm25_predicted !== null)
      .map(c => ({
        type: 'Feature' as const,
        geometry: { type: 'Point' as const, coordinates: [c.longitude, c.latitude] },
        properties: {
          aqi: c.aqi,
          pm25: c.pm25_predicted,
          category: c.aqi_category || 'Unknown',
          color: getAQIColor(c.aqi_category),
        },
      }))

    m.addSource('aqi-data', { type: 'geojson', data: { type: 'FeatureCollection', features } })
    m.addLayer({
      id: 'aqi-circles',
      type: 'circle',
      source: 'aqi-data',
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 3, 7, 8, 14],
        'circle-color': ['get', 'color'],
        'circle-opacity': 0.8,
        'circle-stroke-width': 0.8,
        'circle-stroke-color': 'rgba(0,0,0,0.4)',
        'circle-blur': 0.1,
      },
    })

    import('maplibre-gl').then((maplibregl) => {
      const popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false })
      m.on('mouseenter', 'aqi-circles', (e: any) => {
        m.getCanvas().style.cursor = 'pointer'
        const props = e.features?.[0]?.properties
        if (!props) return
        popup.setLngLat(e.lngLat).setHTML(`
          <div style="font-family:Inter,sans-serif;font-size:12px;line-height:1.5">
            <div style="font-weight:700;color:${props.color};margin-bottom:4px">${props.category}</div>
            <div>AQI: <strong style="color:#f1f5f9">${props.aqi}</strong></div>
            <div>PM2.5: <strong style="color:#f1f5f9">${Number(props.pm25).toFixed(1)} μg/m³</strong></div>
          </div>
        `).addTo(m)
      })
      m.on('mouseleave', 'aqi-circles', () => {
        m.getCanvas().style.cursor = ''
        popup.remove()
      })
    })
  }, [aqiCells, mapLoaded, layers.aqi])

  // HCHO hotspots
  useEffect(() => {
    const m = map.current
    if (!m || !mapLoaded) return
    if (m.getLayer('hcho-halo')) m.removeLayer('hcho-halo')
    if (m.getLayer('hcho-core')) m.removeLayer('hcho-core')
    if (m.getSource('hcho-data')) m.removeSource('hcho-data')
    if (!layers.hcho || hotspots.length === 0) return

    const features = hotspots.map(h => ({
      type: 'Feature' as const,
      geometry: { type: 'Point' as const, coordinates: [h.centroid_lon, h.centroid_lat] },
      properties: {
        id: h.hotspot_id,
        anomaly: h.hcho_anomaly,
        fires: h.nearby_fire_count,
        state: h.state || 'Unknown',
      },
    }))

    m.addSource('hcho-data', { type: 'geojson', data: { type: 'FeatureCollection', features } })
    m.addLayer({
      id: 'hcho-halo',
      type: 'circle',
      source: 'hcho-data',
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['get', 'anomaly'], 2, 25, 8, 55],
        'circle-color': '#FF6B35',
        'circle-opacity': 0.15,
      },
    })
    m.addLayer({
      id: 'hcho-core',
      type: 'circle',
      source: 'hcho-data',
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['get', 'anomaly'], 2, 10, 8, 26],
        'circle-color': '#FF6B35',
        'circle-opacity': 0.9,
        'circle-stroke-width': 2,
        'circle-stroke-color': '#FFB347',
      },
    })
  }, [hotspots, mapLoaded, layers.hcho])

  // Fire events
  useEffect(() => {
    const m = map.current
    if (!m || !mapLoaded) return
    if (m.getLayer('fire-halo')) m.removeLayer('fire-halo')
    if (m.getLayer('fire-core')) m.removeLayer('fire-core')
    if (m.getSource('fire-data')) m.removeSource('fire-data')
    if (!layers.fires || fires.length === 0) return

    const features = fires.map(f => ({
      type: 'Feature' as const,
      geometry: { type: 'Point' as const, coordinates: [f.longitude, f.latitude] },
      properties: { frp: f.frp || 10, confidence: f.confidence },
    }))

    m.addSource('fire-data', { type: 'geojson', data: { type: 'FeatureCollection', features } })
    m.addLayer({
      id: 'fire-halo',
      type: 'circle',
      source: 'fire-data',
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['get', 'frp'], 10, 12, 500, 30],
        'circle-color': '#FF4500',
        'circle-opacity': 0.2,
      },
    })
    m.addLayer({
      id: 'fire-core',
      type: 'circle',
      source: 'fire-data',
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['get', 'frp'], 10, 4, 500, 12],
        'circle-color': '#FF4500',
        'circle-opacity': 0.95,
        'circle-stroke-width': 1,
        'circle-stroke-color': '#FF8C00',
      },
    })
  }, [fires, mapLoaded, layers.fires])

  // Transport path
  useEffect(() => {
    const m = map.current
    if (!m || !mapLoaded) return
    if (m.getLayer('transport-line')) m.removeLayer('transport-line')
    if (m.getLayer('transport-glow')) m.removeLayer('transport-glow')
    if (m.getSource('transport-data')) m.removeSource('transport-data')
    if (!layers.transport || !transport?.waypoints) return

    const coords = transport.waypoints.map(wp => [wp.lon, wp.lat] as [number, number])
    m.addSource('transport-data', {
      type: 'geojson',
      data: {
        type: 'FeatureCollection',
        features: [{
          type: 'Feature',
          geometry: { type: 'LineString', coordinates: coords },
          properties: { alignment: transport.alignment_score },
        }],
      },
    })
    m.addLayer({
      id: 'transport-glow',
      type: 'line',
      source: 'transport-data',
      paint: {
        'line-color': '#00D4FF',
        'line-width': 8,
        'line-opacity': 0.15,
        'line-blur': 4,
      },
    })
    m.addLayer({
      id: 'transport-line',
      type: 'line',
      source: 'transport-data',
      paint: {
        'line-color': '#00D4FF',
        'line-width': 2.5,
        'line-opacity': 0.9,
        'line-dasharray': [4, 2],
      },
    })
  }, [transport, mapLoaded, layers.transport])

  // Selected location marker
  useEffect(() => {
    const m = map.current
    if (!m || !mapLoaded) return
    clearMarkers()
    if (!selectedLocation) return
    import('maplibre-gl').then((maplibregl) => {
      const el = document.createElement('div')
      el.style.cssText = `
        width:16px;height:16px;background:#00D4FF;border-radius:50%;
        border:2.5px solid white;box-shadow:0 0 12px rgba(0,212,255,0.8);
        animation:none;
      `
      const marker = new maplibregl.Marker({ element: el })
        .setLngLat([selectedLocation.lon, selectedLocation.lat])
        .addTo(m)
      markersRef.current.push(marker)
    })
  }, [selectedLocation, mapLoaded, clearMarkers])

  return (
    <div className="relative w-full h-full">
      <div ref={mapContainer} className="w-full h-full rounded-lg" />

      {/* Layer controls */}
      <div className="absolute top-4 left-4 flex flex-col gap-2 z-10">
        {Object.entries(layers).map(([key, active]) => {
          const Icons: Record<string, any> = {
            aqi: BarChart2, hcho: Activity, fires: Flame, transport: Wind
          }
          const labels: Record<string, string> = {
            aqi: 'AQI', hcho: 'HCHO', fires: 'Fire', transport: 'Wind'
          }
          const Icon = Icons[key]
          return (
            <button
              key={key}
              onClick={() => setLayers(prev => ({ ...prev, [key]: !prev[key as keyof typeof prev] }))}
              className={`flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-semibold backdrop-blur-2xl transition-all duration-300 shadow-lg ${
                active
                  ? 'bg-white/10 text-white border border-white/20 shadow-[0_4px_15px_rgba(0,0,0,0.2),inset_0_1px_1px_rgba(255,255,255,0.2)]'
                  : 'bg-black/20 text-white/60 border border-white/5 hover:bg-white/5 hover:text-white/90'
              }`}
            >
              {Icon && <Icon size={14} strokeWidth={2.5} />}
              <span className="tracking-wide">{labels[key]}</span>
            </button>
          )
        })}
      </div>
    </div>
  )
}
