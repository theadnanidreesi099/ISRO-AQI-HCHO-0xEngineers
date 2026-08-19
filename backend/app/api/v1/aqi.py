"""AQI API endpoints."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

import structlog
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models import GridPrediction
from app.schemas.responses import AQILocationResponse, AQIMapResponse
from app.core.config import settings

router = APIRouter()
logger = structlog.get_logger(__name__)


@router.get("/map", response_model=AQIMapResponse)
async def get_aqi_map(
    date: Optional[str] = Query(None, description="Date YYYY-MM-DD (default: latest)"),
    lat_min: float = Query(settings.INDIA_LAT_MIN, ge=-90, le=90),
    lat_max: float = Query(settings.INDIA_LAT_MAX, ge=-90, le=90),
    lon_min: float = Query(settings.INDIA_LON_MIN, ge=-180, le=180),
    lon_max: float = Query(settings.INDIA_LON_MAX, ge=-180, le=180),
    limit: int = Query(5000, ge=1, le=10000),
    db: AsyncSession = Depends(get_db),
):
    """
    Get AQI / PM2.5 predictions for a spatial bounding box and date.

    Returns a grid of predictions for rendering on the map.
    Data is from the production model inference pipeline.
    """
    # Resolve date
    if date:
        try:
            target_dt = datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            raise HTTPException(400, "Invalid date format. Use YYYY-MM-DD")
    else:
        # Get latest available date
        latest = await db.scalar(select(func.max(GridPrediction.timestamp)))
        if not latest:
            raise HTTPException(404, "No prediction data available")
        target_dt = latest

    # Query predictions within bounding box
    stmt = (
        select(GridPrediction)
        .where(
            and_(
                GridPrediction.timestamp == target_dt,
                GridPrediction.latitude >= lat_min,
                GridPrediction.latitude <= lat_max,
                GridPrediction.longitude >= lon_min,
                GridPrediction.longitude <= lon_max,
                GridPrediction.pm25_predicted.isnot(None),
            )
        )
        .limit(limit)
    )
    result = await db.execute(stmt)
    predictions = result.scalars().all()

    cells = [
        AQILocationResponse(
            latitude=p.latitude,
            longitude=p.longitude,
            timestamp=p.timestamp,
            pm25_predicted=p.pm25_predicted,
            pm25_uncertainty=p.pm25_uncertainty,
            aqi=p.aqi,
            aqi_category=p.aqi_category,
            model_name=p.model_name,
            model_version=p.model_version,
            confidence=p.confidence,
            data_mode="demo" if settings.DEMO_MODE else "real",
        )
        for p in predictions
    ]

    return AQIMapResponse(
        date=target_dt.strftime("%Y-%m-%d"),
        resolution=settings.GRID_RESOLUTION,
        bounding_box={"lat_min": lat_min, "lat_max": lat_max, "lon_min": lon_min, "lon_max": lon_max},
        cells=cells,
        total_cells=len(cells),
        data_mode="demo" if settings.DEMO_MODE else "real",
    )


@router.get("/location/{lat}/{lon}", response_model=AQILocationResponse)
async def get_aqi_location(
    lat: float,
    lon: float,
    date: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """
    Get AQI / PM2.5 for the nearest grid cell to (lat, lon).
    """
    if not (settings.INDIA_LAT_MIN <= lat <= settings.INDIA_LAT_MAX):
        raise HTTPException(400, f"Latitude {lat} outside India bounds")
    if not (settings.INDIA_LON_MIN <= lon <= settings.INDIA_LON_MAX):
        raise HTTPException(400, f"Longitude {lon} outside India bounds")

    # Snap to nearest grid
    res = settings.GRID_RESOLUTION
    snap_lat = round(round(lat / res) * res, 1)
    snap_lon = round(round(lon / res) * res, 1)
    grid_id = f"{snap_lat}_{snap_lon}"

    if date:
        try:
            target_dt = datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            raise HTTPException(400, "Invalid date format")
    else:
        latest = await db.scalar(
            select(func.max(GridPrediction.timestamp))
            .where(GridPrediction.grid_id == grid_id)
        )
        target_dt = latest

    if not target_dt:
        raise HTTPException(404, f"No data for grid cell near ({lat}, {lon})")

    stmt = select(GridPrediction).where(
        and_(
            GridPrediction.grid_id == grid_id,
            GridPrediction.timestamp == target_dt,
        )
    )
    result = await db.execute(stmt)
    pred = result.scalar_one_or_none()

    if not pred:
        raise HTTPException(404, f"No prediction for ({snap_lat}, {snap_lon}) on {target_dt.date()}")

    return AQILocationResponse(
        latitude=pred.latitude,
        longitude=pred.longitude,
        timestamp=pred.timestamp,
        pm25_predicted=pred.pm25_predicted,
        pm25_uncertainty=pred.pm25_uncertainty,
        aqi=pred.aqi,
        aqi_category=pred.aqi_category,
        model_name=pred.model_name,
        model_version=pred.model_version,
        confidence=pred.confidence,
        data_mode="demo" if settings.DEMO_MODE else "real",
    )
