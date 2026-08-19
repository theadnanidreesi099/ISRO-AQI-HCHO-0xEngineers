"""
Pydantic v2 response schemas for all API endpoints.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, ConfigDict


# ── Common ────────────────────────────────────────────────────
class PaginatedResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[Any]


class BoundingBox(BaseModel):
    lon_min: float = Field(..., ge=-180, le=180)
    lat_min: float = Field(..., ge=-90, le=90)
    lon_max: float = Field(..., ge=-180, le=180)
    lat_max: float = Field(..., ge=-90, le=90)


# ── AQI ───────────────────────────────────────────────────────
class AQIBreakpoints(BaseModel):
    """Indian AQI sub-index breakpoints for a pollutant."""
    pollutant: str
    concentration: float
    aqi: int
    category: str
    color: str


class AQILocationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    latitude: float
    longitude: float
    timestamp: datetime
    pm25_predicted: Optional[float]
    pm25_uncertainty: Optional[float]
    aqi: Optional[int]
    aqi_category: Optional[str]
    model_name: Optional[str]
    model_version: Optional[str]
    confidence: Optional[str]
    data_mode: str = "demo"
    scientific_disclaimer: str = (
        "PM2.5 is estimated from satellite/weather/fire features via supervised ML "
        "trained against CPCB ground observations. This is not a direct measurement."
    )


class AQIMapResponse(BaseModel):
    """Grid of AQI predictions for map rendering."""
    date: str
    resolution: float
    bounding_box: Dict[str, float]
    cells: List[AQILocationResponse]
    total_cells: int
    data_mode: str = "demo"


# ── HCHO ──────────────────────────────────────────────────────
class HCHOHotspotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    hotspot_id: str
    date: datetime
    centroid_lat: float
    centroid_lon: float
    mean_hcho: float
    max_hcho: float
    hcho_anomaly: float
    cluster_size: int
    state: Optional[str]
    nearby_fire_count: int
    nearby_fire_frp_mean: Optional[float]
    fire_association: Optional[str]
    fire_association_confidence: Optional[str]


class HCHOMapResponse(BaseModel):
    date: str
    hotspots: List[HCHOHotspotResponse]
    total_hotspots: int
    max_hcho_value: Optional[float]
    mean_hcho_value: Optional[float]


# ── Fire ──────────────────────────────────────────────────────
class FireEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    latitude: float
    longitude: float
    timestamp: datetime
    confidence: Optional[str]
    frp: Optional[float]
    satellite: str
    state: Optional[str]


class FireActivityResponse(BaseModel):
    date: str
    fires: List[FireEventResponse]
    total_fires: int
    fire_density: float
    mean_frp: Optional[float]
    max_frp: Optional[float]


# ── Transport ─────────────────────────────────────────────────
class TransportPathResponse(BaseModel):
    source_lat: float
    source_lon: float
    dest_lat: float
    dest_lon: float
    date: str
    distance_km: Optional[float]
    travel_time_hours: Optional[float]
    wind_speed_mean: Optional[float]
    wind_direction_mean: Optional[float]
    alignment_score: Optional[float]
    waypoints: Optional[List[Dict[str, float]]]


# ── Source Attribution ────────────────────────────────────────
class EvidenceBreakdown(BaseModel):
    hcho: float = Field(..., ge=0, le=1)
    fire: float = Field(..., ge=0, le=1)
    wind_alignment: float = Field(..., ge=0, le=1)
    temporal_alignment: float = Field(..., ge=0, le=1)
    ground_observation: float = Field(..., ge=0, le=1)


class SourceAttributionResponse(BaseModel):
    source_region: str
    source_lat: Optional[float]
    source_lon: Optional[float]
    likelihood_score: float = Field(..., ge=0, le=1)
    confidence: str
    rank: int
    evidence: EvidenceBreakdown
    transport: Optional[TransportPathResponse]
    fire_association: Optional[str]
    hcho_enhancement: Optional[float]
    scientific_note: str = (
        "Source attribution is probabilistic based on HCHO, fire, wind alignment. "
        "It does not imply causal certainty."
    )


class AttributionResponse(BaseModel):
    dest_lat: float
    dest_lon: float
    date: str
    candidates: List[SourceAttributionResponse]
    methodology: str = (
        "Candidate regions ranked by normalized evidence scores: "
        "HCHO(25%) + Fire(25%) + Wind(20%) + Temporal(15%) + Ground(15%)"
    )


# ── Model Performance ─────────────────────────────────────────
class ModelMetrics(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    model_name: str
    model_version: str
    mae: Optional[float]
    rmse: Optional[float]
    r2: Optional[float]
    bias: Optional[float]
    correlation: Optional[float]
    is_production: bool
    trained_at: Optional[datetime]
    notes: Optional[str]


class ModelComparisonResponse(BaseModel):
    production_model: str
    selection_basis: str
    models: List[ModelMetrics]
    feature_importance: Optional[Dict[str, float]]


# ── Dataset Status ────────────────────────────────────────────
class DataSourceStatus(BaseModel):
    source: str
    product: Optional[str]
    latest_acquisition: Optional[datetime]
    record_count: Optional[int]
    status: str
    error_message: Optional[str]
    coverage_pct: Optional[float]


class DatasetStatusResponse(BaseModel):
    demo_mode: bool
    sources: List[DataSourceStatus]
    last_updated: Optional[datetime]


# ── Overview ──────────────────────────────────────────────────
class OverviewStats(BaseModel):
    date: str
    total_aqi_cells: int
    national_avg_pm25: Optional[float]
    national_avg_aqi: Optional[float]
    max_aqi: Optional[int]
    min_aqi: Optional[int]
    hotspot_count: int
    total_fires: int
    demo_mode: bool
    data_sources_healthy: int
    data_sources_total: int
