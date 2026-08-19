"""
Application configuration via Pydantic Settings v2.
All values sourced from environment variables / .env file.
"""
from __future__ import annotations

from functools import lru_cache
from typing import List, Optional

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Project
    PROJECT_NAME: str = "AQI-HCHO Platform"
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"
    API_V1_PREFIX: str = "/api/v1"
    DEMO_MODE: bool = True

    # Security
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    CORS_ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:80", "http://localhost"]

    @field_validator("CORS_ALLOWED_ORIGINS", mode="before")
    @classmethod
    def parse_cors(cls, v):
        if isinstance(v, str):
            return [o.strip() for o in v.split(",")]
        return v

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://aqi_user:aqi_secure_pass@localhost:5432/aqi_db"
    DATABASE_URL_SYNC: str = "postgresql://aqi_user:aqi_secure_pass@localhost:5432/aqi_db"
    POSTGRES_HOST: str = "localhost"

    # Redis / Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    # GEE
    GEE_PROJECT: Optional[str] = None
    GEE_SERVICE_ACCOUNT: Optional[str] = None
    GEE_CREDENTIALS_PATH: Optional[str] = None

    # External APIs
    CDS_URL: str = "https://cds.climate.copernicus.eu/api/v2"
    CDS_KEY: Optional[str] = None
    CDS_UID: Optional[str] = None
    FIRMS_MAP_KEY: Optional[str] = None
    FIRMS_API_URL: str = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"
    CPCB_API_URL: str = "https://api.data.gov.in/resource"
    CPCB_API_KEY: Optional[str] = None

    # Spatial bounds (India WGS84)
    GRID_RESOLUTION: float = 0.1
    INDIA_LON_MIN: float = 68.0
    INDIA_LON_MAX: float = 97.5
    INDIA_LAT_MIN: float = 8.0
    INDIA_LAT_MAX: float = 37.5

    # Data directories
    DATA_DIRECTORY: str = "/app/data"
    MODEL_ARTIFACTS_DIR: str = "/app/data/models"
    PROCESSED_DATA_DIR: str = "/app/data/processed"
    RAW_DATA_DIR: str = "/app/data/raw"
    CACHE_DIR: str = "/app/data/cache"
    SAMPLE_DATA_DIR: str = "/app/data/sample"

    # MLflow
    MLFLOW_TRACKING_URI: str = "sqlite:////app/data/models/mlflow.db"
    MLFLOW_ARTIFACT_ROOT: str = "/app/data/models/mlruns"
    MODEL_VERSION: str = "1"

    # HCHO hotspot config
    HCHO_ANOMALY_THRESHOLD: float = 2.0   # Z-score
    DBSCAN_EPS_DEG: float = 0.5           # degrees
    DBSCAN_MIN_SAMPLES: int = 3

    # Evidence weights
    EVIDENCE_WEIGHT_HCHO: float = 0.25
    EVIDENCE_WEIGHT_FIRE: float = 0.25
    EVIDENCE_WEIGHT_WIND: float = 0.20
    EVIDENCE_WEIGHT_TEMPORAL: float = 0.15
    EVIDENCE_WEIGHT_GROUND: float = 0.15


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
