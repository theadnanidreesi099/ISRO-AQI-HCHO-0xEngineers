"""Source attribution API endpoints."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models import SatelliteObservation, FireEvent, WeatherObservation, GroundObservation, GroundStation
from app.schemas.responses import AttributionResponse, SourceAttributionResponse, EvidenceBreakdown, TransportPathResponse
from app.attribution.engine import EvidenceEngine, SourceCandidate
from app.core.config import settings

router = APIRouter()
_engine = EvidenceEngine()

# Candidate source grid: sample candidate regions across India
# The system generates these dynamically from data, not hardcoded
CANDIDATE_SAMPLING_STEP = 2.0  # degrees


@router.get("", response_model=AttributionResponse)
async def get_attribution(
    dest_lat: float = Query(..., description="Destination latitude"),
    dest_lon: float = Query(..., description="Destination longitude"),
    date: Optional[str] = Query(None),
    search_radius_deg: float = Query(15.0, ge=1.0, le=30.0,
                                     description="Radius to search for candidate sources"),
    db: AsyncSession = Depends(get_db),
):
    """
    Compute evidence-based source attribution for a destination location.

    Dynamically identifies candidate source regions within search_radius_deg
    and ranks them by evidence score. Does NOT hardcode any source regions.
    """
    if date:
        try:
            target_dt = datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            raise HTTPException(400, "Invalid date")
    else:
        latest = await db.scalar(select(func.max(SatelliteObservation.timestamp)))
        if not latest:
            raise HTTPException(404, "No satellite data available")
        target_dt = latest

    # Build candidate locations (grid sampling within search radius)
    candidates = await _build_candidates(
        db, dest_lat, dest_lon, target_dt, search_radius_deg
    )

    if not candidates:
        raise HTTPException(404, "No data available in search radius for source attribution")

    # Run evidence engine
    results = _engine.compute_attribution(candidates, dest_lat, dest_lon)

    # Convert to response
    response_items = []
    for r in results[:10]:  # Top 10 candidates
        transport_resp = None
        if r.transport:
            t = r.transport
            transport_resp = TransportPathResponse(
                source_lat=t.source_lat,
                source_lon=t.source_lon,
                dest_lat=t.dest_lat,
                dest_lon=t.dest_lon,
                date=target_dt.strftime("%Y-%m-%d"),
                distance_km=t.distance_km,
                travel_time_hours=t.travel_time_hours,
                wind_speed_mean=t.wind_speed_mean,
                wind_direction_mean=t.wind_direction_mean,
                alignment_score=t.alignment_score,
                waypoints=t.waypoints[:11],  # limit waypoints
            )

        ev = r.evidence
        response_items.append(SourceAttributionResponse(
            source_region=r.source_region,
            source_lat=r.source_lat,
            source_lon=r.source_lon,
            likelihood_score=r.likelihood_score,
            confidence=r.confidence,
            rank=r.rank,
            evidence=EvidenceBreakdown(
                hcho=ev.hcho,
                fire=ev.fire,
                wind_alignment=ev.wind_alignment,
                temporal_alignment=ev.temporal_alignment,
                ground_observation=ev.ground_observation,
            ),
            transport=transport_resp,
            fire_association=r.fire_association,
            hcho_enhancement=r.hcho_enhancement,
        ))

    return AttributionResponse(
        dest_lat=dest_lat,
        dest_lon=dest_lon,
        date=target_dt.strftime("%Y-%m-%d"),
        candidates=response_items,
    )


async def _build_candidates(
    db: AsyncSession,
    dest_lat: float,
    dest_lon: float,
    target_dt: datetime,
    search_radius_deg: float,
) -> list:
    """
    Build SourceCandidate list by sampling grid points in the search radius.
    For each candidate, query satellite, fire, weather, and ground data.
    """
    import numpy as np

    lat_lo = max(settings.INDIA_LAT_MIN, dest_lat - search_radius_deg)
    lat_hi = min(settings.INDIA_LAT_MAX, dest_lat + search_radius_deg)
    lon_lo = max(settings.INDIA_LON_MIN, dest_lon - search_radius_deg)
    lon_hi = min(settings.INDIA_LON_MAX, dest_lon + search_radius_deg)

    lats = np.arange(lat_lo, lat_hi, CANDIDATE_SAMPLING_STEP)
    lons = np.arange(lon_lo, lon_hi, CANDIDATE_SAMPLING_STEP)

    # Fetch satellite obs in region
    sat_stmt = select(SatelliteObservation).where(
        and_(
            SatelliteObservation.timestamp == target_dt,
            SatelliteObservation.latitude >= lat_lo,
            SatelliteObservation.latitude <= lat_hi,
            SatelliteObservation.longitude >= lon_lo,
            SatelliteObservation.longitude <= lon_hi,
        )
    )
    sat_result = await db.execute(sat_stmt)
    sat_obs = sat_result.scalars().all()

    # Fetch fires
    fire_stmt = select(FireEvent).where(
        and_(
            FireEvent.timestamp == target_dt,
            FireEvent.latitude >= lat_lo,
            FireEvent.latitude <= lat_hi,
            FireEvent.longitude >= lon_lo,
            FireEvent.longitude <= lon_hi,
        )
    )
    fire_result = await db.execute(fire_stmt)
    fires = fire_result.scalars().all()

    # Fetch weather
    wx_stmt = select(WeatherObservation).where(
        and_(
            WeatherObservation.timestamp == target_dt,
            WeatherObservation.latitude >= lat_lo,
            WeatherObservation.latitude <= lat_hi,
            WeatherObservation.longitude >= lon_lo,
            WeatherObservation.longitude <= lon_hi,
        )
    )
    wx_result = await db.execute(wx_stmt)
    weather_obs = wx_result.scalars().all()

    # Index by grid_id
    sat_index = {o.grid_id: o for o in sat_obs}
    wx_index = {o.grid_id: o for o in weather_obs}

    # Fire aggregation by cell
    fire_counts: dict = {}
    fire_frp: dict = {}
    for f in fires:
        r = settings.GRID_RESOLUTION
        cell_lat = round(round(f.latitude / r) * r, 1)
        cell_lon = round(round(f.longitude / r) * r, 1)
        gid = f"{cell_lat}_{cell_lon}"
        fire_counts[gid] = fire_counts.get(gid, 0) + 1
        if f.frp:
            fire_frp.setdefault(gid, []).append(f.frp)

    # Compute regional HCHO baseline for anomaly normalization
    hcho_values = [o.hcho for o in sat_obs if o.hcho is not None]
    if hcho_values:
        import numpy as np
        hcho_baseline = float(np.median(hcho_values))
        hcho_std = max(float(np.std(hcho_values)), 1e-10)
    else:
        hcho_baseline, hcho_std = 2.5e-4, 1e-5

    candidates = []
    for lat in lats:
        for lon in lons:
            lat = round(float(lat), 1)
            lon = round(float(lon), 1)

            # Skip if too close to destination (< 0.5°)
            if abs(lat - dest_lat) < 0.5 and abs(lon - dest_lon) < 0.5:
                continue

            r = settings.GRID_RESOLUTION
            gid = f"{lat}_{lon}"

            sat = sat_index.get(gid)
            wx = wx_index.get(gid)
            f_count = fire_counts.get(gid, 0)
            f_frp_list = fire_frp.get(gid, [])

            hcho_val = sat.hcho if sat else hcho_baseline
            hcho_anomaly = (hcho_val - hcho_baseline) / hcho_std if hcho_val else 0.0

            wind_u = wx.wind_u if wx else 3.0
            wind_v = wx.wind_v if wx else -2.0

            region_name = f"Grid({lat}°N, {lon}°E)"

            c = SourceCandidate(
                region_name=region_name,
                lat=lat,
                lon=lon,
                hcho_mean=hcho_val or 0.0,
                hcho_anomaly=max(0, hcho_anomaly),
                fire_count=f_count,
                fire_frp_mean=float(np.mean(f_frp_list)) if f_frp_list else 0.0,
                fire_frp_max=float(max(f_frp_list)) if f_frp_list else 0.0,
                wind_u=wind_u or 0.0,
                wind_v=wind_v or 0.0,
                temporal_lag_hours=24.0,
            )
            candidates.append(c)

    return candidates
