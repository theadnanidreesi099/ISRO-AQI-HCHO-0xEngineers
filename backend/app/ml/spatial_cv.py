"""
Spatial Cross-Validation & Evaluation Module
============================================
Implements spatial group holdout and spatio-temporal cross-validation
to prevent spatial leakage in surface PM2.5 estimation models.
"""
from __future__ import annotations

import logging
from typing import Dict, List, Tuple, Generator
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

logger = logging.getLogger(__name__)


def compute_eval_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """
    Compute actual scientific metrics from ground truth and predictions.
    NO hardcoded fallback values.
    """
    if len(y_true) == 0 or len(y_pred) == 0:
        raise ValueError("Cannot compute evaluation metrics on empty array.")

    y_true = np.asarray(y_true, dtype=np.float64)
    y_pred = np.asarray(y_pred, dtype=np.float64)

    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    r2 = float(r2_score(y_true, y_pred))
    bias = float(np.mean(y_pred - y_true))

    # Pearson correlation coefficient
    if len(y_true) > 1 and np.std(y_true) > 0 and np.std(y_pred) > 0:
        corr = float(np.corrcoef(y_true, y_pred)[0, 1])
    else:
        corr = 0.0

    return {
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "r2": round(r2, 4),
        "bias": round(bias, 4),
        "correlation": round(corr, 4),
    }


def spatial_block_split(
    df: pd.DataFrame,
    lat_col: str = "latitude",
    lon_col: str = "longitude",
    grid_size_deg: float = 2.0,
    test_ratio: float = 0.2,
    seed: int = 42,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Partition spatial domain into 2°x2° spatial blocks and hold out a fraction for testing.
    Prevents spatial auto-correlation leakage between adjacent grid points.
    """
    df_copy = df.copy()
    lat_block = (df_copy[lat_col] / grid_size_deg).astype(int)
    lon_block = (df_copy[lon_col] / grid_size_deg).astype(int)
    df_copy["_spatial_block"] = lat_block.astype(str) + "_" + lon_block.astype(str)

    unique_blocks = df_copy["_spatial_block"].unique()
    rng = np.random.default_rng(seed)
    n_test_blocks = max(1, int(len(unique_blocks) * test_ratio))
    test_blocks = set(rng.choice(unique_blocks, size=n_test_blocks, replace=False))

    is_test = df_copy["_spatial_block"].isin(test_blocks)
    train_df = df_copy[~is_test].drop(columns=["_spatial_block"])
    test_df = df_copy[is_test].drop(columns=["_spatial_block"])

    logger.info(
        f"Spatial split created: {len(train_df)} train samples across {len(unique_blocks)-n_test_blocks} blocks, "
        f"{len(test_df)} test samples across {n_test_blocks} blocks."
    )
    return train_df, test_df
