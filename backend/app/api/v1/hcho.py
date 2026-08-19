"""HCHO hotspot API endpoints."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models import HCHOHotspot
from app.schemas.responses import HCHOHotspotResponse, HCHOMapResponse
from app.core.config import settings

router = APIRouter()


@router.get("/hotspots", response_model=HCHOMapResponse)
async def get_hcho_hotspots(
    date: Optional[str] = Query(None),
    lat_min: float = Query(settings.INDIA_LAT_MIN),
    lat_max: float = Query(settings.INDIA_LAT_MAX),
    lon_min: float = Query(settings.INDIA_LON_MIN),
    lon_max: float = Query(settings.INDIA_LON_MAX),
    db: AsyncSession = Depends(get_db),
):
    """Get HCHO hotspot clusters for a date and bounding box."""
    if date:
        try:
            target_dt = datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            raise HTTPException(400, "Invalid date format")
    else:
        latest = await db.scalar(select(func.max(HCHOHotspot.date)))
        if not latest:
            raise HTTPException(404, "No hotspot data available")
        target_dt = latest

    stmt = select(HCHOHotspot).where(
        and_(
            HCHOHotspot.date == target_dt,
            HCHOHotspot.centroid_lat >= lat_min,
            HCHOHotspot.centroid_lat <= lat_max,
            HCHOHotspot.centroid_lon >= lon_min,
            HCHOHotspot.centroid_lon <= lon_max,
        )
    ).order_by(HCHOHotspot.hcho_anomaly.desc())

    result = await db.execute(stmt)
    hotspots = result.scalars().all()

    items = [HCHOHotspotResponse.model_validate(h) for h in hotspots]

    max_hcho = max((h.max_hcho for h in hotspots), default=None)
    mean_hcho = float(sum(h.mean_hcho for h in hotspots) / len(hotspots)) if hotspots else None

    return HCHOMapResponse(
        date=target_dt.strftime("%Y-%m-%d"),
        hotspots=items,
        total_hotspots=len(items),
        max_hcho_value=max_hcho,
        mean_hcho_value=mean_hcho,
    )


@router.get("/hotspots/{hotspot_id}", response_model=HCHOHotspotResponse)
async def get_hotspot(
    hotspot_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get details for a specific HCHO hotspot."""
    stmt = select(HCHOHotspot).where(HCHOHotspot.hotspot_id == hotspot_id)
    result = await db.execute(stmt)
    hotspot = result.scalar_one_or_none()

    if not hotspot:
        raise HTTPException(404, f"Hotspot {hotspot_id} not found")

    return HCHOHotspotResponse.model_validate(hotspot)
