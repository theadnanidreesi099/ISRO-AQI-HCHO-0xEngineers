"""Unit tests for wind transport model."""
import math
import pytest
from app.transport.wind_model import (
    met_wind_direction, wind_speed_from_components,
    haversine_km, bearing_degrees, wind_alignment_score,
    source_to_destination_transport,
)


class TestWindDirection:
    def test_pure_eastward_wind(self):
        """u=1, v=0 → wind blowing east → FROM west → wd=270°"""
        wd = met_wind_direction(1.0, 0.0)
        assert abs(wd - 270.0) < 0.1

    def test_pure_northward_wind(self):
        """u=0, v=1 → wind blowing north → FROM south → wd=180°"""
        wd = met_wind_direction(0.0, 1.0)
        assert abs(wd - 180.0) < 0.1

    def test_pure_westward_wind(self):
        """u=-1, v=0 → wind blowing west → FROM east → wd=90°"""
        wd = met_wind_direction(-1.0, 0.0)
        assert abs(wd - 90.0) < 0.1

    def test_pure_southward_wind(self):
        """u=0, v=-1 → wind blowing south → FROM north → wd=0°"""
        wd = met_wind_direction(0.0, -1.0)
        assert abs(wd - 0.0) < 0.1 or abs(wd - 360.0) < 0.1

    def test_zero_wind(self):
        wd = met_wind_direction(0.0, 0.0)
        assert wd == 0.0

    def test_result_in_range(self):
        for u, v in [(3, -2), (-1, 4), (2, 2), (-3, -3)]:
            wd = met_wind_direction(u, v)
            assert 0.0 <= wd < 360.0


class TestWindSpeed:
    def test_pythagorean(self):
        speed = wind_speed_from_components(3.0, 4.0)
        assert abs(speed - 5.0) < 1e-6

    def test_zero(self):
        assert wind_speed_from_components(0, 0) == 0.0


class TestHaversine:
    def test_delhi_mumbai(self):
        """Delhi (28.6, 77.2) to Mumbai (19.1, 72.9) ≈ 1150 km"""
        d = haversine_km(28.6, 77.2, 19.1, 72.9)
        assert 1100 < d < 1250

    def test_same_point(self):
        assert haversine_km(20.0, 80.0, 20.0, 80.0) < 0.001


class TestWindAlignment:
    def test_perfect_alignment(self):
        """Wind blowing exactly from north, source is north of dest."""
        # source: north of dest, wind FROM north (blowing south)
        score = wind_alignment_score(32.0, 77.0, 28.0, 77.0, 0.0)  # FROM north
        assert score > 0.8

    def test_perpendicular_wind(self):
        """Wind perpendicular to transport direction → ~0.5 score"""
        score = wind_alignment_score(32.0, 77.0, 28.0, 77.0, 90.0)  # FROM east
        assert 0.2 < score < 0.8

    def test_opposing_wind(self):
        """Wind blowing FROM south while source is north → low score"""
        score = wind_alignment_score(32.0, 77.0, 28.0, 77.0, 180.0)
        assert score < 0.2

    def test_score_range(self):
        for wd in [0, 45, 90, 135, 180, 225, 270, 315]:
            s = wind_alignment_score(30.0, 75.0, 28.0, 77.0, float(wd))
            assert 0.0 <= s <= 1.0


class TestTransportCalculation:
    def test_basic_transport(self):
        result = source_to_destination_transport(30.5, 75.5, 28.6, 77.2, 3.0, -2.0)
        assert result.distance_km > 0
        assert result.travel_time_hours > 0
        assert 0 <= result.alignment_score <= 1
        assert len(result.waypoints) > 0

    def test_waypoints_ordered(self):
        result = source_to_destination_transport(30.5, 75.5, 28.6, 77.2, 3.0, -2.0)
        for i in range(len(result.waypoints) - 1):
            assert result.waypoints[i]["hour"] <= result.waypoints[i+1]["hour"]
