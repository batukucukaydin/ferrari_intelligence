"""
Ferrari Race Intelligence Platform — Data Loader
=================================================

Fetches Formula 1 session, lap, and telemetry data through the FastF1
library.  Implements a local disk cache so identical queries are served
instantly on subsequent runs.

Example
-------
>>> from data.loader import get_race_session, get_laps_data
>>> session = get_race_session(2023, "Bahrain")
>>> laps = get_laps_data(session, "LEC")
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import fastf1
import pandas as pd

from config import FASTF1_CACHE_DIR

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Cache Initialization
# ──────────────────────────────────────────────────────────────────────────────

def _ensure_cache() -> None:
    """Create the FastF1 disk cache directory and enable caching."""
    cache_path = Path(FASTF1_CACHE_DIR)
    cache_path.mkdir(parents=True, exist_ok=True)
    fastf1.Cache.enable_cache(str(cache_path))
    logger.info("FastF1 cache enabled at %s", cache_path.resolve())


_ensure_cache()

# ──────────────────────────────────────────────────────────────────────────────
# Session Loader
# ──────────────────────────────────────────────────────────────────────────────

def get_race_session(
    year: int,
    race_name: str,
    session_type: str = "R",
) -> fastf1.core.Session:
    """
    Load and return a fully-hydrated FastF1 session.

    Parameters
    ----------
    year : int
        Championship season year (e.g. 2023).
    race_name : str
        Official or common Grand Prix name (e.g. ``"Bahrain"``).
    session_type : str, optional
        Session identifier — ``"R"`` (Race), ``"Q"`` (Qualifying),
        ``"FP1"``/``"FP2"``/``"FP3"`` (Practice).  Defaults to ``"R"``.

    Returns
    -------
    fastf1.core.Session
        Session object with laps, telemetry, and weather loaded.

    Raises
    ------
    ValueError
        If *race_name* or *session_type* cannot be matched.
    ConnectionError
        If upstream Ergast / F1 servers are unreachable.
    """
    logger.info("Loading %d %s — session '%s' …", year, race_name, session_type)
    try:
        session = fastf1.get_session(year, race_name, session_type)
        session.load()
        logger.info(
            "Session loaded: %d laps across %d drivers",
            len(session.laps),
            session.laps["Driver"].nunique(),
        )
        return session
    except Exception as exc:  # pragma: no cover
        logger.error("Failed to load session: %s", exc)
        raise


# ──────────────────────────────────────────────────────────────────────────────
# Lap Data
# ──────────────────────────────────────────────────────────────────────────────

def get_laps_data(
    session: fastf1.core.Session,
    driver_code: str,
) -> pd.DataFrame:
    """
    Extract cleaned lap-level data for a single driver.

    The returned DataFrame contains one row per completed lap with the
    following columns:

    - ``LapNumber``, ``LapTime`` (timedelta → seconds),
    - ``Compound``, ``TyreLife``,
    - ``Sector1Time``, ``Sector2Time``, ``Sector3Time`` (seconds),
    - ``PitInTime``, ``PitOutTime`` (NaT if not a pit lap),
    - ``IsPersonalBest`` (bool), ``Position``.

    Parameters
    ----------
    session : fastf1.core.Session
        A loaded race session.
    driver_code : str
        Three-letter driver abbreviation (e.g. ``"LEC"``).

    Returns
    -------
    pd.DataFrame
        Lap data with numeric times in seconds.
    """
    laps = session.laps.pick_drivers(driver_code).copy()
    if laps.empty:
        logger.warning("No laps found for driver '%s'", driver_code)
        return pd.DataFrame()

    # Convert timedelta columns to float seconds
    time_cols = ["LapTime", "Sector1Time", "Sector2Time", "Sector3Time",
                 "PitInTime", "PitOutTime"]
    for col in time_cols:
        if col in laps.columns:
            laps[col] = laps[col].dt.total_seconds()

    # Select and order relevant columns (exclude IsPersonalBest — it's
    # a timedelta in FastF1 v3.x which breaks JSON serialization)
    keep_cols = [
        "LapNumber", "LapTime", "Compound", "TyreLife",
        "Sector1Time", "Sector2Time", "Sector3Time",
        "PitInTime", "PitOutTime", "Position",
    ]
    available = [c for c in keep_cols if c in laps.columns]
    result = laps[available].reset_index(drop=True)

    # Ensure numeric columns are plain floats (no Timedelta remnants)
    for col in result.columns:
        if result[col].dtype == "timedelta64[ns]":
            result[col] = result[col].dt.total_seconds()

    logger.info(
        "Driver %s: %d laps loaded (compounds: %s)",
        driver_code,
        len(result),
        result["Compound"].unique().tolist() if "Compound" in result.columns else "N/A",
    )
    return result


# ──────────────────────────────────────────────────────────────────────────────
# Telemetry Data
# ──────────────────────────────────────────────────────────────────────────────

def get_telemetry(
    session: fastf1.core.Session,
    driver_code: str,
    lap_number: Optional[int] = None,
) -> pd.DataFrame:
    """
    Retrieve high-frequency telemetry channels for a driver.

    Channels include: ``Speed`` (km/h), ``Throttle`` (%), ``Brake`` (bool),
    ``DRS`` (int), ``nGear``, ``RPM``, ``Distance`` (m),
    ``X``/``Y``/``Z`` (position), and ``Time``.

    Parameters
    ----------
    session : fastf1.core.Session
        A loaded race session.
    driver_code : str
        Three-letter driver abbreviation.
    lap_number : int, optional
        Specific lap to retrieve.  If ``None``, the fastest lap is used.

    Returns
    -------
    pd.DataFrame
        Telemetry DataFrame sorted by ``Distance``.
    """
    laps = session.laps.pick_drivers(driver_code)
    if laps.empty:
        logger.warning("No laps found for driver '%s'", driver_code)
        return pd.DataFrame()

    try:
        if lap_number is not None:
            lap = laps[laps["LapNumber"] == lap_number].iloc[0]
        else:
            lap = laps.pick_fastest()

        telemetry = lap.get_telemetry()
        telemetry = telemetry.sort_values("Distance").reset_index(drop=True)

        logger.info(
            "Telemetry loaded for %s lap %s — %d samples",
            driver_code,
            lap_number or "fastest",
            len(telemetry),
        )
        return telemetry

    except (IndexError, KeyError, Exception) as exc:
        logger.error("Telemetry fetch failed for %s: %s", driver_code, exc)
        return pd.DataFrame()


# ──────────────────────────────────────────────────────────────────────────────
# Multi-Driver Loader (convenience)
# ──────────────────────────────────────────────────────────────────────────────

def get_all_drivers_laps(
    session: fastf1.core.Session,
    drivers: Optional[list[str]] = None,
) -> pd.DataFrame:
    """
    Load lap data for multiple drivers and concatenate into a single
    DataFrame with an added ``Driver`` column.

    Parameters
    ----------
    session : fastf1.core.Session
        A loaded race session.
    drivers : list[str], optional
        Driver codes to include.  If ``None``, all drivers are loaded.

    Returns
    -------
    pd.DataFrame
        Combined lap data across requested drivers.
    """
    if drivers is None:
        drivers = session.laps["Driver"].unique().tolist()

    frames: list[pd.DataFrame] = []
    for drv in drivers:
        df = get_laps_data(session, drv)
        if not df.empty:
            df["Driver"] = drv
            frames.append(df)

    if not frames:
        return pd.DataFrame()

    return pd.concat(frames, ignore_index=True)
