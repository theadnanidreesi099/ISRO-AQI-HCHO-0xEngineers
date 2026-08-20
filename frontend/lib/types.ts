// TypeScript types — mirrors backend Pydantic schemas

export interface AQICell {
  latitude: number
  longitude: number
  timestamp: string
  pm25_predicted: number | null
  pm25_uncertainty: number | null
  aqi: number | null
  aqi_category: string | null
  model_name: string | null
  model_version: string | null
  confidence: string | null
  data_mode: string
  scientific_disclaimer: string
}

export interface AQIMapResponse {
  date: string
  resolution: number
  bounding_box: { lat_min: number; lat_max: number; lon_min: number; lon_max: number }
  cells: AQICell[]
  total_cells: number
  data_mode: string
}

export interface HCHOHotspot {
  hotspot_id: string
  date: string
  centroid_lat: number
  centroid_lon: number
  mean_hcho: number
  max_hcho: number
  hcho_anomaly: number
  cluster_size: number
  state: string | null
  nearby_fire_count: number
  nearby_fire_frp_mean: number | null
  fire_association: string | null
  fire_association_confidence: string | null
}

export interface HCHOMapResponse {
  date: string
  hotspots: HCHOHotspot[]
  total_hotspots: number
  max_hcho_value: number | null
  mean_hcho_value: number | null
}

export interface FireEvent {
  id: number
  latitude: number
  longitude: number
  timestamp: string
  confidence: string | null
  frp: number | null
  satellite: string
  state: string | null
}

export interface FireActivityResponse {
  date: string
  fires: FireEvent[]
  total_fires: number
  fire_density: number
  mean_frp: number | null
  max_frp: number | null
}

export interface TransportPath {
  source_lat: number
  source_lon: number
  dest_lat: number
  dest_lon: number
  date: string
  distance_km: number | null
  travel_time_hours: number | null
  wind_speed_mean: number | null
  wind_direction_mean: number | null
  alignment_score: number | null
  waypoints: Array<{ lat: number; lon: number; hour: number }> | null
}

export interface EvidenceBreakdown {
  hcho: number
  fire: number
  wind_alignment: number
  temporal_alignment: number
  ground_observation: number
}

export interface SourceAttribution {
  source_region: string
  source_lat: number | null
  source_lon: number | null
  likelihood_score: number
  confidence: string
  rank: number
  evidence: EvidenceBreakdown
  transport: TransportPath | null
  fire_association: string | null
  hcho_enhancement: number | null
  scientific_note: string
}

export interface AttributionResponse {
  dest_lat: number
  dest_lon: number
  date: string
  candidates: SourceAttribution[]
  methodology: string
}

export interface ModelMetrics {
  model_name: string
  model_version: string
  mae: number | null
  rmse: number | null
  r2: number | null
  bias: number | null
  correlation: number | null
  is_production: boolean
  trained_at: string | null
  notes: string | null
}

export interface ModelComparisonResponse {
  production_model: string
  selection_basis: string
  models: ModelMetrics[]
  feature_importance: Record<string, number> | null
}

export interface DataSourceStatus {
  source: string
  product: string | null
  latest_acquisition: string | null
  record_count: number | null
  status: string
  error_message: string | null
  coverage_pct: number | null
}

export interface DatasetStatusResponse {
  demo_mode: boolean
  sources: DataSourceStatus[]
  last_updated: string | null
}

export interface OverviewStats {
  date: string
  total_aqi_cells: number
  national_avg_pm25: number | null
  national_avg_aqi: number | null
  max_aqi: number | null
  min_aqi: number | null
  hotspot_count: number
  total_fires: number
  demo_mode: boolean
  data_sources_healthy: number
  data_sources_total: number
}

// ── AQI Helpers ──────────────────────────────────────────────

export const AQI_COLORS: Record<string, string> = {
  Good: '#00B050',
  Satisfactory: '#92D050',
  Moderate: '#FFDD00',
  Poor: '#FF7F00',
  'Very Poor': '#FF0000',
  Severe: '#7030A0',
  Unknown: '#4b5563',
}

export function getAQIColor(category: string | null | undefined): string {
  if (!category) return '#4b5563'
  return AQI_COLORS[category] || '#4b5563'
}

export function getAQICategory(aqi: number): string {
  if (aqi <= 50) return 'Good'
  if (aqi <= 100) return 'Satisfactory'
  if (aqi <= 200) return 'Moderate'
  if (aqi <= 300) return 'Poor'
  if (aqi <= 400) return 'Very Poor'
  return 'Severe'
}

export function pm25ToAQI(pm25: number): { aqi: number; category: string } {
  if (pm25 <= 30) return { aqi: Math.round((pm25 / 30) * 50), category: 'Good' }
  if (pm25 <= 60) return { aqi: Math.round(51 + ((pm25 - 30) / 30) * 49), category: 'Satisfactory' }
  if (pm25 <= 90) return { aqi: Math.round(101 + ((pm25 - 60) / 30) * 99), category: 'Moderate' }
  if (pm25 <= 120) return { aqi: Math.round(201 + ((pm25 - 90) / 30) * 99), category: 'Poor' }
  if (pm25 <= 250) return { aqi: Math.round(301 + ((pm25 - 120) / 130) * 99), category: 'Very Poor' }
  return { aqi: Math.min(500, Math.round(401 + ((pm25 - 250) / 130) * 99)), category: 'Severe' }
}
