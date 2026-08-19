"""Model performance and comparison endpoints."""
from __future__ import annotations

import json
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models import ModelRegistry
from app.schemas.responses import ModelMetrics, ModelComparisonResponse
from app.core.config import settings

router = APIRouter()


@router.get("", response_model=ModelComparisonResponse)
async def get_models(db: AsyncSession = Depends(get_db)):
    """Get all model versions with metrics and production status."""
    stmt = select(ModelRegistry).order_by(ModelRegistry.r2.desc().nulls_last())
    result = await db.execute(stmt)
    models = result.scalars().all()

    if not models:
        raise HTTPException(404, "No model data available")

    production_model = next((m for m in models if m.is_production), models[0])
    metrics = [ModelMetrics.model_validate(m) for m in models]

    # Retrieve feature importances from model_selection.json if present
    meta_path = Path(settings.MODEL_ARTIFACTS_DIR) / "model_selection.json"
    feature_importance = {}

    if meta_path.exists():
        try:
            with open(meta_path, "r") as f:
                meta = json.load(f)
                feature_importance = meta.get("feature_importance", {})
        except Exception:
            feature_importance = {}

    return ModelComparisonResponse(
        production_model=production_model.model_name,
        selection_basis=(
            f"{production_model.model_name} selected as production model "
            f"with R²={production_model.r2:.3f}, RMSE={production_model.rmse:.1f} μg/m³ "
            f"on temporal holdout validation."
        ),
        models=metrics,
        feature_importance=feature_importance,
    )


@router.get("/metrics", response_model=list[ModelMetrics])
async def get_model_metrics(db: AsyncSession = Depends(get_db)):
    """Get raw metrics for all model versions."""
    stmt = select(ModelRegistry)
    result = await db.execute(stmt)
    models = result.scalars().all()
    return [ModelMetrics.model_validate(m) for m in models]
