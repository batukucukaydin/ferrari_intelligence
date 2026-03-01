"""
Ferrari Race Intelligence Platform — Tire Degradation Model
===========================================================

Models per-compound tyre degradation using historical lap data.
Supports both linear and polynomial regression, with automatic
model selection based on R² score.

Classes
-------
TireModel
    Fit, predict, and evaluate tyre degradation curves.

Example
-------
>>> from strategy.tire_model import TireModel
>>> model = TireModel()
>>> model.fit(clean_laps)
>>> predicted = model.predict_lap_time("SOFT", tyre_age=12, fuel_load=0.6)
>>> print(f"Predicted lap: {predicted:.3f}s")
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score
from sklearn.preprocessing import PolynomialFeatures

from config import TIRE_COMPOUNDS, FUEL_CORRECTION_PER_LAP

logger = logging.getLogger(__name__)


@dataclass
class CompoundModel:
    """Stores fitted model parameters for a single tyre compound."""
    compound: str
    model_type: str = "linear"            # "linear" or "polynomial"
    coefficients: np.ndarray = field(default_factory=lambda: np.array([]))
    intercept: float = 0.0
    r2_score: float = 0.0
    base_lap_time: float = 0.0            # predicted time at tyre_age=1
    degradation_rate: float = 0.0         # avg seconds lost per lap
    optimal_stint: int = 0
    poly_features: Optional[PolynomialFeatures] = None
    _linear_model: Optional[LinearRegression] = None


class TireModel:
    """
    Tyre degradation modelling engine.

    Fits degradation curves per compound and predicts lap time as a
    function of tyre age and (optionally) remaining fuel load.

    Parameters
    ----------
    poly_degree : int
        Degree of polynomial to try during fitting.  Default is 2
        (quadratic).

    Attributes
    ----------
    models : dict[str, CompoundModel]
        Fitted models keyed by compound name.
    """

    def __init__(self, poly_degree: int = 2) -> None:
        self.poly_degree = poly_degree
        self.models: Dict[str, CompoundModel] = {}

    # ── Fitting ──────────────────────────────────────────────────────────

    def fit(self, laps: pd.DataFrame) -> Dict[str, CompoundModel]:
        """
        Learn degradation parameters from historical lap data.

        Parameters
        ----------
        laps : pd.DataFrame
            Cleaned, fuel-corrected lap data with ``TyreLife``,
            ``LapTime`` (or ``LapTimeCorrected``), and ``Compound``.

        Returns
        -------
        dict[str, CompoundModel]
            Fitted models per compound.
        """
        time_col = "LapTimeCorrected" if "LapTimeCorrected" in laps.columns else "LapTime"

        for compound in laps["Compound"].dropna().unique():
            cdata = laps[laps["Compound"] == compound][["TyreLife", time_col]].dropna()
            if len(cdata) < 4:
                logger.warning("Skipping %s — only %d data points", compound, len(cdata))
                continue

            X = cdata["TyreLife"].values.reshape(-1, 1)
            y = cdata[time_col].values

            # --- Linear fit ---
            lin_model = LinearRegression().fit(X, y)
            lin_pred = lin_model.predict(X)
            lin_r2 = r2_score(y, lin_pred)

            # --- Polynomial fit ---
            poly = PolynomialFeatures(degree=self.poly_degree, include_bias=False)
            X_poly = poly.fit_transform(X)
            poly_model = LinearRegression().fit(X_poly, y)
            poly_pred = poly_model.predict(X_poly)
            poly_r2 = r2_score(y, poly_pred)

            # --- Select best model ---
            if poly_r2 > lin_r2 + 0.02:  # need meaningful improvement
                cm = CompoundModel(
                    compound=compound,
                    model_type="polynomial",
                    coefficients=poly_model.coef_,
                    intercept=poly_model.intercept_,
                    r2_score=poly_r2,
                    poly_features=poly,
                    _linear_model=poly_model,
                )
            else:
                cm = CompoundModel(
                    compound=compound,
                    model_type="linear",
                    coefficients=lin_model.coef_,
                    intercept=lin_model.intercept_,
                    r2_score=lin_r2,
                    _linear_model=lin_model,
                )

            # Derived metrics
            cm.base_lap_time = float(cm._linear_model.predict(
                poly.transform(np.array([[1]])) if cm.model_type == "polynomial"
                else np.array([[1]])
            )[0])
            cm.degradation_rate = float(lin_model.coef_[0])  # always from linear
            cm.optimal_stint = self._compute_optimal_stint(compound, cm)

            self.models[compound] = cm
            logger.info(
                "Fitted %s [%s]  r²=%.4f  base=%.3fs  deg=%.4fs/lap  opt=%d laps",
                compound, cm.model_type, cm.r2_score,
                cm.base_lap_time, cm.degradation_rate, cm.optimal_stint,
            )

        return self.models

    # ── Prediction ───────────────────────────────────────────────────────

    def predict_lap_time(
        self,
        compound: str,
        tyre_age: int,
        fuel_load: float = 1.0,
    ) -> float:
        """
        Predict the lap time for a given compound, tyre age and fuel load.

        Parameters
        ----------
        compound : str
            Tyre compound name (e.g. ``"SOFT"``).
        tyre_age : int
            Number of laps completed on this set (1-indexed).
        fuel_load : float
            Fraction of fuel remaining (1.0 = full, 0.0 = empty).
            Used to add a fuel-weight penalty.

        Returns
        -------
        float
            Predicted lap time in seconds.
        """
        if compound not in self.models:
            # Fall back to nominal model from config
            cfg = TIRE_COMPOUNDS.get(compound, TIRE_COMPOUNDS["MEDIUM"])
            base = self._fallback_base_time()
            return base + cfg["nominal_degradation_per_lap"] * (tyre_age - 1)

        cm = self.models[compound]
        X = np.array([[tyre_age]])
        if cm.model_type == "polynomial" and cm.poly_features is not None:
            X = cm.poly_features.transform(X)

        predicted = float(cm._linear_model.predict(X)[0])

        # Fuel correction: more fuel = slower
        fuel_penalty = fuel_load * FUEL_CORRECTION_PER_LAP * 30  # approx half-race
        predicted += fuel_penalty * 0.02  # scaled effect

        return predicted

    # ── Optimal Stint ────────────────────────────────────────────────────

    def optimal_stint_length(self, compound: str) -> int:
        """
        Return the ideal number of laps to stay on a compound before
        degradation becomes unacceptable.

        Parameters
        ----------
        compound : str
            Tyre compound name.

        Returns
        -------
        int
            Recommended stint length (laps).
        """
        if compound in self.models:
            return self.models[compound].optimal_stint

        cfg = TIRE_COMPOUNDS.get(compound)
        if cfg:
            return cfg["optimal_window"][1]
        return 20  # safe default

    # ── Comparison ───────────────────────────────────────────────────────

    def comparison_summary(self) -> pd.DataFrame:
        """
        Return a summary DataFrame comparing all fitted compounds.

        Returns
        -------
        pd.DataFrame
            Columns: ``Compound``, ``ModelType``, ``R2``, ``BaseLapTime``,
            ``DegradationRate``, ``OptimalStint``.
        """
        rows = []
        for name, cm in self.models.items():
            rows.append({
                "Compound": name,
                "ModelType": cm.model_type,
                "R2": round(cm.r2_score, 4),
                "BaseLapTime": round(cm.base_lap_time, 3),
                "DegradationRate": round(cm.degradation_rate, 4),
                "OptimalStint": cm.optimal_stint,
            })
        return pd.DataFrame(rows).sort_values("BaseLapTime")

    # ── Private Helpers ──────────────────────────────────────────────────

    @staticmethod
    def _compute_optimal_stint(compound: str, cm: CompoundModel) -> int:
        """Determine the stint length where marginal degradation exceeds a
        threshold (> 0.15 s/lap above base) or hits compound cliff."""
        cfg = TIRE_COMPOUNDS.get(compound)
        cliff = cfg["cliff_lap"] if cfg else 40
        threshold_per_lap = 0.15  # seconds above base deemed too slow

        # Estimate where degradation becomes unacceptable
        optimal = int(threshold_per_lap / max(cm.degradation_rate, 0.01))
        optimal = min(optimal, cliff)
        optimal = max(optimal, 5)  # minimum sensible stint
        return optimal

    def _fallback_base_time(self) -> float:
        """Average base lap time across fitted models (fallback reference)."""
        if self.models:
            return float(np.mean([m.base_lap_time for m in self.models.values()]))
        return 95.0  # reasonable F1 default
