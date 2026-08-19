"""
Database models for the AQI & HCHO platform.
All spatial columns use PostGIS geometry types.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from geoalchemy2 import Geometry
from sqlalchemy import (
    BigInteger, Boolean, DateTime, Float, ForeignKey,
    Integer, String, Text, UniqueConstraint, Index, func,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


# ── Grid Cells ────────────────────────────────────────────────
class GridCell(Base, TimestampMixin):
    """0.1° × 0.1° grid covering India."""
    __tablename__ = "grid_cells"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    grid_id: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geometry: Mapped[Optional[object]] = mapped_column(
        Geometry("POLYGON", srid=4326), nullable=True
    )
    state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    district: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    __table_args__ = (
        Index("ix_grid_cells_lat_lon", "latitude", "longitude"),
        Index("ix_grid_cells_geom", "geometry", postgresql_using="gist"),
    )


# ── Ground Stations ───────────────────────────────────────────
class GroundStation(Base, TimestampMixin):
    """CPCB monitoring station metadata."""
    __tablename__ = "ground_stations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    station_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    station_name: Mapped[str] = mapped_column(String(256), nullable=False)
    city: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geometry: Mapped[Optional[object]] = mapped_column(
        Geometry("POINT", srid=4326), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    data_source: Mapped[str] = mapped_column(String(64), default="CPCB")

    observations: Mapped[list["GroundObservation"]] = relationship(
        "GroundObservation", back_populates="station"
    )

    __table_args__ = (
        Index("ix_ground_stations_geom", "geometry", postgresql_using="gist"),
    )


class GroundObservation(Base, TimestampMixin):
    """CPCB PM2.5/AQI hourly observations."""
    __tablename__ = "ground_observations"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    station_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("ground_stations.station_id"), nullable=False, index=True
    )
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    pm25: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pm10: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    aqi: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    no2: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    so2: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    co: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    o3: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    quality_flag: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    station: Mapped["GroundStation"] = relationship("GroundStation", back_populates="observations")

    __table_args__ = (
        UniqueConstraint("station_id", "timestamp", name="uq_obs_station_time"),
        Index("ix_ground_obs_time", "timestamp"),
    )


# ── Satellite Observations ────────────────────────────────────
class SatelliteObservation(Base, TimestampMixin):
    """Raw satellite variable records per grid cell."""
    __tablename__ = "satellite_observations"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    grid_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)

    # TROPOMI
    hcho: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    no2: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    so2: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    co: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    o3: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    hcho_quality: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # MODIS/INSAT AOD
    aod: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    aod_quality: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Metadata
    satellite: Mapped[str] = mapped_column(String(64), nullable=False)
    product: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    processing_version: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)

    __table_args__ = (
        Index("ix_sat_obs_grid_time", "grid_id", "timestamp"),
    )


# ── Weather Data ──────────────────────────────────────────────
class WeatherObservation(Base, TimestampMixin):
    """ERA5 reanalysis weather per grid cell."""
    __tablename__ = "weather_observations"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    grid_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)

    temperature: Mapped[Optional[float]] = mapped_column(Float, nullable=True)      # Kelvin
    wind_u: Mapped[Optional[float]] = mapped_column(Float, nullable=True)            # m/s eastward
    wind_v: Mapped[Optional[float]] = mapped_column(Float, nullable=True)            # m/s northward
    wind_speed: Mapped[Optional[float]] = mapped_column(Float, nullable=True)        # m/s
    wind_direction: Mapped[Optional[float]] = mapped_column(Float, nullable=True)    # degrees meteorological
    boundary_layer_height: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # m
    precipitation: Mapped[Optional[float]] = mapped_column(Float, nullable=True)     # m/hr
    relative_humidity: Mapped[Optional[float]] = mapped_column(Float, nullable=True) # %
    surface_pressure: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # Pa

    source: Mapped[str] = mapped_column(String(64), default="ERA5")

    __table_args__ = (
        UniqueConstraint("grid_id", "timestamp", "source", name="uq_weather_grid_time_src"),
    )


# ── Fire Events ───────────────────────────────────────────────
class FireEvent(Base, TimestampMixin):
    """FIRMS / VIIRS active fire detections."""
    __tablename__ = "fire_events"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geometry: Mapped[Optional[object]] = mapped_column(
        Geometry("POINT", srid=4326), nullable=True
    )
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    confidence: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)  # high/nominal/low
    frp: Mapped[Optional[float]] = mapped_column(Float, nullable=True)            # Fire Radiative Power MW
    satellite: Mapped[str] = mapped_column(String(64), nullable=False)
    acquisition_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)

    __table_args__ = (
        Index("ix_fire_events_geom", "geometry", postgresql_using="gist"),
        Index("ix_fire_events_time", "timestamp"),
    )


# ── HCHO Hotspots ─────────────────────────────────────────────
class HCHOHotspot(Base, TimestampMixin):
    """Detected HCHO hotspot clusters from DBSCAN."""
    __tablename__ = "hcho_hotspots"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    hotspot_id: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, index=True,
        default=lambda: str(uuid.uuid4())
    )
    date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    centroid_lat: Mapped[float] = mapped_column(Float, nullable=False)
    centroid_lon: Mapped[float] = mapped_column(Float, nullable=False)
    centroid: Mapped[Optional[object]] = mapped_column(
        Geometry("POINT", srid=4326), nullable=True
    )
    cluster_geometry: Mapped[Optional[object]] = mapped_column(
        Geometry("MULTIPOLYGON", srid=4326), nullable=True
    )
    mean_hcho: Mapped[float] = mapped_column(Float, nullable=False)
    max_hcho: Mapped[float] = mapped_column(Float, nullable=False)
    hcho_anomaly: Mapped[float] = mapped_column(Float, nullable=False)
    cluster_size: Mapped[int] = mapped_column(Integer, nullable=False)
    state: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)

    # Fire association
    nearby_fire_count: Mapped[int] = mapped_column(Integer, default=0)
    nearby_fire_frp_mean: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    fire_association: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    fire_association_confidence: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)

    __table_args__ = (
        Index("ix_hcho_hotspots_geom", "centroid", postgresql_using="gist"),
    )


# ── Grid Predictions ──────────────────────────────────────────
class GridPrediction(Base, TimestampMixin):
    """Surface PM2.5 / AQI predictions per grid cell per day."""
    __tablename__ = "grid_predictions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    grid_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)

    pm25_predicted: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pm25_uncertainty: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    aqi: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    aqi_category: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    model_name: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    model_version: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    dataset_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    feature_version: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    confidence: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)

    __table_args__ = (
        UniqueConstraint("grid_id", "timestamp", name="uq_prediction_grid_time"),
        Index("ix_grid_pred_time", "timestamp"),
    )


# ── Source Attribution ────────────────────────────────────────
class SourceAttribution(Base, TimestampMixin):
    """Evidence-scored source region candidates for a destination."""
    __tablename__ = "source_attributions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    dest_lat: Mapped[float] = mapped_column(Float, nullable=False)
    dest_lon: Mapped[float] = mapped_column(Float, nullable=False)
    date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    source_region: Mapped[str] = mapped_column(String(256), nullable=False)
    source_lat: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    source_lon: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    likelihood_score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[str] = mapped_column(String(32), nullable=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)

    evidence: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    transport_path: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)


# ── Transport Paths ───────────────────────────────────────────
class TransportPath(Base, TimestampMixin):
    """Wind-derived transport trajectory."""
    __tablename__ = "transport_paths"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    source_lat: Mapped[float] = mapped_column(Float, nullable=False)
    source_lon: Mapped[float] = mapped_column(Float, nullable=False)
    dest_lat: Mapped[float] = mapped_column(Float, nullable=False)
    dest_lon: Mapped[float] = mapped_column(Float, nullable=False)
    date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    path_geometry: Mapped[Optional[object]] = mapped_column(
        Geometry("LINESTRING", srid=4326), nullable=True
    )
    distance_km: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    travel_time_hours: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    wind_speed_mean: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    wind_direction_mean: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    alignment_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    waypoints: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    __table_args__ = (
        Index("ix_transport_paths_geom", "path_geometry", postgresql_using="gist"),
    )


# ── Model Registry ────────────────────────────────────────────
class ModelRegistry(Base, TimestampMixin):
    """Tracks trained ML model versions and metrics."""
    __tablename__ = "model_registry"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    model_version: Mapped[str] = mapped_column(String(32), nullable=False)
    artifact_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mlflow_run_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)

    mae: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    rmse: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    r2: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    bias: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    correlation: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    is_production: Mapped[bool] = mapped_column(Boolean, default=False)
    feature_schema: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    hyperparameters: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    training_date_start: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    training_date_end: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    trained_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint("model_name", "model_version", name="uq_model_name_version"),
    )


# ── Dataset Metadata ──────────────────────────────────────────
class DatasetMetadata(Base, TimestampMixin):
    """Tracks every ingested/processed dataset."""
    __tablename__ = "dataset_metadata"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    product: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)
    acquisition_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    processing_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    geographic_bounds: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    resolution: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    variables: Mapped[Optional[list]] = mapped_column(JSONB, nullable=True)
    record_count: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    quality_info: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    processing_version: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    file_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="ok")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
