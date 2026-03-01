"""
Test suite for config module.
"""

import pytest
from config import (
    DEFAULT_SEASON,
    DEFAULT_RACE,
    FERRARI_DRIVERS,
    TIRE_COMPOUNDS,
    PIT_STOP_TIME_LOSS,
    FERRARI_COLORS,
    SEASON_2023_RACES,
)


class TestConfig:
    """Verify configuration values are sensible."""

    def test_default_season(self):
        assert DEFAULT_SEASON == 2023

    def test_default_race(self):
        assert DEFAULT_RACE == "Bahrain"

    def test_ferrari_drivers(self):
        assert "LEC" in FERRARI_DRIVERS
        assert "SAI" in FERRARI_DRIVERS

    def test_tire_compounds_structure(self):
        for compound, spec in TIRE_COMPOUNDS.items():
            assert "color" in spec
            assert "nominal_degradation_per_lap" in spec
            assert "optimal_window" in spec
            assert "cliff_lap" in spec
            assert spec["nominal_degradation_per_lap"] > 0
            assert spec["cliff_lap"] > spec["optimal_window"][1]

    def test_pit_stop_time_positive(self):
        assert PIT_STOP_TIME_LOSS > 0

    def test_ferrari_colors_keys(self):
        assert "primary_red" in FERRARI_COLORS
        assert FERRARI_COLORS["primary_red"] == "#DC0000"

    def test_season_races(self):
        assert len(SEASON_2023_RACES) >= 20
        assert "Bahrain" in SEASON_2023_RACES
