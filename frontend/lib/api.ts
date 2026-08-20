import type {
  AQIMapResponse, AQICell, HCHOMapResponse, HCHOHotspot,
  FireActivityResponse, TransportPath, AttributionResponse,
  ModelComparisonResponse, DatasetStatusResponse, OverviewStats,
} from './types'

async function fetchAPI<T>(endpoint: string, params?: Record<string, any>): Promise<T> {
  let url = `/api/v1${endpoint}`
  if (params) {
    const searchParams = new URLSearchParams()
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined && value !== null) {
        searchParams.append(key, String(value))
      }
    }
    const queryString = searchParams.toString()
    if (queryString) {
      url += `?${queryString}`
    }
  }
  
  const res = await fetch(url)
  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`)
  }
  return res.json()
}

// ── AQI ──────────────────────────────────────────────────────
export async function fetchAQIMap(params?: {
  date?: string
  lat_min?: number; lat_max?: number
  lon_min?: number; lon_max?: number
  limit?: number
}): Promise<AQIMapResponse> {
  return fetchAPI<AQIMapResponse>('/aqi/map', params)
}

export async function fetchAQILocation(lat: number, lon: number, date?: string): Promise<AQICell> {
  const params = date ? { date } : undefined
  return fetchAPI<AQICell>(`/aqi/location/${lat}/${lon}`, params)
}

// ── HCHO ─────────────────────────────────────────────────────
export async function fetchHCHOHotspots(params?: {
  date?: string
  lat_min?: number; lat_max?: number
  lon_min?: number; lon_max?: number
}): Promise<HCHOMapResponse> {
  return fetchAPI<HCHOMapResponse>('/hcho/hotspots', params)
}

export async function fetchHCHOHotspot(hotspotId: string): Promise<HCHOHotspot> {
  return fetchAPI<HCHOHotspot>(`/hcho/hotspots/${hotspotId}`)
}

// ── Overview ──────────────────────────────────────────────────
export async function fetchOverview(date?: string): Promise<OverviewStats> {
  const params = date ? { date } : undefined
  return fetchAPI<OverviewStats>('/overview', params)
}

// ── Fire ─────────────────────────────────────────────
export async function fetchFireActivity(params?: {
  date?: string
  lat_min?: number; lat_max?: number
  lon_min?: number; lon_max?: number
  limit?: number
}): Promise<FireActivityResponse> {
  return fetchAPI<FireActivityResponse>('/fire/activity', params)
}

// ── Transport ─────────────────────────────────────────
export async function fetchTransport(params: {
  source_lat: number
  source_lon: number
  dest_lat: number
  dest_lon: number
  date?: string
}): Promise<TransportPath> {
  return fetchAPI<TransportPath>('/transport', params)
}

// ── Attribution ───────────────────────────────────────
export async function fetchAttribution(params: {
  dest_lat: number
  dest_lon: number
  date?: string
  search_radius_deg?: number
}): Promise<AttributionResponse> {
  return fetchAPI<AttributionResponse>('/attribution', params)
}

// ── Models ────────────────────────────────────────────
export async function fetchModels(): Promise<ModelComparisonResponse> {
  return fetchAPI<ModelComparisonResponse>('/models')
}

// ── Datasets ──────────────────────────────────────────
export async function fetchDatasetStatus(): Promise<DatasetStatusResponse> {
  return fetchAPI<DatasetStatusResponse>('/datasets/status')
}
