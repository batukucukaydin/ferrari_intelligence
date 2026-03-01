"""
Ferrari Race Intelligence Platform — Data Preprocessor
======================================================

Cleans raw FastF1 lap data: removes outlier laps (safety car, VSC,
red flags, in/out laps), applies fuel-load correction, and computes
per-compound pace statistics including tyre-life vs lap-time curves.

Example
-------
>>> from data.loader import get_race_session, get_laps_data
>>> from data.preprocessor import preprocess_laps
>>> session = get_race_session(2023, "Bahrain")
>>> raw = get_laps_data(session, "LEC")
>>> clean = preprocess_laps(raw, total_laps=57)
"""

from __future__ import annotations

import logging
from typing import Optional, Tuple

import numpy as np
import pandas as pd

from config import FUEL_CORRECTION_PER_LAP

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Outlier Removal
# ──────────────────────────────────────────────────────────────────────────────

def remove_outlier_laps(
    laps: pd.DataFrame,
    lap_time_threshold: float = 1.10,
) -> pd.DataFrame:
    """
    Remove laps that are not representative of true race pace.

    Laps removed:
    - Those slower than *lap_time_threshold* × median lap time
      (captures safety car, VSC, red-flag restarts, traffic).
    - In-laps and out-laps (pit entry / exit).
    - Laps with missing ``LapTime``.

    Parameters
    ----------
    laps : pd.DataFrame
        Raw lap data from ``loader.get_laps_data``.
    lap_time_threshold : float
        Multiplicative factor above median that marks a lap as an outlier.
        Default is 1.10 (10 % slower than median).

    Returns
    -------
    pd.DataFrame
        Cleaned lap data, re-indexed.
    """
    initial_count = len(laps)

    # Drop laps with missing times
    clean = laps.dropna(subset=["LapTime"]).copy()

    # Remove pit in-laps and out-laps
    if "PitInTime" in clean.columns:
        clean = clean[clean["PitInTime"].isna()]
    if "PitOutTime" in clean.columns:
        clean = clean[clean["PitOutTime"].isna()]

    # Statistical outlier clipping
    if not clean.empty:
        median_time = clean["LapTime"].median()
        upper_bound = median_time * lap_time_threshold
        lower_bound = median_time * 0.95  # also remove impossibly fast laps
        clean = clean[
            (clean["LapTime"] >= lower_bound) & (clean["LapTime"] <= upper_bound)
        ]

    removed = initial_count - len(clean)
    logger.info(
        "Outlier removal: %d → %d laps (%d removed)",
        initial_count, len(clean), removed,
    )
    return clean.reset_index(drop=True)


# ──────────────────────────────────────────────────────────────────────────────
# Fuel-Load Correction
# ──────────────────────────────────────────────────────────────────────────────

def apply_fuel_correction(
    laps: pd.DataFrame,
    total_laps: int,
    correction_per_lap: float = FUEL_CORRECTION_PER_LAP,
) -> pd.DataFrame:
    """
    Normalise lap times by subtracting the fuel-mass advantage gained
    as fuel burns throughout the race.

    A car gets lighter every lap, so later laps are naturally faster.
    We adjust all laps to a common fuel-load baseline (start of race).

    Parameters
    ----------
    laps : pd.DataFrame
        Lap data with ``LapNumber`` and ``LapTime`` columns.
    total_laps : int
        Total number of laps in the race (used for baseline).
    correction_per_lap : float
        Seconds gained per lap of fuel burn.  Default from ``config.py``.

    Returns
    -------
    pd.DataFrame
        DataFrame with added ``LapTimeCorrected`` column.
    """
    laps = laps.copy()
    fuel_advantage = (laps["LapNumber"] - 1) * correction_per_lap
    laps["FuelCorrection"] = fuel_advantage
    laps["LapTimeCorrected"] = laps["LapTime"] + fuel_advantage
    logger.info(
        "Fuel correction applied (%.3f s/lap, total laps=%d)",
        correction_per_lap, total_laps,
    )
    return laps


# ──────────────────────────────────────────────────────────────────────────────
# Compound Pace Statistics
# ──────────────────────────────────────────────────────────────────────────────

def compute_compound_pace(laps: pd.DataFrame) -> pd.DataFrame:
    """
    Compute average pace statistics per tyre compound.

    Returns
    -------
    pd.DataFrame
        Columns: ``Compound``, ``MeanLapTime``, ``MedianLapTime``,
        ``StdLapTime``, ``LapCount``, ``MeanTyreLife``.
    """
    if "LapTimeCorrected" in laps.columns:
        time_col = "LapTimeCorrected"
    else:
        time_col = "LapTime"

    stats = (
        laps.groupby("Compound")
        .agg(
            MeanLapTime=(time_col, "mean"),
            MedianLapTime=(time_col, "median"),
            StdLapTime=(time_col, "std"),
            LapCount=(time_col, "count"),
            MeanTyreLife=("TyreLife", "mean"),
        )
        .reset_index()
        .sort_values("MedianLapTime")
    )
    logger.info("Compound pace computed:\n%s", stats.to_string(index=False))
    return stats


# ──────────────────────────────────────────────────────────────────────────────
# Tyre-Life vs Lap Time
# ──────────────────────────────────────────────────────────────────────────────

def extract_tyre_life_curve(
    laps: pd.DataFrame,
    compound: Optional[str] = None,
) -> pd.DataFrame:
    """
    Build a tyre-life → lap-time relationship for degradation modelling.

    Parameters
    ----------
    laps : pd.DataFrame
        Cleaned, fuel-corrected lap data.
    compound : str, optional
        Filter to a specific compound.  If ``None``, all compounds are
        included and a ``Compound`` column is retained.

    Returns
    -------
    pd.DataFrame
        Columns: ``TyreLife``, ``LapTime`` (corrected if available),
        and optionally ``Compound``.
    """
    time_col = "LapTimeCorrected" if "LapTimeCorrected" in laps.columns else "LapTime"

    df = laps[["TyreLife", time_col, "Compound"]].dropna().copy()
    df = df.rename(columns={time_col: "LapTime"})

    if compound is not None:
        df = df[df["Compound"] == compound]

    return df.sort_values("TyreLife").reset_index(drop=True)


# ──────────────────────────────────────────────────────────────────────────────
# Full Pipeline
# ──────────────────────────────────────────────────────────────────────────────

def preprocess_laps(
    laps: pd.DataFrame,
    total_laps: int,
    lap_time_threshold: float = 1.10,
) -> pd.DataFrame:
    """
    Run the complete preprocessing pipeline on raw lap data.

    Steps:
    1. Remove outlier laps (SC, VSC, pit laps, red flags).
    2. Apply fuel-load correction.

    Parameters
    ----------
    laps : pd.DataFrame
        Raw lap data from ``loader.get_laps_data``.
    total_laps : int
        Total number of laps in the race.
    lap_time_threshold : float
        Outlier threshold factor.

    Returns
    -------
    pd.DataFrame
        Cleaned, fuel-corrected lap data.

    Example
    -------
    >>> clean = preprocess_laps(raw_laps, total_laps=57)
    """
    logger.info("Starting preprocessing pipeline …")
    clean = remove_outlier_laps(laps, lap_time_threshold)
    clean = apply_fuel_correction(clean, total_laps)
    logger.info("Preprocessing complete — %d clean laps", len(clean))
    return clean
