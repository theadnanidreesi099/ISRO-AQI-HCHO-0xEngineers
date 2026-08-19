"""
AQI & HCHO Platform – FastAPI Application Entry Point
"""
from __future__ import annotations

import structlog
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.logging import configure_logging
from app.db.session import engine, AsyncSessionLocal
from app.db.base import Base
from app.api.v1.router import api_router

configure_logging()
logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup / shutdown lifecycle."""
    logger.info("startup", project=settings.PROJECT_NAME, env=settings.APP_ENV)

    # Create tables if they don't exist (migrations handle production)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        logger.info("database_tables_verified")

    # Seed demo data if in demo mode
    if settings.DEMO_MODE:
        from app.data.demo.seeder import seed_demo_data
        async with AsyncSessionLocal() as session:
            await seed_demo_data(session)
        logger.info("demo_data_seeded")

    yield

    logger.info("shutdown")
    await engine.dispose()


def create_application() -> FastAPI:
    app = FastAPI(
        title=settings.PROJECT_NAME,
        description=(
            "Surface AQI & HCHO Hotspot Analysis Platform over India. "
            "Satellite + Ground + Weather + Fire → PM2.5 → AQI → HCHO → Source Attribution."
        ),
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routers
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    @app.get("/health", tags=["health"])
    async def health() -> dict:
        return {
            "status": "healthy",
            "project": settings.PROJECT_NAME,
            "version": "1.0.0",
            "demo_mode": settings.DEMO_MODE,
        }

    @app.exception_handler(Exception)
    async def generic_exception_handler(request, exc: Exception):
        logger.error("unhandled_exception", exc=str(exc), path=str(request.url))
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error. Check server logs."},
        )

    return app


app = create_application()
