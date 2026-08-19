"""
HCHO Hotspot Detection
=======================
Detects spatially clustered HCHO enhancements from TROPOMI data.

Pipeline:
    1. Load HCHO observations for a date window
    2. Apply quality filter (quality_flag >= 0.5)
    3. Compute regional HCHO baseline (rolling median over preceding N days)
    4. Calculate HCHO anomaly = (hcho - baseline) / std_dev  (Z-score)
    5. Threshold: retain cells with Z-score > ANOMALY_THRESHOLD
    6. DBSCAN clustering to identify contiguous hotspot regions
    7. Persist hotspots to PostGIS

Scientific Notes:
    - TROPOMI HCHO column density (mol/m²) measures total atmospheric column.
    - Elevated values may indicate: biomass burning, agricultural fires, industrial
      emissions, biogenic sources.
    - Association with fire activity is correlative, not causal.
    - Cloud fraction and quality flags significantly affect data coverage.
"""
from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN

from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class HotspotCluster:
    """A detected HCHO hotspot cluster."""
    hotspot_id: str
    date: datetime
    centroid_lat: float
    centroid_lon: float
    mean_hcho: float
    max_hcho: float
    hcho_anomaly: float
    cluster_size: int
    member_lats: List[float]
    member_lons: List[float]
    member_hcho: List[float]
    state: Optional[str] = None


