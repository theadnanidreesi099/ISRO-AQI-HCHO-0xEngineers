"""
Demo Data Seeder
================
Generates realistic, deterministic sample data for India that passes through
the SAME pipeline as real data. No separate fake dashboard implementation.

Data represents a representative winter pollution episode (Nov–Dec)
with realistic spatial patterns:
  - High PM2.5 in Indo-Gangetic Plain (Delhi, Punjab, Haryana, UP)
  - HCHO hotspots corresponding to fire clusters in stubble-burning belt
  - Realistic wind patterns (NW flow in winter)
  - CPCB-like station observations

All values are physically plausible but are NOT real observations.
The system clearly indicates demo mode in all API responses.
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone, timedelta
from typing import List

import numpy as np
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.db.models import (
    GridCell, GroundStation, GroundObservation,
    SatelliteObservation, WeatherObservation, FireEvent,
    HCHOHotspot, GridPrediction, ModelRegistry, DatasetMetadata
)
from app.services.aqi_engine import pm25_to_aqi

logger = logging.getLogger(__name__)

# Reproducible seed
RNG = np.random.default_rng(42)

# India grid parameters
GRID_RES = 0.1
LAT_MIN, LAT_MAX = 8.0, 37.5
LON_MIN, LON_MAX = 68.0, 97.5

# Demo dates: 5 days of data
BASE_DATE = datetime(2024, 11, 15, tzinfo=timezone.utc)
DEMO_DATES = [BASE_DATE + timedelta(days=d) for d in range(5)]

# IGP pollution corridor: lat 24–32, lon 74–88
IGP_LAT_MIN, IGP_LAT_MAX = 24.0, 32.0
IGP_LON_MIN, IGP_LON_MAX = 74.0, 88.0

# Fire/HCHO hotspot belt: stubble burning in Punjab/Haryana
FIRE_BELT_LAT_MIN, FIRE_BELT_LAT_MAX = 28.0, 32.0
FIRE_BELT_LON_MIN, FIRE_BELT_LON_MAX = 74.0, 80.0


def _in_igp(lat: float, lon: float) -> bool:
    return IGP_LAT_MIN <= lat <= IGP_LAT_MAX and IGP_LON_MIN <= lon <= IGP_LON_MAX


def _in_fire_belt(lat: float, lon: float) -> bool:
    return FIRE_BELT_LAT_MIN <= lat <= FIRE_BELT_LAT_MAX and FIRE_BELT_LON_MIN <= lon <= FIRE_BELT_LON_MAX


def _pm25_for_cell(lat: float, lon: float, date_idx: int) -> float:
    """
    Spatially realistic PM2.5 (μg/m³).

    IGP: 80–200 μg/m³ (pollution hotspot)
    South India: 15–40 μg/m³ (clean)
    Other: 30–80 μg/m³
    """
    if _in_igp(lat, lon):
        base = 120.0
        noise = float(RNG.normal(0, 20))
        # Time trend: peak on day 2
        time_factor = 1.0 + 0.3 * np.exp(-((date_idx - 2) ** 2) / 2)
        return max(40.0, base * time_factor + noise)
    elif lat < 15.0:
        return max(10.0, float(RNG.normal(22, 5)))
    else:
        return max(20.0, float(RNG.normal(55, 15)))


def _hcho_for_cell(lat: float, lon: float, pm25: float) -> float:
    """
    TROPOMI HCHO column density (mol/m²).
    Elevated near fire belt, correlated with high PM2.5.
    """
    base = 2.5e-4  # typical background
    if _in_fire_belt(lat, lon):
        enhancement = float(RNG.uniform(3e-4, 8e-4))
    elif _in_igp(lat, lon):
        enhancement = pm25 * 1.5e-6
    else:
        enhancement = 0.0
    noise = float(RNG.normal(0, 2e-5))
    return max(0, base + enhancement + noise)


def _wind_for_cell(lat: float, lon: float, date_idx: int) -> tuple:
    """
    ERA5-like winter NW wind over India.
    u10: ~2–5 m/s (eastward), v10: ~-2 to -4 m/s (southward → NW flow)
    """
    u = float(RNG.normal(3.0, 1.0))   # eastward
    v = float(RNG.normal(-2.5, 0.8))  # northward (negative = blowing south)
    return u, v


DEMO_STATIONS = [
    ("CPCB_DEL_001", "Anand Vihar, Delhi", "Delhi", "Delhi", 28.6469, 77.3157),
    ("CPCB_DEL_002", "RK Puram, Delhi", "Delhi", "Delhi", 28.5640, 77.1878),
    ("CPCB_LKN_001", "Lucknow (Lalbagh)", "Uttar Pradesh", "Lucknow", 26.8582, 80.9199),
    ("CPCB_PUN_001", "Amritsar (Town Hall)", "Punjab", "Amritsar", 31.6355, 74.8715),
    ("CPCB_HAR_001", "Gurugram (Sector 51)", "Haryana", "Gurugram", 28.4595, 77.0266),
    ("CPCB_MUM_001", "Bandra (Mumbai)", "Maharashtra", "Mumbai", 19.0596, 72.8295),
    ("CPCB_CHE_001", "Manali (Chennai)", "Tamil Nadu", "Chennai", 13.1300, 80.2107),
    ("CPCB_KOL_001", "Rabindra Bharati (Kolkata)", "West Bengal", "Kolkata", 22.5954, 88.3629),
    ("CPCB_BNG_001", "BTM Layout (Bengaluru)", "Karnataka", "Bengaluru", 12.9054, 77.6169),
    ("CPCB_HYD_001", "Bollaram (Hyderabad)", "Telangana", "Hyderabad", 17.4604, 78.3990),
    ("CPCB_JAI_001", "Jaipur (Mansarovar)", "Rajasthan", "Jaipur", 26.8600, 75.7500),
    ("CPCB_PAT_001", "Patna (Khajpura)", "Bihar", "Patna", 25.6104, 85.1533),
    ("CPCB_BHO_001", "Bhopal (TT Nagar)", "Madhya Pradesh", "Bhopal", 23.2322, 77.4028),
    ("CPCB_AHM_001", "Ahmedabad (Bopal)", "Gujarat", "Ahmedabad", 22.9784, 72.5169),
    ("CPCB_KOC_001", "Ernakulam (Cochin)", "Kerala", "Kochi", 9.9312, 76.2673),
]


async def seed_demo_data(session: AsyncSession) -> None:
    """
    Seed all demo data into PostgreSQL.
    Idempotent: checks for existing data before inserting.
    """
    logger.info("Checking demo data...")

    # Check if already seeded
    existing = await session.scalar(select(func.count()).select_from(GroundStation))
    if existing and existing > 0:
        logger.info(f"Demo data already exists ({existing} stations). Skipping.")
        return

    logger.info("Seeding demo data...")

    await _seed_stations(session)
    await _seed_grid_cells(session)
    await _seed_fires(session)
    await _seed_hotspots(session)
    await _seed_model_registry(session)
    await _seed_dataset_metadata(session)

    logger.info("Demo data seeding complete.")


async def _seed_stations(session: AsyncSession) -> None:
    """Insert CPCB ground stations and observations."""
    for sid, name, state, city, lat, lon in DEMO_STATIONS:
        station = GroundStation(
            station_id=sid,
            station_name=name,
            city=city,
            state=state,
            latitude=lat,
            longitude=lon,
            is_active=True,
            data_source="CPCB-DEMO",
        )
        session.add(station)

        # Add observations for each demo date
        for d_idx, dt in enumerate(DEMO_DATES):
            pm25 = _pm25_for_cell(lat, lon, d_idx)
            aqi_val, aqi_cat = pm25_to_aqi(pm25)

            obs = GroundObservation(
                station_id=sid,
                timestamp=dt,
                pm25=round(pm25, 1),
                aqi=aqi_val,
                no2=round(float(RNG.uniform(20, 80)), 1) if _in_igp(lat, lon) else round(float(RNG.uniform(5, 30)), 1),
                so2=round(float(RNG.uniform(5, 40)), 1),
                co=round(float(RNG.uniform(0.5, 3.0)), 2),
                o3=round(float(RNG.uniform(30, 100)), 1),
                quality_flag=1,
            )
            session.add(obs)

    await session.flush()
    logger.info(f"Seeded {len(DEMO_STATIONS)} stations with {len(DEMO_STATIONS) * len(DEMO_DATES)} observations")


async def _seed_grid_cells(session: AsyncSession) -> None:
    """
    Insert a representative subset of grid cells (not full India to keep demo fast).
    Covers IGP + hotspot belt + major cities.
    """
    # Sample every 0.5° across India for demo (manageable size)
    sample_step = 0.5
    lats = np.arange(LAT_MIN, LAT_MAX, sample_step)
    lons = np.arange(LON_MIN, LON_MAX, sample_step)

    cell_count = 0
    for lat in lats:
        for lon in lons:
            lat = round(float(lat), 1)
            lon = round(float(lon), 1)
            grid_id = f"{lat:.1f}_{lon:.1f}"

            cell = GridCell(
                grid_id=grid_id,
                latitude=lat,
                longitude=lon,
            )
            session.add(cell)

            # Add predictions for each demo date
            for d_idx, dt in enumerate(DEMO_DATES):
                pm25 = _pm25_for_cell(lat, lon, d_idx)
                aqi_val, aqi_cat = pm25_to_aqi(pm25)
                u, v = _wind_for_cell(lat, lon, d_idx)

                hcho = _hcho_for_cell(lat, lon, pm25)
                uncertainty = pm25 * 0.15 + float(RNG.uniform(2, 8))

                pred = GridPrediction(
                    grid_id=grid_id,
                    timestamp=dt,
                    latitude=lat,
                    longitude=lon,
                    pm25_predicted=round(pm25, 1),
                    pm25_uncertainty=round(uncertainty, 1),
                    aqi=aqi_val,
                    aqi_category=aqi_cat or "Unknown",
                    model_name="XGBoost",
                    model_version="1.0-demo",
                    dataset_date=dt,
                    feature_version="1.0",
                    confidence="Moderate" if _in_igp(lat, lon) else "High",
                )
                session.add(pred)

                # Satellite obs
                sat_obs = SatelliteObservation(
                    grid_id=grid_id,
                    timestamp=dt,
                    latitude=lat,
                    longitude=lon,
                    hcho=round(hcho, 8),
                    no2=round(float(RNG.uniform(3e-5, 1.2e-4)), 8),
                    aod=round(float(RNG.uniform(0.1, 0.9)) if _in_igp(lat, lon) else float(RNG.uniform(0.05, 0.3)), 3),
                    hcho_quality=round(float(RNG.uniform(0.6, 1.0)), 2),
                    satellite="TROPOMI-DEMO",
                    product="S5P_RPRO_L2_HCHO",
                )
                session.add(sat_obs)

                # Weather obs
                temp_k = 288.0 + (lat - 20) * 0.5 + float(RNG.normal(0, 2))
                blh = float(RNG.uniform(200, 800) if d_idx > 2 else RNG.uniform(100, 400))
                speed = float(np.sqrt(u**2 + v**2))
                import math
                wd = (270.0 - math.degrees(math.atan2(v, u))) % 360.0

                wx = WeatherObservation(
                    grid_id=grid_id,
                    timestamp=dt,
                    latitude=lat,
                    longitude=lon,
                    temperature=round(temp_k, 1),
                    wind_u=round(u, 2),
                    wind_v=round(v, 2),
                    wind_speed=round(speed, 2),
                    wind_direction=round(wd, 1),
                    boundary_layer_height=round(blh, 0),
                    precipitation=round(float(RNG.uniform(0, 0.002)), 5),
                    source="ERA5-DEMO",
                )
                session.add(wx)

            cell_count += 1

    await session.flush()
    logger.info(f"Seeded {cell_count} grid cells")


async def _seed_fires(session: AsyncSession) -> None:
    """Insert FIRMS-like active fire events in the stubble burning belt."""
    fire_lats = np.arange(FIRE_BELT_LAT_MIN, FIRE_BELT_LAT_MAX, 0.3)
    fire_lons = np.arange(FIRE_BELT_LON_MIN, FIRE_BELT_LON_MAX, 0.3)

    count = 0
    for dt in DEMO_DATES[:3]:  # fires on first 3 days
        for lat in fire_lats:
            for lon in fire_lons:
                if RNG.random() < 0.35:  # 35% of cells have fire
                    fire = FireEvent(
                        latitude=round(float(lat) + float(RNG.uniform(-0.1, 0.1)), 4),
                        longitude=round(float(lon) + float(RNG.uniform(-0.1, 0.1)), 4),
                        timestamp=dt,
                        confidence=RNG.choice(["high", "nominal", "nominal", "low"]),
                        frp=round(float(RNG.uniform(10, 500)), 1),
                        satellite=RNG.choice(["MODIS", "VIIRS", "SUOMI-NPP"]),
                        acquisition_date=dt,
                        state=RNG.choice(["Punjab", "Haryana", "Uttar Pradesh"]),
                    )
                    session.add(fire)
                    count += 1

    await session.flush()
    logger.info(f"Seeded {count} fire events")


async def _seed_hotspots(session: AsyncSession) -> None:
    """Insert pre-detected HCHO hotspots for demo dates."""
    hotspot_centers = [
        (30.5, 75.5, "Punjab"),
        (29.8, 76.8, "Haryana"),
        (28.9, 77.9, "Uttar Pradesh"),
        (31.2, 74.9, "Punjab"),
        (27.5, 78.5, "Uttar Pradesh"),
    ]

    for dt in DEMO_DATES[:3]:
        for h_lat, h_lon, state in hotspot_centers:
            if RNG.random() < 0.7:  # not every hotspot every day
                mean_hcho = round(float(RNG.uniform(5e-4, 9e-4)), 8)
                max_hcho = round(mean_hcho * float(RNG.uniform(1.2, 1.8)), 8)
                anomaly = round(float(RNG.uniform(2.0, 5.0)), 2)

                hotspot = HCHOHotspot(
                    hotspot_id=str(uuid.uuid4()),
                    date=dt,
                    centroid_lat=round(h_lat + float(RNG.normal(0, 0.1)), 4),
                    centroid_lon=round(h_lon + float(RNG.normal(0, 0.1)), 4),
                    mean_hcho=mean_hcho,
                    max_hcho=max_hcho,
                    hcho_anomaly=anomaly,
                    cluster_size=int(RNG.integers(5, 25)),
                    state=state,
                    nearby_fire_count=int(RNG.integers(3, 50)),
                    nearby_fire_frp_mean=round(float(RNG.uniform(20, 200)), 1),
                    fire_association="Potential agricultural residue burning",
                    fire_association_confidence="Moderate",
                )
                session.add(hotspot)

    await session.flush()
    logger.info("Seeded HCHO hotspots")


async def _seed_model_registry(session: AsyncSession) -> None:
    """Insert demo trained model metadata."""
    models = [
        {
            "model_name": "RandomForest",
            "model_version": "1.0-demo",
            "mae": 12.3, "rmse": 18.7, "r2": 0.72, "bias": -1.2, "correlation": 0.85,
            "is_production": False,
            "notes": "Demo baseline model",
        },
        {
            "model_name": "XGBoost",
            "model_version": "1.0-demo",
            "mae": 9.8, "rmse": 15.2, "r2": 0.81, "bias": 0.5, "correlation": 0.91,
            "is_production": True,
            "notes": "Primary production model (best validation R²)",
        },
        {
            "model_name": "CNN-LSTM",
            "model_version": "1.0-demo",
            "mae": 10.4, "rmse": 16.1, "r2": 0.79, "bias": -0.8, "correlation": 0.89,
            "is_production": False,
            "notes": "Spatio-temporal deep learning model",
        },
    ]

    for m in models:
        reg = ModelRegistry(
            model_name=m["model_name"],
            model_version=m["model_version"],
            mae=m["mae"], rmse=m["rmse"], r2=m["r2"],
            bias=m["bias"], correlation=m["correlation"],
            is_production=m["is_production"],
            trained_at=datetime.now(timezone.utc),
            notes=m["notes"],
            feature_schema={"features": ["aod", "hcho", "no2", "wind_speed", "wind_direction",
                                         "boundary_layer_height", "temperature", "fire_count",
                                         "fire_density", "fire_frp_mean"]},
        )
        session.add(reg)

    await session.flush()
    logger.info("Seeded model registry")


async def _seed_dataset_metadata(session: AsyncSession) -> None:
    """Insert dataset provenance metadata."""
    sources = [
        {"source": "TROPOMI", "product": "S5P_RPRO_L2_HCHO", "status": "demo",
         "variables": ["hcho", "no2", "so2", "co", "o3"]},
        {"source": "MODIS", "product": "MOD04_L2", "status": "demo",
         "variables": ["aod"]},
        {"source": "ERA5", "product": "reanalysis-era5-single-levels", "status": "demo",
         "variables": ["u10", "v10", "t2m", "blh", "tp"]},
        {"source": "FIRMS", "product": "VIIRS_SNPP_NRT", "status": "demo",
         "variables": ["frp", "confidence", "latitude", "longitude"]},
        {"source": "CPCB", "product": "NAMP_Stations", "status": "demo",
         "variables": ["pm25", "pm10", "no2", "so2", "co", "o3", "aqi"]},
    ]

    for s in sources:
        meta = DatasetMetadata(
            source=s["source"],
            product=s["product"],
            acquisition_date=BASE_DATE,
            processing_date=datetime.now(timezone.utc),
            geographic_bounds={
                "lat_min": LAT_MIN, "lat_max": LAT_MAX,
                "lon_min": LON_MIN, "lon_max": LON_MAX,
            },
            resolution=GRID_RES,
            variables=s["variables"],
            record_count=1000,
            quality_info={"quality_threshold": 0.5, "cloud_fraction_max": 0.3},
            processing_version="1.0",
            status=s["status"],
        )
        session.add(meta)

    await session.flush()
    logger.info("Seeded dataset metadata")
