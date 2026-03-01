"""
Ferrari Race Intelligence Platform — Utility Helpers
====================================================

Shared formatting, colour, and DataFrame convenience functions
used across all modules.

Example
-------
>>> from utils.helpers import format_lap_time, seconds_to_mmss
>>> format_lap_time(93.456)
'1:33.456'
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from config import FERRARI_COLORS, DRIVER_COLORS, TIRE_COMPOUNDS

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Time Formatting
# ──────────────────────────────────────────────────────────────────────────────

def format_lap_time(seconds: float) -> str:
    """
    Convert seconds to ``M:SS.mmm`` format.

    Parameters
    ----------
    seconds : float
        Lap time in seconds (e.g. 93.456).

    Returns
    -------
    str
        Formatted time string (e.g. ``"1:33.456"``).

    Example
    -------
    >>> format_lap_time(93.456)
    '1:33.456'
    """
    if pd.isna(seconds) or seconds <= 0:
        return "—"
    minutes = int(seconds // 60)
    secs = seconds - minutes * 60
    return f"{minutes}:{secs:06.3f}"


def seconds_to_mmss(seconds: float) -> str:
    """
    Convert seconds to ``MM:SS`` format (no milliseconds).

    Parameters
    ----------
    seconds : float
        Duration in seconds.

    Returns
    -------
    str
        Formatted duration.
    """
    if pd.isna(seconds) or seconds <= 0:
        return "—"
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"


def format_delta(delta: float) -> str:
    """
    Format a time delta with sign prefix.

    Parameters
    ----------
    delta : float
        Time difference in seconds.

    Returns
    -------
    str
        E.g. ``"+0.345"`` or ``"-1.234"``.
    """
    if pd.isna(delta):
        return "—"
    sign = "+" if delta >= 0 else ""
    return f"{sign}{delta:.3f}"


# ──────────────────────────────────────────────────────────────────────────────
# Colour Helpers
# ──────────────────────────────────────────────────────────────────────────────

def get_compound_color(compound: str) -> str:
    """
    Return the display colour for a Pirelli tyre compound.

    Parameters
    ----------
    compound : str
        Compound name (e.g. ``"SOFT"``).

    Returns
    -------
    str
        Hex colour string.
    """
    spec = TIRE_COMPOUNDS.get(compound)
    return spec["color"] if spec else "#888888"


def get_driver_color(driver: str) -> str:
    """
    Return the themed colour for a driver.

    Parameters
    ----------
    driver : str
        Three-letter driver abbreviation.

    Returns
    -------
    str
        Hex colour string.
    """
    return DRIVER_COLORS.get(driver, FERRARI_COLORS["light_gray"])


def compound_color_map(laps: pd.DataFrame) -> Dict[str, str]:
    """
    Build a compound → colour mapping from the compounds present in *laps*.

    Parameters
    ----------
    laps : pd.DataFrame
        DataFrame with a ``Compound`` column.

    Returns
    -------
    dict[str, str]
        Mapping of compound name to hex colour.
    """
    compounds = laps["Compound"].dropna().unique()
    return {c: get_compound_color(c) for c in compounds}


# ──────────────────────────────────────────────────────────────────────────────
# DataFrame Helpers
# ──────────────────────────────────────────────────────────────────────────────

def safe_get(df: pd.DataFrame, col: str, default: Any = np.nan) -> pd.Series:
    """
    Safely retrieve a column from a DataFrame, returning a Series of
    *default* values if the column does not exist.

    Parameters
    ----------
    df : pd.DataFrame
        Source DataFrame.
    col : str
        Column name to retrieve.
    default : Any
        Fill value if column is missing.

    Returns
    -------
    pd.Series
    """
    return df[col] if col in df.columns else pd.Series(default, index=df.index)


def summarise_stint(laps: pd.DataFrame) -> pd.DataFrame:
    """
    Group consecutive laps by tyre compound into stints.

    Parameters
    ----------
    laps : pd.DataFrame
        Lap data sorted by ``LapNumber`` with ``Compound`` column.

    Returns
    -------
    pd.DataFrame
        Columns: ``StintNumber``, ``Compound``, ``StartLap``, ``EndLap``,
        ``NumLaps``, ``MeanLapTime``.
    """
    time_col = "LapTimeCorrected" if "LapTimeCorrected" in laps.columns else "LapTime"
    df = laps.sort_values("LapNumber").copy()
    df["StintChange"] = (df["Compound"] != df["Compound"].shift()).cumsum()

    stints = (
        df.groupby("StintChange")
        .agg(
            Compound=("Compound", "first"),
            StartLap=("LapNumber", "min"),
            EndLap=("LapNumber", "max"),
            NumLaps=("LapNumber", "count"),
            MeanLapTime=(time_col, "mean"),
        )
        .reset_index(drop=True)
    )
    stints.index.name = "StintNumber"
    stints = stints.reset_index()
    stints["StintNumber"] += 1
    return stints


# ──────────────────────────────────────────────────────────────────────────────
# Logging Setup
# ──────────────────────────────────────────────────────────────────────────────

def setup_logging(level: int = logging.INFO) -> None:
    """
    Configure root logger with a clean formatter.

    Parameters
    ----------
    level : int
        Logging level (default ``logging.INFO``).
    """
    fmt = "%(asctime)s │ %(levelname)-7s │ %(name)-28s │ %(message)s"
    logging.basicConfig(level=level, format=fmt, datefmt="%H:%M:%S")
    # Silence noisy libraries
    logging.getLogger("fastf1").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
