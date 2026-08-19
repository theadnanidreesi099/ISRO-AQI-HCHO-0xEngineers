"""
Indian AQI Calculation Engine
==============================
Implements the Central Pollution Control Board (CPCB) National Ambient Air Quality
Standards (NAAQS) sub-index methodology.

Reference: CPCB AQI Technical Document, 2014.
https://cpcb.nic.in/displaypdf.php?id=bmF0aW9uYWwtYWlyLXF1YWxpdHktaW5kZXgvQVFJX0RvY3VtZW50LnBkZg==

Method:
    1. For each pollutant, compute a sub-index using piecewise linear interpolation
       between CPCB breakpoint concentration ranges and their corresponding AQI ranges.
    2. The overall AQI is the maximum of all valid sub-indices (CPCB standard).

Breakpoints are per 24-hour averages for PM2.5, PM10, NO2, SO2, CO, O3, NH3.

Scientific notes:
    - Only PM2.5 is predicted by the ML model.
    - Other pollutants may be included when satellite/ground data are available.
    - Always clearly label PREDICTED PM2.5 separately from DERIVED AQI.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple
import math


# ── AQI Category Definitions ──────────────────────────────────
AQI_CATEGORIES = {
    (0, 50): ("Good", "#00B050"),
    (51, 100): ("Satisfactory", "#92D050"),
    (101, 200): ("Moderate", "#FFFF00"),
    (201, 300): ("Poor", "#FF7F00"),
    (301, 400): ("Very Poor", "#FF0000"),
    (401, 500): ("Severe", "#7030A0"),
}


def get_aqi_category(aqi: int) -> Tuple[str, str]:
    """Return (category_name, hex_color) for a given AQI value."""
    for (lo, hi), (name, color) in AQI_CATEGORIES.items():
        if lo <= aqi <= hi:
            return name, color
    if aqi > 500:
        return "Severe+", "#7030A0"
    return "Unknown", "#CCCCCC"


# ── CPCB Breakpoint Tables ────────────────────────────────────
# Format: (C_low, C_high, AQI_low, AQI_high)
# Units: μg/m³ for PM, ppb for gas-phase (internal conversion applied)

PM25_BREAKPOINTS = [
    (0.0, 30.0, 0, 50),
    (30.0, 60.0, 51, 100),
    (60.0, 90.0, 101, 200),
    (90.0, 120.0, 201, 300),
    (120.0, 250.0, 301, 400),
    (250.0, 380.0, 401, 500),
]

PM10_BREAKPOINTS = [
    (0, 50, 0, 50),
    (50, 100, 51, 100),
    (100, 250, 101, 200),
    (250, 350, 201, 300),
    (350, 430, 301, 400),
    (430, 600, 401, 500),
]

NO2_BREAKPOINTS = [
    (0, 40, 0, 50),
    (40, 80, 51, 100),
    (80, 180, 101, 200),
    (180, 280, 201, 300),
    (280, 400, 301, 400),
    (400, 800, 401, 500),
]

SO2_BREAKPOINTS = [
    (0, 40, 0, 50),
    (40, 80, 51, 100),
    (80, 380, 101, 200),
    (380, 800, 201, 300),
    (800, 1600, 301, 400),
    (1600, 2100, 401, 500),
]

CO_BREAKPOINTS = [
    # CO in mg/m³
    (0, 1.0, 0, 50),
    (1.0, 2.0, 51, 100),
    (2.0, 10.0, 101, 200),
    (10.0, 17.0, 201, 300),
    (17.0, 34.0, 301, 400),
    (34.0, 50.0, 401, 500),
]

O3_BREAKPOINTS = [
    # O3 in μg/m³ (8-hour average)
    (0, 50, 0, 50),
    (50, 100, 51, 100),
    (100, 168, 101, 200),
    (168, 208, 201, 300),
    (208, 748, 301, 400),
    (748, 1000, 401, 500),
]

NH3_BREAKPOINTS = [
    (0, 200, 0, 50),
    (200, 400, 51, 100),
    (400, 800, 101, 200),
    (800, 1200, 201, 300),
    (1200, 1800, 301, 400),
    (1800, 2400, 401, 500),
]

POLLUTANT_BREAKPOINTS = {
    "pm25": PM25_BREAKPOINTS,
    "pm10": PM10_BREAKPOINTS,
    "no2": NO2_BREAKPOINTS,
    "so2": SO2_BREAKPOINTS,
    "co": CO_BREAKPOINTS,
    "o3": O3_BREAKPOINTS,
    "nh3": NH3_BREAKPOINTS,
}


@dataclass
class SubIndex:
    """Result of a single-pollutant sub-index calculation."""
    pollutant: str
    concentration: float
    sub_index: int
    category: str
    color: str
    valid: bool = True
    note: str = ""


def compute_sub_index(pollutant: str, concentration: float) -> SubIndex:
    """
    Compute AQI sub-index for a single pollutant using CPCB piecewise linear method.

    Args:
        pollutant: One of pm25, pm10, no2, so2, co, o3, nh3
        concentration: Ambient concentration in standard CPCB units
                       (μg/m³ for PM/NO2/SO2/O3; mg/m³ for CO)

    Returns:
        SubIndex with the computed sub-index value and category.

    Notes:
        The formula is:
            I = [(I_hi - I_lo) / (C_hi - C_lo)] × (C_p - C_lo) + I_lo

        where C_p is the measured concentration and the breakpoints
        [C_lo, C_hi] contain C_p.
    """
    if concentration < 0:
        return SubIndex(pollutant, concentration, 0, "Unknown", "#CCCCCC", valid=False,
                        note="Negative concentration")
    if math.isnan(concentration) or math.isinf(concentration):
        return SubIndex(pollutant, concentration, 0, "Unknown", "#CCCCCC", valid=False,
                        note="Invalid value")

    breakpoints = POLLUTANT_BREAKPOINTS.get(pollutant)
    if breakpoints is None:
        return SubIndex(pollutant, concentration, 0, "Unknown", "#CCCCCC", valid=False,
                        note=f"Unknown pollutant: {pollutant}")

    for (c_lo, c_hi, i_lo, i_hi) in breakpoints:
        if c_lo <= concentration <= c_hi:
            # Piecewise linear interpolation
            sub_idx = int(round(
                ((i_hi - i_lo) / (c_hi - c_lo)) * (concentration - c_lo) + i_lo
            ))
            sub_idx = max(0, min(500, sub_idx))
            category, color = get_aqi_category(sub_idx)
            return SubIndex(pollutant, concentration, sub_idx, category, color)

    # Above highest breakpoint → cap at 500
    sub_idx = 500
    category, color = get_aqi_category(sub_idx)
    return SubIndex(pollutant, concentration, sub_idx, category, color,
                    note="Concentration above highest breakpoint; capped at 500")


def compute_aqi(
    pm25: Optional[float] = None,
    pm10: Optional[float] = None,
    no2: Optional[float] = None,
    so2: Optional[float] = None,
    co: Optional[float] = None,
    o3: Optional[float] = None,
    nh3: Optional[float] = None,
) -> dict:
    """
    Compute the overall Indian AQI from available pollutant concentrations.

    CPCB standard: overall AQI = maximum of all valid sub-indices.
    At least one pollutant is required.

    Args:
        pm25: PM2.5 concentration (μg/m³, 24h average)
        pm10: PM10 concentration (μg/m³, 24h average)
        no2: NO2 (μg/m³, 24h average)
        so2: SO2 (μg/m³, 24h average)
        co: CO (mg/m³, 8h average)
        o3: O3 (μg/m³, 8h average)
        nh3: NH3 (μg/m³, 24h average)

    Returns:
        dict with:
            aqi: overall AQI (int)
            category: AQI category name
            color: hex color code
            sub_indices: list of individual pollutant sub-indices
            dominant_pollutant: pollutant driving the AQI
            valid_pollutants: count of valid sub-indices computed
    """
    inputs = {
        "pm25": pm25, "pm10": pm10, "no2": no2,
        "so2": so2, "co": co, "o3": o3, "nh3": nh3,
    }

    sub_indices: list[SubIndex] = []
    for pollutant, conc in inputs.items():
        if conc is not None:
            si = compute_sub_index(pollutant, conc)
            sub_indices.append(si)

    valid = [si for si in sub_indices if si.valid]
    if not valid:
        return {
            "aqi": None,
            "category": "Insufficient Data",
            "color": "#CCCCCC",
            "sub_indices": [],
            "dominant_pollutant": None,
            "valid_pollutants": 0,
        }

    dominant = max(valid, key=lambda s: s.sub_index)
    overall_aqi = dominant.sub_index
    category, color = get_aqi_category(overall_aqi)

    return {
        "aqi": overall_aqi,
        "category": category,
        "color": color,
        "sub_indices": [
            {
                "pollutant": si.pollutant,
                "concentration": si.concentration,
                "sub_index": si.sub_index,
                "category": si.category,
            }
            for si in valid
        ],
        "dominant_pollutant": dominant.pollutant,
        "valid_pollutants": len(valid),
    }


def pm25_to_aqi(pm25: float) -> Tuple[Optional[int], Optional[str]]:
    """
    Convenience function: PM2.5-only AQI.

    Returns (aqi_int, category_str) or (None, None) if invalid.
    This uses the full piecewise interpolation, NOT a linear equation.
    """
    si = compute_sub_index("pm25", pm25)
    if not si.valid:
        return None, None
    return si.sub_index, si.category
