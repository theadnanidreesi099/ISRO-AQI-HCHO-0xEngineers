"""Fire activity API endpoints."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models import FireEvent
from app.schemas.responses import FireEventResponse, FireActivityResponse
from app.core.config import settings

router = APIRouter()


@router.get("/activity", response_model=FireActivityResponse)
async def get_fire_activity(
    date: Optional[str] = Query(None),
    lat_min: float = Query(settings.INDIA_LAT_MIN),
    lat_max: float = Query(settings.INDIA_LAT_MAX),
    lon_min: float = Query(settings.INDIA_LON_MIN),
    lon_max: float = Query(settings.INDIA_LON_MAX),
    limit: int = Query(2000, ge=1, le=5000),
    db: AsyncSession = Depends(get_db),
):
    """Get active fire events for a date and bounding box."""
    if date:
        try:
            target_dt = datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            raise HTTPException(400, "Invalid date format")
    else:
        latest = await db.scalar(select(func.max(FireEvent.timestamp)))
        if not latest:
            raise HTTPException(404, "No fire data available")
        target_dt = latest

    stmt = select(FireEvent).where(
        and_(
            FireEvent.timestamp == target_dt,
            FireEvent.latitude >= lat_min,
            FireEvent.latitude <= lat_max,
            FireEvent.longitude >= lon_min,
            FireEvent.longitude <= lon_max,
        )
    ).limit(limit)

    result = await db.execute(stmt)
    fires = result.scalars().all()

    frp_values = [f.frp for f in fires if f.frp is not None]
    mean_frp = float(sum(frp_values) / len(frp_values)) if frp_values else None
    max_frp = max(frp_values) if frp_values else None

    # Compute approximate density (fires per degree²)
    bbox_area = (lat_max - lat_min) * (lon_max - lon_min)
    density = len(fires) / max(bbox_area, 0.01)

    return FireActivityResponse(
        date=target_dt.strftime("%Y-%m-%d"),
        fires=[FireEventResponse.model_validate(f) for f in fires],
        total_fires=len(fires),
        fire_density=round(density, 4),
        mean_frp=round(mean_frp, 1) if mean_frp else None,
        max_frp=round(max_frp, 1) if max_frp else None,
    )
