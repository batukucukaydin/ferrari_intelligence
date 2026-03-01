"""
Test suite for data preprocessor module.
"""

import pytest
import numpy as np
import pandas as pd

from data.preprocessor import (
    remove_outlier_laps,
    apply_fuel_correction,
    compute_compound_pace,
    extract_tyre_life_curve,
    preprocess_laps,
)


@pytest.fixture
def sample_laps() -> pd.DataFrame:
    """Create a realistic set of sample laps."""
    np.random.seed(42)
    n = 40
    return pd.DataFrame({
        "LapNumber": range(1, n + 1),
        "LapTime": np.random.normal(95, 0.5, n),
        "Compound": ["SOFT"] * 15 + ["MEDIUM"] * 15 + ["HARD"] * 10,
        "TyreLife": list(range(1, 16)) + list(range(1, 16)) + list(range(1, 11)),
        "Sector1Time": np.random.normal(30, 0.2, n),
        "Sector2Time": np.random.normal(35, 0.3, n),
        "Sector3Time": np.random.normal(30, 0.2, n),
        "PitInTime": [np.nan] * n,
        "PitOutTime": [np.nan] * n,
        "Position": [3] * n,
        "IsPersonalBest": [False] * n,
    })


@pytest.fixture
def laps_with_outliers(sample_laps: pd.DataFrame) -> pd.DataFrame:
    """Add some outlier laps (safety car, pit laps)."""
    df = sample_laps.copy()
    # Add a safety car lap (very slow)
    df.loc[5, "LapTime"] = 130.0
    # Add a missing lap
    df.loc[10, "LapTime"] = np.nan
    # Add a pit in-lap
    df.loc[15, "PitInTime"] = 115.0
    return df


class TestRemoveOutlierLaps:
    def test_removes_slow_laps(self, laps_with_outliers):
        clean = remove_outlier_laps(laps_with_outliers)
        assert len(clean) < len(laps_with_outliers)

    def test_removes_nan_laps(self, laps_with_outliers):
        clean = remove_outlier_laps(laps_with_outliers)
        assert clean["LapTime"].isna().sum() == 0

    def test_removes_pit_laps(self, laps_with_outliers):
        clean = remove_outlier_laps(laps_with_outliers)
        if "PitInTime" in clean.columns:
            assert clean["PitInTime"].notna().sum() == 0

    def test_preserves_normal_laps(self, sample_laps):
        clean = remove_outlier_laps(sample_laps)
        assert len(clean) >= len(sample_laps) * 0.8


class TestFuelCorrection:
    def test_adds_corrected_column(self, sample_laps):
        result = apply_fuel_correction(sample_laps, total_laps=57)
        assert "LapTimeCorrected" in result.columns
        assert "FuelCorrection" in result.columns

    def test_later_laps_have_higher_correction(self, sample_laps):
        result = apply_fuel_correction(sample_laps, total_laps=57)
        assert result.iloc[-1]["FuelCorrection"] > result.iloc[0]["FuelCorrection"]


class TestCompoundPace:
    def test_returns_all_compounds(self, sample_laps):
        pace = compute_compound_pace(sample_laps)
        compounds = pace["Compound"].tolist()
        assert "SOFT" in compounds
        assert "MEDIUM" in compounds

    def test_pace_columns(self, sample_laps):
        pace = compute_compound_pace(sample_laps)
        assert "MeanLapTime" in pace.columns
        assert "MedianLapTime" in pace.columns
        assert "LapCount" in pace.columns


class TestTyreLifeCurve:
    def test_returns_dataframe(self, sample_laps):
        curve = extract_tyre_life_curve(sample_laps, compound="SOFT")
        assert isinstance(curve, pd.DataFrame)
        assert "TyreLife" in curve.columns
        assert "LapTime" in curve.columns

    def test_filters_compound(self, sample_laps):
        curve = extract_tyre_life_curve(sample_laps, compound="SOFT")
        assert all(curve["Compound"] == "SOFT")


class TestPreprocessPipeline:
    def test_full_pipeline(self, laps_with_outliers):
        result = preprocess_laps(laps_with_outliers, total_laps=57)
        assert len(result) > 0
        assert "LapTimeCorrected" in result.columns
        assert result["LapTime"].isna().sum() == 0