class HCHOHotspotDetector:
    """
    Detects HCHO hotspots using statistical thresholding + DBSCAN clustering.

    Parameters:
        anomaly_threshold: Z-score threshold for anomaly detection (default 2.0)
        eps_deg: DBSCAN epsilon in degrees (default 0.5°)
        min_samples: DBSCAN minimum cluster samples (default 3)
        baseline_days: Days of history to use for baseline computation (default 14)
    """

    def __init__(
        self,
        anomaly_threshold: float = None,
        eps_deg: float = None,
        min_samples: int = None,
        baseline_days: int = 14,
        quality_threshold: float = 0.5,
    ):
        self.anomaly_threshold = anomaly_threshold or settings.HCHO_ANOMALY_THRESHOLD
        self.eps_deg = eps_deg or settings.DBSCAN_EPS_DEG
        self.min_samples = min_samples or settings.DBSCAN_MIN_SAMPLES
        self.baseline_days = baseline_days
        self.quality_threshold = quality_threshold

    def quality_filter(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Apply TROPOMI quality filter.
        Retain only observations with quality_flag >= 0.5 (TROPOMI convention).
        """
        if "hcho_quality" in df.columns:
            before = len(df)
            df = df[df["hcho_quality"] >= self.quality_threshold].copy()
            logger.info(f"Quality filter: {before} → {len(df)} records")
        return df

    def compute_baseline(
        self,
        current_df: pd.DataFrame,
        history_df: Optional[pd.DataFrame] = None,
    ) -> Tuple[float, float]:
        """
        Compute HCHO regional baseline (median and std) from historical data.

        If no historical data available, uses the current dataset's own statistics.
        This is a fallback for demo mode; production should use rolling history.

        Args:
            current_df: Current day HCHO observations
            history_df: Historical observations (baseline_days prior)

        Returns:
            (baseline_median, baseline_std)
        """
        if history_df is not None and len(history_df) > 10:
            baseline_values = history_df["hcho"].dropna().values
        else:
            # Fallback: use current dataset excluding extreme values
            baseline_values = current_df["hcho"].dropna().values

        if len(baseline_values) < 5:
            return float(np.nanmedian(current_df["hcho"])), 1e-10

        p25, p75 = np.percentile(baseline_values, [25, 75])
        iqr = p75 - p25
        # Robust baseline: trimmed to IQR
        trimmed = baseline_values[
            (baseline_values >= p25 - 1.5 * iqr) & (baseline_values <= p75 + 1.5 * iqr)
        ]
        baseline_median = float(np.median(trimmed))
        baseline_std = float(np.std(trimmed))

        if baseline_std < 1e-10:
            baseline_std = 1e-10

        return baseline_median, baseline_std

    def compute_anomaly(
        self,
        df: pd.DataFrame,
        baseline_median: float,
        baseline_std: float,
    ) -> pd.DataFrame:
        """
        Compute HCHO anomaly as Z-score relative to baseline.

        anomaly = (hcho - baseline_median) / baseline_std

        Args:
            df: DataFrame with 'hcho' column
            baseline_median: Regional HCHO baseline
            baseline_std: Baseline standard deviation

        Returns:
            DataFrame with 'hcho_anomaly' column added.
        """
        df = df.copy()
        df["hcho_anomaly"] = (df["hcho"] - baseline_median) / baseline_std
        return df

    def detect_hotspots(
        self,
        df: pd.DataFrame,
        target_date: datetime,
        history_df: Optional[pd.DataFrame] = None,
    ) -> List[HotspotCluster]:
        """
        Full hotspot detection pipeline for a single date.

        Args:
            df: DataFrame with columns: latitude, longitude, hcho, hcho_quality
            target_date: Date for which to detect hotspots
            history_df: Historical HCHO data for baseline (optional)

        Returns:
            List of HotspotCluster objects.
        """
        if df.empty or "hcho" not in df.columns:
            logger.warning("Empty or invalid HCHO DataFrame")
            return []

        # Step 1: Quality filter
        df = self.quality_filter(df)
        if df.empty:
            return []

        # Step 2: Baseline estimation
        baseline_median, baseline_std = self.compute_baseline(df, history_df)
        logger.info(f"HCHO baseline: median={baseline_median:.4e}, std={baseline_std:.4e}")

        # Step 3: Anomaly
        df = self.compute_anomaly(df, baseline_median, baseline_std)

        # Step 4: Threshold filtering
        anomaly_df = df[df["hcho_anomaly"] >= self.anomaly_threshold].copy()
        logger.info(
            f"Anomaly threshold ({self.anomaly_threshold}): "
            f"{len(df)} → {len(anomaly_df)} cells"
        )

        if len(anomaly_df) < self.min_samples:
            logger.info("Too few anomalous cells for clustering")
            return []

        # Step 5: DBSCAN
        coords = anomaly_df[["latitude", "longitude"]].values
        eps_rad = np.radians(self.eps_deg)

        db = DBSCAN(
            eps=eps_rad,
            min_samples=self.min_samples,
            algorithm="ball_tree",
            metric="haversine",
        )
        labels = db.fit_predict(np.radians(coords))
        anomaly_df = anomaly_df.copy()
        anomaly_df["cluster_label"] = labels

        # Step 6: Build hotspot objects
        hotspots = []
        unique_labels = set(labels) - {-1}

        for label in unique_labels:
            cluster = anomaly_df[anomaly_df["cluster_label"] == label]

            centroid_lat = float(cluster["latitude"].mean())
            centroid_lon = float(cluster["longitude"].mean())
            mean_hcho = float(cluster["hcho"].mean())
            max_hcho = float(cluster["hcho"].max())
            hcho_anomaly = float(cluster["hcho_anomaly"].mean())

            hotspot = HotspotCluster(
                hotspot_id=str(uuid.uuid4()),
                date=target_date,
                centroid_lat=round(centroid_lat, 4),
                centroid_lon=round(centroid_lon, 4),
                mean_hcho=round(mean_hcho, 6),
                max_hcho=round(max_hcho, 6),
                hcho_anomaly=round(hcho_anomaly, 3),
                cluster_size=len(cluster),
                member_lats=cluster["latitude"].tolist(),
                member_lons=cluster["longitude"].tolist(),
                member_hcho=cluster["hcho"].tolist(),
            )
            hotspots.append(hotspot)

        # Sort by anomaly descending
        hotspots.sort(key=lambda h: h.hcho_anomaly, reverse=True)
        logger.info(f"Detected {len(hotspots)} HCHO hotspots")
        return hotspots
