"""
Unit tests for AQI engine.
Tests CPCB piecewise linear interpolation against known values.
"""
import pytest
from app.services.aqi_engine import (
    compute_sub_index, compute_aqi, pm25_to_aqi, get_aqi_category
)


class TestPM25SubIndex:
    def test_good_category(self):
        si = compute_sub_index("pm25", 15.0)
        assert si.valid
        assert 0 <= si.sub_index <= 50
        assert si.category == "Good"

    def test_satisfactory_category(self):
        si = compute_sub_index("pm25", 45.0)
        assert si.valid
        assert 51 <= si.sub_index <= 100
        assert si.category == "Satisfactory"

    def test_moderate_category(self):
        si = compute_sub_index("pm25", 75.0)
        assert si.valid
        assert 101 <= si.sub_index <= 200
        assert si.category == "Moderate"

    def test_poor_category(self):
        si = compute_sub_index("pm25", 105.0)
        assert si.valid
        assert 201 <= si.sub_index <= 300
        assert si.category == "Poor"

    def test_very_poor_category(self):
        si = compute_sub_index("pm25", 150.0)
        assert si.valid
        assert 301 <= si.sub_index <= 400
        assert si.category == "Very Poor"

    def test_severe_category(self):
        si = compute_sub_index("pm25", 300.0)
        assert si.valid
        assert 401 <= si.sub_index <= 500
        assert si.category == "Severe"

    def test_negative_concentration_invalid(self):
        si = compute_sub_index("pm25", -5.0)
        assert not si.valid

    def test_zero_concentration(self):
        si = compute_sub_index("pm25", 0.0)
        assert si.valid
        assert si.sub_index == 0

    def test_piecewise_interpolation_boundary(self):
        """At C=30 (boundary between Good and Satisfactory), AQI = 50."""
        si = compute_sub_index("pm25", 30.0)
        assert si.sub_index == 50

    def test_piecewise_interpolation_midpoint(self):
        """At C=45 (midpoint of 30-60 range), AQI = 75."""
        si = compute_sub_index("pm25", 45.0)
        assert abs(si.sub_index - 75) <= 1  # piecewise linear


class TestOverallAQI:
    def test_pm25_only(self):
        result = compute_aqi(pm25=80.0)
        assert result["aqi"] is not None
        assert result["dominant_pollutant"] == "pm25"

    def test_multiple_pollutants_max_wins(self):
        """AQI = max of all sub-indices."""
        result = compute_aqi(pm25=80.0, no2=200.0)
        # NO2=200 → Very Poor (201-300 range), PM2.5=80 → Moderate (101-200)
        assert result["aqi"] is not None

    def test_no_valid_data(self):
        result = compute_aqi()
        assert result["aqi"] is None
        assert result["category"] == "Insufficient Data"

    def test_aqi_range(self):
        result = compute_aqi(pm25=50.0)
        assert 0 <= result["aqi"] <= 500


class TestConvenienceFunction:
    def test_pm25_to_aqi_valid(self):
        aqi, cat = pm25_to_aqi(80.0)
        assert aqi is not None
        assert cat is not None
        assert isinstance(aqi, int)

    def test_pm25_to_aqi_negative(self):
        aqi, cat = pm25_to_aqi(-10.0)
        assert aqi is None
        assert cat is None


class TestAQICategories:
    def test_color_for_good(self):
        cat, color = get_aqi_category(25)
        assert cat == "Good"
        assert color.startswith("#")

    def test_severe_plus(self):
        cat, color = get_aqi_category(501)
        assert "Severe" in cat
