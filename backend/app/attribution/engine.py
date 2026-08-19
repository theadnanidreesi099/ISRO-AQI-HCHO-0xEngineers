"""
Source Evidence Engine
======================
Produces evidence-based likelihood scores for candidate source regions
contributing to observed pollution at a receptor location.

All weights are stored in application configuration.
The UI must NOT manipulate individual weight values.

Evidence components:
    1. HCHO score        – normalized HCHO column density at source vs regional baseline
    2. Fire score        – fire count, FRP, confidence at source
    3. Wind alignment    – how well wind direction aligns source→destination
    4. Temporal alignment – temporal overlap between fire/HCHO events and receptor timing
    5. Ground observation – corroborating PM2.5 elevation at nearby stations

Missing data handling:
    Missing ground/fire evidence is tracked explicitly as unavailable (None)
    rather than converted to synthetic zeros. Confidence reflects evidence completeness.

Scientific disclaimer:
    Attribution scores are probabilistic and based on available satellite,
    meteorological, and fire data. They do not establish causal certainty.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any

from app.core.config import settings
from app.transport.wind_model import (
    wind_alignment_score, haversine_km, source_to_destination_transport
)


@dataclass
class SourceCandidate:
    """A candidate source region for attribution."""
    region_name: str
    lat: float
    lon: float

    # Raw evidence values (pre-scoring)
    hcho_mean: Optional[float] = None
    hcho_anomaly: Optional[float] = None
    fire_count: Optional[int] = None
    fire_frp_mean: Optional[float] = None
    fire_frp_max: Optional[float] = None
    wind_u: float = 0.0
    wind_v: float = 0.0
    ground_pm25: Optional[float] = None
    temporal_lag_hours: float = 0.0


@dataclass
class EvidenceScores:
    hcho: Optional[float] = None
    fire: Optional[float] = None
    wind_alignment: float = 0.0
    temporal_alignment: float = 0.0
    ground_observation: Optional[float] = None

    @property
    def as_dict(self) -> Dict[str, Any]:
        return {
            "hcho": round(self.hcho, 4) if self.hcho is not None else "unavailable",
            "fire": round(self.fire, 4) if self.fire is not None else "unavailable",
            "wind_alignment": round(self.wind_alignment, 4),
            "temporal_alignment": round(self.temporal_alignment, 4),
            "ground_observation": round(self.ground_observation, 4) if self.ground_observation is not None else "unavailable",
        }


@dataclass
class AttributionResult:
    source_region: str
    source_lat: float
    source_lon: float
    likelihood_score: float
    confidence: str
    rank: int
    evidence: EvidenceScores
    transport: Optional[object] = None
    fire_association: Optional[str] = None
    hcho_enhancement: Optional[float] = None


class EvidenceEngine:
    """
    Computes normalized evidence scores for candidate source regions.
    """

    def __init__(self):
        self.w_hcho = settings.EVIDENCE_WEIGHT_HCHO
        self.w_fire = settings.EVIDENCE_WEIGHT_FIRE
        self.w_wind = settings.EVIDENCE_WEIGHT_WIND
        self.w_temporal = settings.EVIDENCE_WEIGHT_TEMPORAL
        self.w_ground = settings.EVIDENCE_WEIGHT_GROUND

    def _normalize(self, value: float, min_val: float, max_val: float) -> float:
        """Min-max normalize a value to [0, 1]."""
        if max_val <= min_val:
            return 0.0
        return float(max(0.0, min(1.0, (value - min_val) / (max_val - min_val))))

    def score_hcho(
        self,
        candidate: SourceCandidate,
        regional_max_anomaly: float,
    ) -> Optional[float]:
        if candidate.hcho_anomaly is None:
            return None
        if regional_max_anomaly <= 0:
            return 0.0
        return self._normalize(max(0, candidate.hcho_anomaly), 0, regional_max_anomaly)

    def score_fire(
        self,
        candidate: SourceCandidate,
        max_fire_count: int,
        max_frp: float,
    ) -> Optional[float]:
        if candidate.fire_count is None:
            return None
        fire_count_score = self._normalize(candidate.fire_count, 0, max(1, max_fire_count))
        frp_score = self._normalize(candidate.fire_frp_mean or 0.0, 0, max(1, max_frp))
        return 0.6 * fire_count_score + 0.4 * frp_score

    def score_wind_alignment(
        self,
        candidate: SourceCandidate,
        dest_lat: float,
        dest_lon: float,
    ) -> float:
        wind_dir = 0.0
        if abs(candidate.wind_u) > 1e-6 or abs(candidate.wind_v) > 1e-6:
            wind_dir = (270.0 - math.degrees(math.atan2(candidate.wind_v, candidate.wind_u))) % 360.0

        return wind_alignment_score(
            candidate.lat, candidate.lon,
            dest_lat, dest_lon,
            wind_dir,
        )

    def score_temporal(
        self,
        candidate: SourceCandidate,
        expected_lag_hours: float = 24.0,
    ) -> float:
        if candidate.fire_count == 0 or candidate.fire_count is None:
            return 0.0
        lag = candidate.temporal_lag_hours
        sigma = expected_lag_hours * 0.5
        score = math.exp(-0.5 * ((lag - expected_lag_hours) / sigma) ** 2)
        return float(score)

    def score_ground_observation(
        self,
        candidate: SourceCandidate,
        pm25_poor_threshold: float = 60.0,
    ) -> Optional[float]:
        if candidate.ground_pm25 is None:
            return None
        return self._normalize(candidate.ground_pm25, pm25_poor_threshold, 120.0)

    def compute_attribution(
        self,
        candidates: List[SourceCandidate],
        dest_lat: float,
        dest_lon: float,
        compute_transport: bool = True,
    ) -> List[AttributionResult]:
        if not candidates:
            return []

        max_hcho_anomaly = max((c.hcho_anomaly for c in candidates if c.hcho_anomaly is not None), default=0) or 1.0
        max_fire_count = max((c.fire_count for c in candidates if c.fire_count is not None), default=1) or 1
        max_frp = max((c.fire_frp_mean for c in candidates if c.fire_frp_mean is not None), default=1) or 1

        results = []
        for candidate in candidates:
            speed = math.sqrt(candidate.wind_u**2 + candidate.wind_v**2)
            dist_km = haversine_km(candidate.lat, candidate.lon, dest_lat, dest_lon)
            expected_lag = (dist_km / max(speed, 0.5)) / 3.6

            hcho_s = self.score_hcho(candidate, max_hcho_anomaly)
            fire_s = self.score_fire(candidate, max_fire_count, max_frp)
            wind_s = self.score_wind_alignment(candidate, dest_lat, dest_lon)
            temp_s = self.score_temporal(candidate, expected_lag)
            ground_s = self.score_ground_observation(candidate)

            ev = EvidenceScores(
                hcho=hcho_s,
                fire=fire_s,
                wind_alignment=wind_s,
                temporal_alignment=temp_s,
                ground_observation=ground_s,
            )

            # Re-normalize weights based on available evidence sources
            active_weight = self.w_wind + self.w_temporal
            raw_score = self.w_wind * wind_s + self.w_temporal * temp_s

            missing_sources = 0
            if hcho_s is not None:
                active_weight += self.w_hcho
                raw_score += self.w_hcho * hcho_s
            else:
                missing_sources += 1

            if fire_s is not None:
                active_weight += self.w_fire
                raw_score += self.w_fire * fire_s
            else:
                missing_sources += 1

            if ground_s is not None:
                active_weight += self.w_ground
                raw_score += self.w_ground * ground_s
            else:
                missing_sources += 1

            likelihood = raw_score / active_weight if active_weight > 0 else 0.0

            # Penalize confidence tier if key evidence is missing
            if likelihood >= 0.65 and missing_sources == 0:
                confidence = "High"
            elif likelihood >= 0.40 or (likelihood >= 0.65 and missing_sources > 0):
                confidence = "Moderate"
            else:
                confidence = "Low"

            fire_assoc = _classify_fire_association(candidate)

            transport = None
            if compute_transport and speed > 0.1:
                transport = source_to_destination_transport(
                    candidate.lat, candidate.lon,
                    dest_lat, dest_lon,
                    candidate.wind_u, candidate.wind_v,
                )

            results.append(AttributionResult(
                source_region=candidate.region_name,
                source_lat=candidate.lat,
                source_lon=candidate.lon,
                likelihood_score=round(likelihood, 4),
                confidence=confidence,
                rank=0,
                evidence=ev,
                transport=transport,
                fire_association=fire_assoc,
                hcho_enhancement=candidate.hcho_anomaly,
            ))

        results.sort(key=lambda r: r.likelihood_score, reverse=True)
        for i, r in enumerate(results):
            r.rank = i + 1

        return results


def _classify_fire_association(candidate: SourceCandidate) -> str:
    if candidate.fire_count is None or candidate.fire_count == 0:
        return "No strong fire association"

    if (candidate.fire_frp_max or 0) > 500:
        return "Potential forest fire (high FRP)"
    elif (candidate.fire_frp_mean or 0) > 50 and (candidate.hcho_anomaly or 0) > 2.0:
        return "Potential agricultural residue burning"
    elif candidate.fire_count > 10:
        return "Potential widespread fire activity"
    elif candidate.fire_count > 0:
        return "Potential low-intensity fire activity"

    return "Other fire activity"
