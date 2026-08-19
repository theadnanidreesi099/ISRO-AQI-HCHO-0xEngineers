"""
Wind-Aware Transport Model
===========================
Simplified kinematic trajectory analysis using ERA5 wind fields.

IMPORTANT DISCLAIMER:
    This is a simplified deterministic wind transport model for evidence-based
    source attribution. It is NOT a full atmospheric dispersion/chemistry simulation.
    Results should be interpreted as indicative transport pathways, not definitive
    pollution trajectories.

Methodology:
    1. Given a source (lat, lon) and ERA5 wind vectors (u10, v10),
       propagate a parcel forward in time using stepwise integration.
    2. Alternatively, compute backward trajectory to identify upwind source regions.
    3. Wind direction follows meteorological convention:
       0° = wind FROM north, 90° = FROM east, etc.
       u10 = eastward component (positive = blowing east)
       v10 = northward component (positive = blowing north)

Convention:
    Meteorological wind direction is computed as:
        wd = 270 - atan2(v, u) * (180/π)  mod 360
    This gives the direction FROM which the wind is blowing.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np


EARTH_RADIUS_KM = 6371.0


@dataclass
class WindVector:
    """ERA5 wind at a grid point."""
    u10: float    # m/s eastward
    v10: float    # m/s northward
    speed: float  # m/s
    direction: float  # degrees meteorological (FROM)


@dataclass
class TransportStep:
    lat: float
    lon: float
    timestamp_hours: float
    wind_u: float
    wind_v: float
    wind_speed: float
    distance_km: float


@dataclass
class TransportResult:
    """Output of wind transport calculation."""
    source_lat: float
    source_lon: float
    dest_lat: float
    dest_lon: float
    waypoints: List[Dict[str, float]]
    distance_km: float
    travel_time_hours: float
    wind_speed_mean: float
    wind_direction_mean: float
    alignment_score: float
    affected_grid_cells: List[Tuple[float, float]]


def met_wind_direction(u: float, v: float) -> float:
    """
    Calculate meteorological wind direction from components.

    Meteorological convention: direction FROM which wind is blowing.
        0°  = FROM north (wind blows southward)
        90° = FROM east (wind blows westward)
        180° = FROM south (wind blows northward)
        270° = FROM west (wind blows eastward)

    Formula: wd = 270 - atan2(v, u) * (180/π)  mod 360

    Args:
        u: Eastward wind component (m/s)
        v: Northward wind component (m/s)

    Returns:
        Meteorological wind direction in degrees [0, 360)
    """
    if abs(u) < 1e-6 and abs(v) < 1e-6:
        return 0.0
    wd = (270.0 - math.degrees(math.atan2(v, u))) % 360.0
    return wd


def wind_speed_from_components(u: float, v: float) -> float:
    """Calculate wind speed magnitude from u, v components."""
    return math.sqrt(u ** 2 + v ** 2)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Haversine distance between two geographic points in kilometers.

    Args:
        lat1, lon1: First point (degrees)
        lat2, lon2: Second point (degrees)

    Returns:
        Distance in km.
    """
    r = EARTH_RADIUS_KM
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def bearing_degrees(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Initial bearing from point 1 to point 2 (degrees, clockwise from north).
    """
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dlam = math.radians(lon2 - lon1)
    y = math.sin(dlam) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(dlam)
    return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0


def wind_alignment_score(
    source_lat: float,
    source_lon: float,
    dest_lat: float,
    dest_lon: float,
    wind_direction_from: float,
) -> float:
    """
    Compute alignment score between wind transport direction and
    the source → destination vector.

    Args:
        source_lat/lon: Candidate source location
        dest_lat/lon: Destination (receptor) location
        wind_direction_from: Meteorological wind direction (FROM which wind blows)

    Returns:
        Score in [0, 1]. 1.0 = perfect alignment (wind blowing from source to dest).

    Method:
        The wind blows FROM direction wind_direction_from, so it is transporting
        air TO the opposite direction (wind_direction_from + 180 mod 360).
        We compare this transport direction with the actual source→dest bearing.
    """
    src_to_dest_bearing = bearing_degrees(source_lat, source_lon, dest_lat, dest_lon)
    wind_transport_direction = (wind_direction_from + 180.0) % 360.0

    # Angular difference
    diff = abs(src_to_dest_bearing - wind_transport_direction) % 360.0
    if diff > 180.0:
        diff = 360.0 - diff

    # Map 0°→1.0, 90°→0.5, 180°→0.0
    score = max(0.0, 1.0 - (diff / 180.0))
    return round(score, 4)


def forward_trajectory(
    source_lat: float,
    source_lon: float,
    wind_u: float,
    wind_v: float,
    n_steps: int = 48,
    step_hours: float = 1.0,
    grid_resolution: float = 0.1,
) -> TransportResult:
    """
    Compute simplified forward kinematic trajectory.

    Uses the locally constant wind field (ERA5 at source) to propagate
    a parcel forward in time. In reality, wind varies spatially and temporally;
    this simplified version uses the initial wind vector throughout.

    Args:
        source_lat/lon: Starting location
        wind_u: ERA5 u10 (m/s)
        wind_v: ERA5 v10 (m/s)
        n_steps: Number of time steps
        step_hours: Hours per step
        grid_resolution: Grid cell size (degrees) for affected cell tagging

    Returns:
        TransportResult with waypoints and summary statistics.
    """
    speed = wind_speed_from_components(wind_u, wind_v)
    wd_met = met_wind_direction(wind_u, wind_v)

    # Convert m/s to degrees/hour
    step_seconds = step_hours * 3600.0
    dlat_per_step = (wind_v * step_seconds) / (EARTH_RADIUS_KM * 1000.0) * (180.0 / math.pi)
    dlon_per_step = (wind_u * step_seconds) / (
        EARTH_RADIUS_KM * 1000.0 * math.cos(math.radians(source_lat))
    ) * (180.0 / math.pi)

    waypoints = []
    affected_cells = set()
    current_lat, current_lon = source_lat, source_lon
    total_distance = 0.0

    for step in range(n_steps + 1):
        waypoints.append({
            "lat": round(current_lat, 4),
            "lon": round(current_lon, 4),
            "hour": step * step_hours,
        })
        # Tag grid cell
        cell_lat = round(current_lat / grid_resolution) * grid_resolution
        cell_lon = round(current_lon / grid_resolution) * grid_resolution
        affected_cells.add((cell_lat, cell_lon))

        if step < n_steps:
            prev_lat, prev_lon = current_lat, current_lon
            current_lat = current_lat + dlat_per_step
            current_lon = current_lon + dlon_per_step
            total_distance += haversine_km(prev_lat, prev_lon, current_lat, current_lon)

    dest_lat = current_lat
    dest_lon = current_lon
    travel_time = n_steps * step_hours

    # Alignment from source to final position
    alignment = wind_alignment_score(source_lat, source_lon, dest_lat, dest_lon, wd_met)

    return TransportResult(
        source_lat=source_lat,
        source_lon=source_lon,
        dest_lat=dest_lat,
        dest_lon=dest_lon,
        waypoints=waypoints,
        distance_km=round(total_distance, 2),
        travel_time_hours=round(travel_time, 1),
        wind_speed_mean=round(speed, 2),
        wind_direction_mean=round(wd_met, 1),
        alignment_score=alignment,
        affected_grid_cells=list(affected_cells),
    )


def source_to_destination_transport(
    source_lat: float,
    source_lon: float,
    dest_lat: float,
    dest_lon: float,
    wind_u: float,
    wind_v: float,
    boundary_layer_height: Optional[float] = None,
) -> TransportResult:
    """
    Compute transport analysis from a candidate source to a receptor.

    Args:
        source_lat/lon: Candidate source region
        dest_lat/lon: Destination / receptor
        wind_u/v: ERA5 wind components at or near the source (m/s)
        boundary_layer_height: PBLH in metres (informational)

    Returns:
        TransportResult including alignment score and waypoints.
    """
    distance = haversine_km(source_lat, source_lon, dest_lat, dest_lon)
    speed = wind_speed_from_components(wind_u, wind_v)
    wd_met = met_wind_direction(wind_u, wind_v)

    # Estimated travel time (at wind speed)
    if speed > 0.1:
        travel_hours = (distance / speed) / 3.6  # km / (m/s → km/h)
    else:
        travel_hours = float("inf")

    alignment = wind_alignment_score(source_lat, source_lon, dest_lat, dest_lon, wd_met)

    # Build simple straight-line waypoints (10 points)
    n_waypoints = 10
    waypoints = []
    for i in range(n_waypoints + 1):
        frac = i / n_waypoints
        lat = source_lat + frac * (dest_lat - source_lat)
        lon = source_lon + frac * (dest_lon - source_lon)
        hour = frac * min(travel_hours, 72.0)
        waypoints.append({"lat": round(lat, 4), "lon": round(lon, 4), "hour": round(hour, 1)})

    # Affected cells along line
    affected_cells = []
    for wp in waypoints:
        cell_lat = round(wp["lat"] / 0.1) * 0.1
        cell_lon = round(wp["lon"] / 0.1) * 0.1
        if (cell_lat, cell_lon) not in affected_cells:
            affected_cells.append((cell_lat, cell_lon))

    return TransportResult(
        source_lat=source_lat,
        source_lon=source_lon,
        dest_lat=dest_lat,
        dest_lon=dest_lon,
        waypoints=waypoints,
        distance_km=round(distance, 2),
        travel_time_hours=round(min(travel_hours, 9999.0), 1),
        wind_speed_mean=round(speed, 2),
        wind_direction_mean=round(wd_met, 1),
        alignment_score=alignment,
        affected_grid_cells=affected_cells,
    )
