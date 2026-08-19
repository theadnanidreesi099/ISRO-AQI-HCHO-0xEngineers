"""Complete initial database schema migration.

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-08-19 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from geoalchemy2 import Geometry

# revision identifiers, used by Alembic.
revision = '001_initial_schema'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Ensure PostGIS extension exists
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis;")

    # 1. Grid cells
    op.create_table(
        'grid_cells',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('grid_id', sa.String(32), unique=True, nullable=False, index=True),
        sa.Column('latitude', sa.Float(), nullable=False),
        sa.Column('longitude', sa.Float(), nullable=False),
        sa.Column('geometry', Geometry('POLYGON', srid=4326), nullable=True),
        sa.Column('state', sa.String(100), nullable=True),
        sa.Column('district', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )

    # 2. Ground stations
    op.create_table(
        'ground_stations',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('station_id', sa.String(64), unique=True, nullable=False, index=True),
        sa.Column('station_name', sa.String(256), nullable=False),
        sa.Column('city', sa.String(128), nullable=True),
        sa.Column('state', sa.String(128), nullable=True),
        sa.Column('latitude', sa.Float(), nullable=False),
        sa.Column('longitude', sa.Float(), nullable=False),
        sa.Column('geometry', Geometry('POINT', srid=4326), nullable=True),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('data_source', sa.String(64), default='CPCB'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )

    # 3. Ground observations
    op.create_table(
        'ground_observations',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('station_id', sa.String(64), sa.ForeignKey('ground_stations.station_id'), nullable=False, index=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column('pm25', sa.Float(), nullable=True),
        sa.Column('pm10', sa.Float(), nullable=True),
        sa.Column('aqi', sa.Float(), nullable=True),
        sa.Column('no2', sa.Float(), nullable=True),
        sa.Column('so2', sa.Float(), nullable=True),
        sa.Column('co', sa.Float(), nullable=True),
        sa.Column('o3', sa.Float(), nullable=True),
        sa.Column('quality_flag', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('station_id', 'timestamp', name='uq_obs_station_time'),
    )

    # 4. Satellite observations
    op.create_table(
        'satellite_observations',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('grid_id', sa.String(32), nullable=False, index=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column('latitude', sa.Float(), nullable=False),
        sa.Column('longitude', sa.Float(), nullable=False),
        sa.Column('hcho', sa.Float(), nullable=True),
        sa.Column('no2', sa.Float(), nullable=True),
        sa.Column('so2', sa.Float(), nullable=True),
        sa.Column('co', sa.Float(), nullable=True),
        sa.Column('o3', sa.Float(), nullable=True),
        sa.Column('hcho_quality', sa.Float(), nullable=True),
        sa.Column('aod', sa.Float(), nullable=True),
        sa.Column('aod_quality', sa.Integer(), nullable=True),
        sa.Column('satellite', sa.String(64), nullable=False),
        sa.Column('product', sa.String(128), nullable=True),
        sa.Column('processing_version', sa.String(32), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )

    # 5. Weather observations
    op.create_table(
        'weather_observations',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('grid_id', sa.String(32), nullable=False, index=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column('latitude', sa.Float(), nullable=False),
        sa.Column('longitude', sa.Float(), nullable=False),
        sa.Column('temperature', sa.Float(), nullable=True),
        sa.Column('wind_u', sa.Float(), nullable=True),
        sa.Column('wind_v', sa.Float(), nullable=True),
        sa.Column('wind_speed', sa.Float(), nullable=True),
        sa.Column('wind_direction', sa.Float(), nullable=True),
        sa.Column('boundary_layer_height', sa.Float(), nullable=True),
        sa.Column('precipitation', sa.Float(), nullable=True),
        sa.Column('relative_humidity', sa.Float(), nullable=True),
        sa.Column('surface_pressure', sa.Float(), nullable=True),
        sa.Column('source', sa.String(64), default='ERA5'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('grid_id', 'timestamp', 'source', name='uq_weather_grid_time_src'),
    )

    # 6. Fire events
    op.create_table(
        'fire_events',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('latitude', sa.Float(), nullable=False),
        sa.Column('longitude', sa.Float(), nullable=False),
        sa.Column('geometry', Geometry('POINT', srid=4326), nullable=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column('confidence', sa.String(32), nullable=True),
        sa.Column('frp', sa.Float(), nullable=True),
        sa.Column('satellite', sa.String(64), nullable=False),
        sa.Column('acquisition_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('state', sa.String(128), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )

    # 7. HCHO hotspots
    op.create_table(
        'hcho_hotspots',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('hotspot_id', sa.String(64), unique=True, nullable=False, index=True),
        sa.Column('date', sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column('centroid_lat', sa.Float(), nullable=False),
        sa.Column('centroid_lon', sa.Float(), nullable=False),
        sa.Column('centroid', Geometry('POINT', srid=4326), nullable=True),
        sa.Column('cluster_geometry', Geometry('MULTIPOLYGON', srid=4326), nullable=True),
        sa.Column('mean_hcho', sa.Float(), nullable=False),
        sa.Column('max_hcho', sa.Float(), nullable=False),
        sa.Column('hcho_anomaly', sa.Float(), nullable=False),
        sa.Column('cluster_size', sa.Integer(), nullable=False),
        sa.Column('state', sa.String(128), nullable=True),
        sa.Column('nearby_fire_count', sa.Integer(), default=0),
        sa.Column('nearby_fire_frp_mean', sa.Float(), nullable=True),
        sa.Column('fire_association', sa.String(128), nullable=True),
        sa.Column('fire_association_confidence', sa.String(32), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )

    # 8. Grid predictions
    op.create_table(
        'grid_predictions',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('grid_id', sa.String(32), nullable=False, index=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column('latitude', sa.Float(), nullable=False),
        sa.Column('longitude', sa.Float(), nullable=False),
        sa.Column('pm25_predicted', sa.Float(), nullable=True),
        sa.Column('pm25_uncertainty', sa.Float(), nullable=True),
        sa.Column('aqi', sa.Integer(), nullable=True),
        sa.Column('aqi_category', sa.String(64), nullable=True),
        sa.Column('model_name', sa.String(128), nullable=True),
        sa.Column('model_version', sa.String(32), nullable=True),
        sa.Column('dataset_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('feature_version', sa.String(32), nullable=True),
        sa.Column('confidence', sa.String(32), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('grid_id', 'timestamp', name='uq_prediction_grid_time'),
    )

    # 9. Source attributions
    op.create_table(
        'source_attributions',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('dest_lat', sa.Float(), nullable=False),
        sa.Column('dest_lon', sa.Float(), nullable=False),
        sa.Column('date', sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column('source_region', sa.String(256), nullable=False),
        sa.Column('source_lat', sa.Float(), nullable=True),
        sa.Column('source_lon', sa.Float(), nullable=True),
        sa.Column('likelihood_score', sa.Float(), nullable=False),
        sa.Column('confidence', sa.String(32), nullable=False),
        sa.Column('rank', sa.Integer(), nullable=False),
        sa.Column('evidence', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('transport_path', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )

    # 10. Transport paths
    op.create_table(
        'transport_paths',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('source_lat', sa.Float(), nullable=False),
        sa.Column('source_lon', sa.Float(), nullable=False),
        sa.Column('dest_lat', sa.Float(), nullable=False),
        sa.Column('dest_lon', sa.Float(), nullable=False),
        sa.Column('date', sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column('path_geometry', Geometry('LINESTRING', srid=4326), nullable=True),
        sa.Column('distance_km', sa.Float(), nullable=True),
        sa.Column('travel_time_hours', sa.Float(), nullable=True),
        sa.Column('wind_speed_mean', sa.Float(), nullable=True),
        sa.Column('wind_direction_mean', sa.Float(), nullable=True),
        sa.Column('alignment_score', sa.Float(), nullable=True),
        sa.Column('waypoints', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )

    # 11. Model registry
    op.create_table(
        'model_registry',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('model_name', sa.String(128), nullable=False, index=True),
        sa.Column('model_version', sa.String(32), nullable=False),
        sa.Column('artifact_path', sa.Text(), nullable=True),
        sa.Column('mlflow_run_id', sa.String(128), nullable=True),
        sa.Column('mae', sa.Float(), nullable=True),
        sa.Column('rmse', sa.Float(), nullable=True),
        sa.Column('r2', sa.Float(), nullable=True),
        sa.Column('bias', sa.Float(), nullable=True),
        sa.Column('correlation', sa.Float(), nullable=True),
        sa.Column('is_production', sa.Boolean(), default=False),
        sa.Column('feature_schema', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('hyperparameters', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('training_date_start', sa.DateTime(timezone=True), nullable=True),
        sa.Column('training_date_end', sa.DateTime(timezone=True), nullable=True),
        sa.Column('trained_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('model_name', 'model_version', name='uq_model_name_version'),
    )

    # 12. Dataset metadata
    op.create_table(
        'dataset_metadata',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('source', sa.String(128), nullable=False, index=True),
        sa.Column('product', sa.String(256), nullable=True),
        sa.Column('acquisition_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('processing_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('geographic_bounds', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('resolution', sa.Float(), nullable=True),
        sa.Column('variables', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('record_count', sa.BigInteger(), nullable=True),
        sa.Column('quality_info', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('processing_version', sa.String(32), nullable=True),
        sa.Column('file_path', sa.Text(), nullable=True),
        sa.Column('status', sa.String(32), default='ok'),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )


def downgrade() -> None:
    op.drop_table('dataset_metadata')
    op.drop_table('model_registry')
    op.drop_table('transport_paths')
    op.drop_table('source_attributions')
    op.drop_table('grid_predictions')
    op.drop_table('hcho_hotspots')
    op.drop_table('fire_events')
    op.drop_table('weather_observations')
    op.drop_table('satellite_observations')
    op.drop_table('ground_observations')
    op.drop_table('ground_stations')
    op.drop_table('grid_cells')
