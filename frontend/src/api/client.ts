/**
 * API client using axios.
 * All requests go to the FastAPI backend via /api/v1.
 */
import axios from 'axios'
import type {
  AQIMapResponse, AQICell, HCHOMapResponse, HCHOHotspot,
  FireActivityResponse, TransportPath, AttributionResponse,
  ModelComparisonResponse, DatasetStatusResponse, OverviewStats,
} from '../types'

const BASE_URL = '/api/v1'

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
})

// ── AQI ──────────────────────────────────────────────────────
export async function fetchAQIMap(params?: {
  date?: string
  lat_min?: number; lat_max?: number
  lon_min?: number; lon_max?: number
  limit?: number
}): Promise<AQIMapResponse> {
  const { data } = await api.get<AQIMapResponse>('/aqi/map', { params })
  return data
}

export async function fetchAQILocation(lat: number, lon: number, date?: string): Promise<AQICell> {
  const { data } = await api.get<AQICell>(`/aqi/location/${lat}/${lon}`, {
    params: date ? { date } : undefined,
  })
  return data
}

// ── HCHO ─────────────────────────────────────────────────────
export async function fetchHCHOHotspots(params?: {
  date?: string
  lat_min?: number; lat_max?: number
  lon_min?: number; lon_max?: number
}): Promise<HCHOMapResponse> {
  const { data } = await api.get<HCHOMapResponse>('/hcho/hotspots', { params })
  return data
}

export async function fetchHCHOHotspot(hotspotId: string): Promise<HCHOHotspot> {
  const { data } = await api.get<HCHOHotspot>(`/hcho/hotspots/${hotspotId}`)
  return data
}

// ── Fire ─────────────────────────────────────────────────────
export async function fetchFireActivity(params?: {
  date?: string
  lat_min?: number; lat_max?: number
  lon_min?: number; lon_max?: number
}): Promise<FireActivityResponse> {
  const { data } = await api.get<FireActivityResponse>('/fire/activity', { params })
  return data
}

// ── Transport ─────────────────────────────────────────────────
export async function fetchTransport(params: {
  source_lat: number; source_lon: number
  dest_lat: number; dest_lon: number
  date?: string
}): Promise<TransportPath> {
  const { data } = await api.get<TransportPath>('/transport', { params })
  return data
}

// ── Attribution ───────────────────────────────────────────────
export async function fetchAttribution(params: {
  dest_lat: number; dest_lon: number
  date?: string
  search_radius_deg?: number
}): Promise<AttributionResponse> {
  const { data } = await api.get<AttributionResponse>('/attribution', { params })
  return data
}

// ── Models ────────────────────────────────────────────────────
export async function fetchModels(): Promise<ModelComparisonResponse> {
  const { data } = await api.get<ModelComparisonResponse>('/models')
  return data
}

// ── Datasets ──────────────────────────────────────────────────
export async function fetchDatasetStatus(): Promise<DatasetStatusResponse> {
  const { data } = await api.get<DatasetStatusResponse>('/datasets/status')
  return data
}

// ── Overview ──────────────────────────────────────────────────
export async function fetchOverview(date?: string): Promise<OverviewStats> {
  const { data } = await api.get<OverviewStats>('/overview', {
    params: date ? { date } : undefined,
  })
  return data
}
