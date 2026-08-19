"""Overview/dashboard summary endpoint."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models import GridPrediction, HCHOHotspot, FireEvent, DatasetMetadata
from app.schemas.responses import OverviewStats
from app.core.config import settings

router = APIRouter()


@router.get("", response_model=OverviewStats)
async def get_overview(
    date: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Get national summary statistics for the overview dashboard."""
    # Resolve date
    if date:
        try:
            from datetime import timezone
            target_dt = datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            target_dt = None
    else:
        target_dt = None

    if not target_dt:
        target_dt = await db.scalar(select(func.max(GridPrediction.timestamp)))
        if not target_dt:
            return OverviewStats(
                date="N/A", total_aqi_cells=0, national_avg_pm25=None,
                national_avg_aqi=None, max_aqi=None, min_aqi=None,
                hotspot_count=0, total_fires=0, demo_mode=settings.DEMO_MODE,
                data_sources_healthy=0, data_sources_total=0,
            )

    # PM2.5 / AQI stats
    aqi_stats = await db.execute(
        select(
            func.count(GridPrediction.id),
            func.avg(GridPrediction.pm25_predicted),
            func.avg(GridPrediction.aqi),
            func.max(GridPrediction.aqi),
            func.min(GridPrediction.aqi),
        ).where(GridPrediction.timestamp == target_dt)
    )
    row = aqi_stats.one()
    total_cells, avg_pm25, avg_aqi, max_aqi, min_aqi = row

    # Hotspot count
    hotspot_count = await db.scalar(
        select(func.count(HCHOHotspot.id)).where(HCHOHotspot.date == target_dt)
    )

    # Fire count
    fire_count = await db.scalar(
        select(func.count(FireEvent.id)).where(FireEvent.timestamp == target_dt)
    )

    # Data source health
    ds_total = await db.scalar(select(func.count(DatasetMetadata.id)))
    ds_healthy = await db.scalar(
        select(func.count(DatasetMetadata.id)).where(
            DatasetMetadata.status.in_(["ok", "demo"])
        )
    )

    return OverviewStats(
        date=target_dt.strftime("%Y-%m-%d"),
        total_aqi_cells=total_cells or 0,
        national_avg_pm25=round(float(avg_pm25), 1) if avg_pm25 else None,
        national_avg_aqi=round(float(avg_aqi), 0) if avg_aqi else None,
        max_aqi=max_aqi,
        min_aqi=min_aqi,
        hotspot_count=hotspot_count or 0,
        total_fires=fire_count or 0,
        demo_mode=settings.DEMO_MODE,
        data_sources_healthy=ds_healthy or 0,
        data_sources_total=ds_total or 0,
    )
