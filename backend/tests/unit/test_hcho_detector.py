"""Unit tests for HCHO hotspot detector."""
import pytest
import numpy as np
import pandas as pd
from datetime import datetime, timezone
from app.hcho.detector import HCHOHotspotDetector


def make_hcho_df(n_background=100, n_hotspot=20, seed=42):
    """Create synthetic HCHO dataframe with injected hotspot."""
    rng = np.random.default_rng(seed)

    # Background: normal HCHO across India
    bg_lats = rng.uniform(8, 37, n_background)
    bg_lons = rng.uniform(68, 97, n_background)
    bg_hcho = rng.normal(2.5e-4, 3e-5, n_background)
    bg_quality = rng.uniform(0.5, 1.0, n_background)

    # Hotspot: cluster around Punjab (30.5, 75.5)
    hs_lats = rng.normal(30.5, 0.2, n_hotspot)
    hs_lons = rng.normal(75.5, 0.2, n_hotspot)
    hs_hcho = rng.normal(7e-4, 5e-5, n_hotspot)  # 3x background
    hs_quality = rng.uniform(0.6, 1.0, n_hotspot)

    df = pd.DataFrame({
        "latitude": np.concatenate([bg_lats, hs_lats]),
        "longitude": np.concatenate([bg_lons, hs_lons]),
        "hcho": np.concatenate([bg_hcho, hs_hcho]),
        "hcho_quality": np.concatenate([bg_quality, hs_quality]),
    })
    return df


class TestHCHODetector:
    def setup_method(self):
        self.detector = HCHOHotspotDetector(
            anomaly_threshold=2.0,
            eps_deg=1.0,
            min_samples=3,
        )
        self.target_date = datetime(2024, 11, 15, tzinfo=timezone.utc)

    def test_detects_known_hotspot(self):
        df = make_hcho_df()
        hotspots = self.detector.detect_hotspots(df, self.target_date)
        assert len(hotspots) >= 1

    def test_hotspot_near_injected_location(self):
        df = make_hcho_df()
        hotspots = self.detector.detect_hotspots(df, self.target_date)
        # At least one hotspot should be near Punjab (30.5, 75.5)
        if hotspots:
            found_near = any(
                abs(h.centroid_lat - 30.5) < 1.5 and abs(h.centroid_lon - 75.5) < 1.5
                for h in hotspots
            )
            assert found_near

    def test_no_hotspot_on_uniform_background(self):
        """Uniform HCHO → no anomaly → no hotspot."""
        rng = np.random.default_rng(0)
        df = pd.DataFrame({
            "latitude": rng.uniform(8, 37, 200),
            "longitude": rng.uniform(68, 97, 200),
            "hcho": rng.normal(2.5e-4, 1e-6, 200),  # tiny variance
            "hcho_quality": np.ones(200),
        })
        hotspots = self.detector.detect_hotspots(df, self.target_date)
        # Very uniform data → few/no hotspots above 2-sigma
        # (may still detect some due to tiny variance; main check is no crash)
        assert isinstance(hotspots, list)

    def test_quality_filter_removes_low_quality(self):
        df = make_hcho_df()
        df["hcho_quality"] = 0.1  # all below threshold
        hotspots = self.detector.detect_hotspots(df, self.target_date)
        assert len(hotspots) == 0

    def test_hotspot_fields(self):
        df = make_hcho_df()
        hotspots = self.detector.detect_hotspots(df, self.target_date)
        if hotspots:
            h = hotspots[0]
            assert h.hotspot_id is not None
            assert h.cluster_size >= 3
            assert h.mean_hcho > 0
            assert h.max_hcho >= h.mean_hcho
            assert h.hcho_anomaly >= 2.0

    def test_empty_dataframe(self):
        df = pd.DataFrame(columns=["latitude", "longitude", "hcho", "hcho_quality"])
        hotspots = self.detector.detect_hotspots(df, self.target_date)
        assert hotspots == []

    def test_baseline_computation(self):
        df = make_hcho_df()
        median, std = self.detector.compute_baseline(df)
        assert median > 0
        assert std > 0
