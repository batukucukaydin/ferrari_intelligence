"""
Test suite for pit stop optimizer.
"""

import pytest
import numpy as np
import pandas as pd

from strategy.tire_model import TireModel, CompoundModel
from strategy.pit_optimizer import RaceStrategyOptimizer


@pytest.fixture
def simple_tire_model() -> TireModel:
    """Build a simple tire model with known parameters."""
    from sklearn.linear_model import LinearRegression

    model = TireModel()
    for compound, base, deg in [("SOFT", 94.5, 0.08), ("MEDIUM", 95.5, 0.05), ("HARD", 96.5, 0.03)]:
        X = np.arange(1, 31).reshape(-1, 1)
        y = base + deg * (X.flatten() - 1)
        lr = LinearRegression().fit(X, y)
        cm = CompoundModel(
            compound=compound,
            model_type="linear",
            coefficients=lr.coef_,
            intercept=lr.intercept_,
            r2_score=1.0,
            base_lap_time=base,
            degradation_rate=deg,
            optimal_stint=20,
            _linear_model=lr,
        )
        model.models[compound] = cm
    return model


@pytest.fixture
def optimizer(simple_tire_model: TireModel) -> RaceStrategyOptimizer:
    """Build optimizer for a 57-lap race."""
    return RaceStrategyOptimizer(
        total_laps=57,
        tire_model=simple_tire_model,
        start_compound="SOFT",
        pit_loss=22.0,
    )


class TestRaceStrategyOptimizer:
    def test_optimize_returns_dataframe(self, optimizer):
        results = optimizer.optimize(max_stops=2, top_n=5)
        assert isinstance(results, pd.DataFrame)
        assert len(results) > 0

    def test_top_strategy_has_rank_1(self, optimizer):
        results = optimizer.optimize(max_stops=2, top_n=3)
        assert results.iloc[0]["Rank"] == 1

    def test_delta_is_zero_for_best(self, optimizer):
        results = optimizer.optimize(max_stops=2, top_n=3)
        assert results.iloc[0]["Delta"] == 0.0

    def test_strategies_sorted_by_time(self, optimizer):
        results = optimizer.optimize(max_stops=2, top_n=5)
        times = results["TotalTime"].tolist()
        assert times == sorted(times)

    def test_1_stop_strategies_exist(self, optimizer):
        results = optimizer.optimize(max_stops=1, top_n=10)
        assert all(results["NumStops"] == 1)


class TestUndercutOvercut:
    def test_returns_dataframe(self, optimizer):
        uc = optimizer.simulate_undercut_overcut(base_pit_lap=19)
        assert isinstance(uc, pd.DataFrame)
        assert len(uc) > 0

    def test_has_baseline(self, optimizer):
        uc = optimizer.simulate_undercut_overcut(base_pit_lap=19)
        assert "Baseline" in uc["Strategy"].values

    def test_has_undercut(self, optimizer):
        uc = optimizer.simulate_undercut_overcut(base_pit_lap=19, window=2)
        strategies = uc["Strategy"].tolist()
        assert any("Undercut" in s for s in strategies)
