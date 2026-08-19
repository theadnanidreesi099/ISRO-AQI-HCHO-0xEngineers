"""
Shared Temporal Sequence Builder
================================
Constructs 3D spatio-temporal sequence tensors (N, timesteps, features)
from tabular observation datasets.

Used consistently by training, spatial cross-validation, and production inference.
Ensures true temporal sequence ordering (T-6 ... T) without row repetition.
"""
from __future__ import annotations

import logging
from typing import List, Tuple, Optional
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def build_sequences(
    df: pd.DataFrame,
    feature_cols: List[str],
    target_col: Optional[str] = "pm25",
    sequence_length: int = 7,
    group_col: Optional[str] = None,
    time_col: str = "day_of_year",
) -> Tuple[np.ndarray, Optional[np.ndarray]]:
    """
    Construct sequence arrays for sequence model training / inference.

    Args:
        df: Input DataFrame containing features and optional target.
        feature_cols: Column names to include in sequence features.
        target_col: Target column name (or None for inference).
        sequence_length: Number of time steps T in each sequence (default 7).
        group_col: Column to group spatial locations (e.g. 'grid_id' or 'station_id').
        time_col: Column ordering time.

    Returns:
        X_seq: numpy array of shape (N_sequences, sequence_length, n_features)
        y_seq: numpy array of shape (N_sequences,) or None if target_col is None or missing.
    """
    if df.empty:
        n_features = len(feature_cols)
        empty_X = np.empty((0, sequence_length, n_features), dtype=np.float32)
        empty_y = np.empty((0,), dtype=np.float32) if target_col else None
        return empty_X, empty_y

    df_sorted = df.copy()

    # Sort appropriately
    if group_col and group_col in df_sorted.columns:
        df_sorted.sort_values(by=[group_col, time_col], inplace=True)
        groups = df_sorted.groupby(group_col)
    else:
        df_sorted.sort_values(by=[time_col], inplace=True)
        groups = [(None, df_sorted)]

    X_sequences = []
    y_sequences = []

    for _, group_df in groups:
        if len(group_df) < sequence_length:
            continue
        
        feature_vals = group_df[feature_cols].values.astype(np.float32)
        target_vals = group_df[target_col].values.astype(np.float32) if (target_col and target_col in group_df.columns) else None

        for i in range(sequence_length, len(group_df) + 1):
            seq_x = feature_vals[i - sequence_length : i]
            X_sequences.append(seq_x)
            if target_vals is not None:
                y_sequences.append(target_vals[i - 1])

    if not X_sequences:
        n_features = len(feature_cols)
        X_out = np.empty((0, sequence_length, n_features), dtype=np.float32)
        y_out = np.empty((0,), dtype=np.float32) if target_col else None
        return X_out, y_out

    X_out = np.array(X_sequences, dtype=np.float32)
    y_out = np.array(y_sequences, dtype=np.float32) if y_sequences else None

    return X_out, y_out
