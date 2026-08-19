"""
API integration tests using HTTPX TestClient.
Tests all FastAPI endpoints against a real test database.
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from geoalchemy2 import Geometry
from geoalchemy2.admin.dialects import sqlite as geo_sqlite
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles

# Suppress SpatiaLite DDL event triggers when testing on SQLite
geo_sqlite.after_create = lambda *a, **k: None
geo_sqlite.before_create = lambda *a, **k: None
geo_sqlite.after_drop = lambda *a, **k: None
geo_sqlite.before_drop = lambda *a, **k: None

@compiles(Geometry, "sqlite")
def compile_geometry_sqlite(type_, compiler, **kw):
    return "BLOB"

@compiles(JSONB, "sqlite")
def compile_jsonb_sqlite(type_, compiler, **kw):
    return "JSON"

from app.main import app
from app.db.session import get_db
from app.db.base import Base

# Use in-memory SQLite for API tests (simpler than spinning up PostgreSQL)
TEST_DB_URL = "sqlite+aiosqlite:///./test_api.db"


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest_asyncio.fixture(scope="session")
async def test_db():
    engine = create_async_engine(TEST_DB_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    yield session_factory
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def client(test_db):
    """Create test HTTP client with overridden DB dependency."""
    async def override_get_db():
        async with test_db() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as c:
        yield c

    app.dependency_overrides.clear()


@pytest.mark.anyio
async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert "version" in data


@pytest.mark.anyio
async def test_aqi_map_no_data(client):
    resp = await client.get("/api/v1/aqi/map")
    # No data in test DB → either 200 with empty cells or 404
    assert resp.status_code in (200, 404)


@pytest.mark.anyio
async def test_hcho_hotspots_no_data(client):
    resp = await client.get("/api/v1/hcho/hotspots")
    assert resp.status_code in (200, 404)


@pytest.mark.anyio
async def test_fire_activity_no_data(client):
    resp = await client.get("/api/v1/fire/activity")
    assert resp.status_code in (200, 404)


@pytest.mark.anyio
async def test_models_no_data(client):
    resp = await client.get("/api/v1/models")
    assert resp.status_code in (200, 404)


@pytest.mark.anyio
async def test_datasets_status(client):
    resp = await client.get("/api/v1/datasets/status")
    assert resp.status_code == 200
    data = resp.json()
    assert "sources" in data


@pytest.mark.anyio
async def test_aqi_location_invalid_coords(client):
    resp = await client.get("/api/v1/aqi/location/999/999")
    assert resp.status_code == 422 or resp.status_code == 400


@pytest.mark.anyio
async def test_transport_endpoint(client):
    resp = await client.get("/api/v1/transport", params={
        "source_lat": 30.5, "source_lon": 75.5,
        "dest_lat": 28.6, "dest_lon": 77.2,
    })
    # May 404 if no weather data, but should not 500
    assert resp.status_code != 500


@pytest.mark.anyio
async def test_overview_no_data(client):
    resp = await client.get("/api/v1/overview")
    assert resp.status_code == 200
