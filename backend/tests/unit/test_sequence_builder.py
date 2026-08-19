"""Unit tests for shared temporal sequence builder."""
import pandas as pd
import numpy as np
import pytest
from app.ml.sequence_builder import build_sequences


def test_build_sequences_basic():
    """Verify basic sequence building with T=7."""
    n_rows = 15
    feature_cols = ["aod", "no2"]
    df = pd.DataFrame({
        "day_of_year": np.arange(1, n_rows + 1),
        "aod": np.linspace(0.1, 1.5, n_rows),
        "no2": np.linspace(1e-5, 5e-5, n_rows),
        "pm25": np.linspace(20, 100, n_rows),
    })

    X_seq, y_seq = build_sequences(df, feature_cols, target_col="pm25", sequence_length=7)

    assert X_seq.shape == (9, 7, 2)
    assert len(y_seq) == 9
    # Ensure T-6 to T sequence order:
    np.testing.assert_allclose(X_seq[0, :, 0], df["aod"].iloc[0:7].values)
    np.testing.assert_allclose(y_seq[0], df["pm25"].iloc[6])


def test_build_sequences_short_df():
    """Verify behavior when DataFrame is shorter than sequence length."""
    df = pd.DataFrame({
        "day_of_year": [1, 2, 3],
        "aod": [0.1, 0.2, 0.3],
        "pm25": [20, 30, 40],
    })
    X_seq, y_seq = build_sequences(df, ["aod"], target_col="pm25", sequence_length=7)
    assert X_seq.shape[0] == 0
