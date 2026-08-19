/**
 * India map component using MapLibre GL JS.
 * Renders AQI heatmap, HCHO hotspots, fire points, and transport paths.
 */
import { useRef, useEffect, useCallback } from 'react'
import maplibregl from 'maplibre-gl'
import type { AQICell, HCHOHotspot, FireEvent, TransportPath } from '../types'
import { getAQIColor } from '../types'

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
  const map = useRef<maplibregl.Map | null>(null)
  const markersRef = useRef<maplibregl.Marker[]>([])

  const clearMarkers = useCallback(() => {
    markersRef.current.forEach(m => m.remove())
    markersRef.current = []
  }, [])

  useEffect(() => {
    if (!mapContainer.current || map.current) return

    map.current = new maplibregl.Map({
      container: mapContainer.current,
      style: {
        version: 8,
        sources: {
          'osm': {
            type: 'raster',
            tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],
            tileSize: 256,
            attribution: '© OpenStreetMap',
          },
        },
        layers: [{ id: 'osm', type: 'raster', source: 'osm', paint: { 'raster-opacity': 0.3 } }],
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
      map.current.on('click', (e) => {
        const { lat, lng } = e.lngLat
        onLocationClick(lat, lng)
      })
    }

    return () => {
      map.current?.remove()
      map.current = null
    }
  }, [])

  // AQI layer
  useEffect(() => {
    const m = map.current
    if (!m || !m.isStyleLoaded()) return

    // Remove existing
    if (m.getLayer('aqi-circles')) m.removeLayer('aqi-circles')
    if (m.getSource('aqi-data')) m.removeSource('aqi-data')

    if (!showLayers.aqi || aqiCells.length === 0) return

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

    m.addSource('aqi-data', {
      type: 'geojson',
      data: { type: 'FeatureCollection', features },
    })

    m.addLayer({
      id: 'aqi-circles',
      type: 'circle',
      source: 'aqi-data',
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['zoom'], 3, 6, 8, 12],
        'circle-color': ['get', 'color'],
        'circle-opacity': 0.75,
        'circle-stroke-width': 0.5,
        'circle-stroke-color': 'rgba(0,0,0,0.3)',
      },
    })

    // Popup on hover
    const popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false })
    m.on('mouseenter', 'aqi-circles', (e) => {
      m.getCanvas().style.cursor = 'pointer'
      const props = e.features?.[0]?.properties
      if (!props) return
      popup.setLngLat(e.lngLat)
        .setHTML(`
          <div class="text-sm font-mono">
            <div class="font-bold">${props.category}</div>
            <div>AQI: <strong>${props.aqi}</strong></div>
            <div>PM2.5: <strong>${Number(props.pm25).toFixed(1)} μg/m³</strong></div>
          </div>
        `)
        .addTo(m)
    })
    m.on('mouseleave', 'aqi-circles', () => {
      m.getCanvas().style.cursor = ''
      popup.remove()
    })
  }, [aqiCells, showLayers.aqi])

  // HCHO hotspots
  useEffect(() => {
    const m = map.current
    if (!m || !m.isStyleLoaded()) return

    if (m.getLayer('hcho-layer')) m.removeLayer('hcho-layer')
    if (m.getSource('hcho-data')) m.removeSource('hcho-data')

    if (!showLayers.hcho || hotspots.length === 0) return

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

    m.addSource('hcho-data', {
      type: 'geojson',
      data: { type: 'FeatureCollection', features },
    })

    m.addLayer({
      id: 'hcho-layer',
      type: 'circle',
      source: 'hcho-data',
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['get', 'anomaly'], 2, 10, 8, 30],
        'circle-color': '#FF6B35',
        'circle-opacity': 0.8,
        'circle-stroke-width': 2,
        'circle-stroke-color': '#FF8C00',
      },
    })
  }, [hotspots, showLayers.hcho])

  // Fire events
  useEffect(() => {
    const m = map.current
    if (!m || !m.isStyleLoaded()) return

    if (m.getLayer('fire-layer')) m.removeLayer('fire-layer')
    if (m.getSource('fire-data')) m.removeSource('fire-data')

    if (!showLayers.fires || fires.length === 0) return

    const features = fires.map(f => ({
      type: 'Feature' as const,
      geometry: { type: 'Point' as const, coordinates: [f.longitude, f.latitude] },
      properties: { frp: f.frp || 10, confidence: f.confidence },
    }))

    m.addSource('fire-data', {
      type: 'geojson',
      data: { type: 'FeatureCollection', features },
    })

    m.addLayer({
      id: 'fire-layer',
      type: 'circle',
      source: 'fire-data',
      paint: {
        'circle-radius': ['interpolate', ['linear'], ['get', 'frp'], 10, 4, 500, 12],
        'circle-color': '#FF0000',
        'circle-opacity': 0.9,
      },
    })
  }, [fires, showLayers.fires])

  // Transport path
  useEffect(() => {
    const m = map.current
    if (!m || !m.isStyleLoaded()) return

    if (m.getLayer('transport-line')) m.removeLayer('transport-line')
    if (m.getLayer('transport-points')) m.removeLayer('transport-points')
    if (m.getSource('transport-data')) m.removeSource('transport-data')

    if (!showLayers.transport || !transport?.waypoints) return

    const coords = transport.waypoints.map(wp => [wp.lon, wp.lat] as [number, number])

    m.addSource('transport-data', {
      type: 'geojson',
      data: {
        type: 'FeatureCollection',
        features: [
          {
            type: 'Feature',
            geometry: { type: 'LineString', coordinates: coords },
            properties: { alignment: transport.alignment_score },
          },
        ],
      },
    })

    m.addLayer({
      id: 'transport-line',
      type: 'line',
      source: 'transport-data',
      paint: {
        'line-color': '#00D4FF',
        'line-width': 3,
        'line-opacity': 0.8,
        'line-dasharray': [2, 1],
      },
    })
  }, [transport, showLayers.transport])

  // Selected location marker
  useEffect(() => {
    const m = map.current
    if (!m) return

    clearMarkers()
    if (!selectedLocation) return

    const el = document.createElement('div')
    el.className = 'w-4 h-4 bg-cyan-400 rounded-full border-2 border-white shadow-lg animate-pulse'

    const marker = new maplibregl.Marker({ element: el })
      .setLngLat([selectedLocation.lon, selectedLocation.lat])
      .addTo(m)

    markersRef.current.push(marker)
  }, [selectedLocation, clearMarkers])

  return (
    <div ref={mapContainer} className="w-full h-full rounded-lg" />
  )
}
