"""
Ferrari Race Intelligence Platform — Configuration Module

Centralizes all configurable parameters: season/race defaults, tire compound
specifications, pit stop constants, and the Ferrari visual identity palette.
"""

from typing import Dict, List, Tuple

# ──────────────────────────────────────────────────────────────────────────────
# Season & Race Defaults
# ──────────────────────────────────────────────────────────────────────────────
DEFAULT_SEASON: int = 2023
DEFAULT_RACE: str = "Bahrain"
FERRARI_DRIVERS: List[str] = ["LEC", "SAI"]

# Full 2023 calendar for season-level analysis
SEASON_2023_RACES: List[str] = [
    "Bahrain", "Saudi Arabia", "Australia", "Azerbaijan", "Miami",
    "Monaco", "Spain", "Canada", "Austria", "Great Britain",
    "Hungary", "Belgium", "Netherlands", "Italy", "Singapore",
    "Japan", "Qatar", "United States", "Mexico", "São Paulo", "Las Vegas",
    "Abu Dhabi",
]

# ──────────────────────────────────────────────────────────────────────────────
# Pirelli Tire Compounds
# ──────────────────────────────────────────────────────────────────────────────
# Nominal degradation rate: seconds lost per lap of tyre life
TIRE_COMPOUNDS: Dict[str, Dict] = {
    "SOFT": {
        "color": "#FF3333",
        "nominal_degradation_per_lap": 0.08,   # sec/lap
        "optimal_window": (1, 18),               # ideal stint length range
        "cliff_lap": 22,                          # performance cliff
    },
    "MEDIUM": {
        "color": "#FFD700",
        "nominal_degradation_per_lap": 0.05,
        "optimal_window": (1, 28),
        "cliff_lap": 35,
    },
    "HARD": {
        "color": "#FFFFFF",
        "nominal_degradation_per_lap": 0.03,
        "optimal_window": (1, 40),
        "cliff_lap": 50,
    },
    "INTERMEDIATE": {
        "color": "#39B54A",
        "nominal_degradation_per_lap": 0.06,
        "optimal_window": (1, 30),
        "cliff_lap": 40,
    },
    "WET": {
        "color": "#0072C6",
        "nominal_degradation_per_lap": 0.07,
        "optimal_window": (1, 25),
        "cliff_lap": 30,
    },
}

# Mapping from FastF1 compound names to our canonical names
COMPOUND_MAPPING: Dict[str, str] = {
    "SOFT": "SOFT",
    "MEDIUM": "MEDIUM",
    "HARD": "HARD",
    "INTERMEDIATE": "INTERMEDIATE",
    "WET": "WET",
    # Legacy / alternate names
    "ULTRASOFT": "SOFT",
    "SUPERSOFT": "SOFT",
    "HYPERSOFT": "SOFT",
}

# ──────────────────────────────────────────────────────────────────────────────
# Pit Stop Constants
# ──────────────────────────────────────────────────────────────────────────────
PIT_STOP_TIME_LOSS: float = 22.0        # Total pit lane time loss in seconds
PIT_STOP_STATIONARY: float = 2.5        # Average stationary time (sec)
UNSAFE_RELEASE_PENALTY: float = 5.0     # FIA unsafe release penalty (sec)
UNSAFE_RELEASE_PROBABILITY: float = 0.02  # ~2% risk per stop

# ──────────────────────────────────────────────────────────────────────────────
# Fuel Model
# ──────────────────────────────────────────────────────────────────────────────
FUEL_CORRECTION_PER_LAP: float = 0.055  # seconds faster per lap (fuel burn)
TOTAL_FUEL_LOAD_KG: float = 110.0       # max fuel at race start (kg)

# ──────────────────────────────────────────────────────────────────────────────
# Undercut / Overcut Parameters
# ──────────────────────────────────────────────────────────────────────────────
UNDERCUT_ADVANTAGE_FRESH_TYRES: float = 1.5  # seconds gained on out-lap
OVERCUT_ADVANTAGE_CLEAR_AIR: float = 0.8     # seconds gained from clean air

# ──────────────────────────────────────────────────────────────────────────────
# Ferrari Visual Identity (Dashboard Theme)
# ──────────────────────────────────────────────────────────────────────────────
FERRARI_COLORS: Dict[str, str] = {
    "primary_red": "#DC0000",
    "dark_red": "#A80000",
    "black": "#1A1A1A",
    "dark_bg": "#0D0D0D",
    "card_bg": "#1E1E1E",
    "white": "#FFFFFF",
    "light_gray": "#B0B0B0",
    "accent_yellow": "#FFD700",
    "success_green": "#00C853",
    "warning_orange": "#FF6D00",
}

# Driver-specific colors for comparison charts
DRIVER_COLORS: Dict[str, str] = {
    "LEC": "#DC0000",   # Charles Leclerc — Ferrari Red
    "SAI": "#FFD700",   # Carlos Sainz  — Gold accent
    "VER": "#1E41FF",   # Verstappen (competitor reference)
    "PER": "#6692FF",   # Perez (competitor reference)
}

# ──────────────────────────────────────────────────────────────────────────────
# FastF1 Cache
# ──────────────────────────────────────────────────────────────────────────────
FASTF1_CACHE_DIR: str = "./fastf1_cache"

# ──────────────────────────────────────────────────────────────────────────────
# Dashboard Server
# ──────────────────────────────────────────────────────────────────────────────
DASH_HOST: str = "127.0.0.1"
DASH_PORT: int = 8050
DASH_DEBUG: bool = True
