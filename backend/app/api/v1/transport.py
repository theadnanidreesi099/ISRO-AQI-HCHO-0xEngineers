"""Transport trajectory API endpoints."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models import WeatherObservation
from app.schemas.responses import TransportPathResponse
from app.transport.wind_model import source_to_destination_transport
from app.core.config import settings

router = APIRouter()


@router.get("", response_model=TransportPathResponse)
async def get_transport(
    source_lat: float = Query(..., description="Source latitude"),
    source_lon: float = Query(..., description="Source longitude"),
    dest_lat: float = Query(..., description="Destination latitude"),
    dest_lon: float = Query(..., description="Destination longitude"),
    date: Optional[str] = Query(None, description="Date YYYY-MM-DD"),
    db: AsyncSession = Depends(get_db),
):
    """
    Compute wind transport trajectory from source to destination.

    Uses ERA5 wind vectors at the source location.
    Returns waypoints, distance, travel time, and alignment score.

    DISCLAIMER: This is a simplified kinematic trajectory, not a full
    atmospheric dispersion simulation.
    """
    # Resolve date
    if date:
        try:
            target_dt = datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            raise HTTPException(400, "Invalid date format")
    else:
        from sqlalchemy import func
        latest = await db.scalar(select(func.max(WeatherObservation.timestamp)))
        target_dt = latest

    # Get nearest weather observation to source
    res = settings.GRID_RESOLUTION
    snap_lat = round(round(source_lat / res) * res, 1)
    snap_lon = round(round(source_lon / res) * res, 1)
    grid_id = f"{snap_lat}_{snap_lon}"

    stmt = select(WeatherObservation).where(
        and_(
            WeatherObservation.grid_id == grid_id,
            WeatherObservation.timestamp == target_dt,
        )
    )
    result = await db.execute(stmt)
    weather = result.scalar_one_or_none()

    if weather:
        wind_u = weather.wind_u or 3.0
        wind_v = weather.wind_v or -2.0
    else:
        # Fallback: typical winter NW wind
        wind_u, wind_v = 3.0, -2.0

    transport = source_to_destination_transport(
        source_lat, source_lon,
        dest_lat, dest_lon,
        wind_u, wind_v,
    )

    return TransportPathResponse(
        source_lat=transport.source_lat,
        source_lon=transport.source_lon,
        dest_lat=transport.dest_lat,
        dest_lon=transport.dest_lon,
        date=target_dt.strftime("%Y-%m-%d") if target_dt else "unknown",
        distance_km=transport.distance_km,
        travel_time_hours=transport.travel_time_hours,
        wind_speed_mean=transport.wind_speed_mean,
        wind_direction_mean=transport.wind_direction_mean,
        alignment_score=transport.alignment_score,
        waypoints=transport.waypoints,
    )
