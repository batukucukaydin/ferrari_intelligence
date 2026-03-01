"""
Test suite for tire degradation model.
"""

import pytest
import numpy as np
import pandas as pd

from strategy.tire_model import TireModel


@pytest.fixture
def synthetic_laps() -> pd.DataFrame:
    """Create synthetic lap data with known degradation."""
    np.random.seed(42)
    rows = []
    for compound, base, deg in [("SOFT", 94.5, 0.08), ("MEDIUM", 95.5, 0.05), ("HARD", 96.5, 0.03)]:
        for age in range(1, 25):
            lap_time = base + deg * (age - 1) + np.random.normal(0, 0.1)
            rows.append({
                "TyreLife": age,
                "LapTimeCorrected": lap_time,
                "Compound": compound,
                "LapNumber": age,
            })
    return pd.DataFrame(rows)


@pytest.fixture
def fitted_model(synthetic_laps: pd.DataFrame) -> TireModel:
    """Return a fitted TireModel."""
    model = TireModel()
    model.fit(synthetic_laps)
    return model


class TestTireModelFitting:
    def test_fits_all_compounds(self, fitted_model):
        assert len(fitted_model.models) == 3
        assert "SOFT" in fitted_model.models
        assert "MEDIUM" in fitted_model.models
        assert "HARD" in fitted_model.models

    def test_r2_reasonable(self, fitted_model):
        for name, cm in fitted_model.models.items():
            assert cm.r2_score > 0.5, f"{name} has low R² = {cm.r2_score}"

    def test_soft_degrades_faster(self, fitted_model):
        soft_deg = fitted_model.models["SOFT"].degradation_rate
        hard_deg = fitted_model.models["HARD"].degradation_rate
        assert soft_deg > hard_deg

    def test_base_lap_times_ordered(self, fitted_model):
        soft = fitted_model.models["SOFT"].base_lap_time
        hard = fitted_model.models["HARD"].base_lap_time
        assert soft < hard  # SOFT is faster initially


class TestTireModelPrediction:
    def test_predict_returns_float(self, fitted_model):
        result = fitted_model.predict_lap_time("SOFT", tyre_age=10, fuel_load=0.5)
        assert isinstance(result, float)

    def test_older_tyres_slower(self, fitted_model):
        t1 = fitted_model.predict_lap_time("SOFT", tyre_age=1)
        t20 = fitted_model.predict_lap_time("SOFT", tyre_age=20)
        assert t20 > t1

    def test_unknown_compound_fallback(self, fitted_model):
        result = fitted_model.predict_lap_time("UNKNOWN", tyre_age=5)
        assert result > 0

    def test_optimal_stint_positive(self, fitted_model):
        length = fitted_model.optimal_stint_length("SOFT")
        assert length > 0


class TestTireModelComparison:
    def test_comparison_summary(self, fitted_model):
        summary = fitted_model.comparison_summary()
        assert isinstance(summary, pd.DataFrame)
        assert len(summary) == 3
        assert "BaseLapTime" in summary.columns
