"""API v1 router aggregator."""
from fastapi import APIRouter

from app.api.v1 import aqi, hcho, fire, transport, attribution, models, datasets, overview

api_router = APIRouter()

api_router.include_router(overview.router, prefix="/overview", tags=["overview"])
api_router.include_router(aqi.router, prefix="/aqi", tags=["aqi"])
api_router.include_router(hcho.router, prefix="/hcho", tags=["hcho"])
api_router.include_router(fire.router, prefix="/fire", tags=["fire"])
api_router.include_router(transport.router, prefix="/transport", tags=["transport"])
api_router.include_router(attribution.router, prefix="/attribution", tags=["attribution"])
api_router.include_router(models.router, prefix="/models", tags=["models"])
api_router.include_router(datasets.router, prefix="/datasets", tags=["datasets"])
