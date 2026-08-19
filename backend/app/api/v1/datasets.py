"""Dataset status API endpoints."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models import DatasetMetadata
from app.schemas.responses import DataSourceStatus, DatasetStatusResponse
from app.core.config import settings

router = APIRouter()


@router.get("/status", response_model=DatasetStatusResponse)
async def get_dataset_status(db: AsyncSession = Depends(get_db)):
    """Get the status of all data sources."""
    stmt = select(DatasetMetadata).order_by(DatasetMetadata.source)
    result = await db.execute(stmt)
    datasets = result.scalars().all()

    sources = []
    for d in datasets:
        sources.append(DataSourceStatus(
            source=d.source,
            product=d.product,
            latest_acquisition=d.acquisition_date,
            record_count=d.record_count,
            status=d.status,
            error_message=d.error_message,
            coverage_pct=85.0 if d.status == "demo" else None,
        ))

    healthy = sum(1 for s in sources if s.status in ("ok", "demo"))

    return DatasetStatusResponse(
        demo_mode=settings.DEMO_MODE,
        sources=sources,
        last_updated=datetime.now(timezone.utc),
    )
