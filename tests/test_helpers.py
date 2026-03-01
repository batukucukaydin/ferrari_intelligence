"""
Test suite for utils/helpers module.
"""

import pytest
import numpy as np
import pandas as pd

from utils.helpers import (
    format_lap_time,
    seconds_to_mmss,
    format_delta,
    get_compound_color,
    get_driver_color,
    compound_color_map,
    summarise_stint,
)


class TestTimeFormatting:
    def test_format_lap_time_normal(self):
        assert format_lap_time(93.456) == "1:33.456"

    def test_format_lap_time_under_minute(self):
        result = format_lap_time(45.123)
        assert result == "0:45.123"

    def test_format_lap_time_nan(self):
        assert format_lap_time(float("nan")) == "—"

    def test_format_lap_time_zero(self):
        assert format_lap_time(0) == "—"

    def test_seconds_to_mmss(self):
        assert seconds_to_mmss(125) == "02:05"

    def test_format_delta_positive(self):
        assert format_delta(0.345) == "+0.345"

    def test_format_delta_negative(self):
        assert format_delta(-1.234) == "-1.234"

    def test_format_delta_nan(self):
        assert format_delta(float("nan")) == "—"


class TestColorHelpers:
    def test_compound_color_soft(self):
        assert get_compound_color("SOFT") == "#FF3333"

    def test_compound_color_unknown(self):
        assert get_compound_color("UNKNOWN") == "#888888"

    def test_driver_color_lec(self):
        assert get_driver_color("LEC") == "#DC0000"

    def test_compound_color_map(self):
        df = pd.DataFrame({"Compound": ["SOFT", "MEDIUM", "SOFT"]})
        cmap = compound_color_map(df)
        assert "SOFT" in cmap
        assert "MEDIUM" in cmap


class TestStintSummary:
    def test_summarise_stint(self):
        df = pd.DataFrame({
            "LapNumber": list(range(1, 11)),
            "Compound": ["SOFT"] * 5 + ["MEDIUM"] * 5,
            "LapTime": [95.0] * 10,
        })
        stints = summarise_stint(df)
        assert len(stints) == 2
        assert stints.iloc[0]["Compound"] == "SOFT"
        assert stints.iloc[1]["Compound"] == "MEDIUM"
        assert stints.iloc[0]["NumLaps"] == 5
