"""
Ferrari Race Intelligence Platform — Pit Stop Strategy Optimizer
================================================================

Evaluates all viable pit-stop strategies (1-stop, 2-stop, 3-stop) and
ranks them by total predicted race time.  Includes undercut / overcut
simulation relative to a rival.

Classes
-------
RaceStrategyOptimizer
    Core optimizer that evaluates and scores strategy combinations.

Example
-------
>>> from strategy.pit_optimizer import RaceStrategyOptimizer
>>> opt = RaceStrategyOptimizer(
...     total_laps=57, tire_model=model,
...     start_compound="SOFT", start_tyre_age=0,
... )
>>> results = opt.optimize()
>>> print(results.head())
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from itertools import product
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from config import (
    PIT_STOP_TIME_LOSS,
    TIRE_COMPOUNDS,
    UNDERCUT_ADVANTAGE_FRESH_TYRES,
    OVERCUT_ADVANTAGE_CLEAR_AIR,
)
from strategy.tire_model import TireModel

logger = logging.getLogger(__name__)

AVAILABLE_DRY_COMPOUNDS = ["SOFT", "MEDIUM", "HARD"]


@dataclass
class StrategyScenario:
    """Represents a single pit-stop strategy."""
    name: str
    num_stops: int
    stints: List[Dict]         # [{compound, start_lap, end_lap, tyre_age_at_end}]
    pit_laps: List[int]
    total_time: float = 0.0
    total_pit_loss: float = 0.0
    stint_times: List[float] = field(default_factory=list)
    rank: int = 0


class RaceStrategyOptimizer:
    """
    Evaluates all viable pit-stop strategies and returns the optimal
    race plan.

    Parameters
    ----------
    total_laps : int
        Total number of laps in the race.
    tire_model : TireModel
        A fitted ``TireModel`` instance for lap-time prediction.
    start_compound : str
        Compound used at race start.
    start_tyre_age : int
        Tyre age at the start (0 for new tyres).
    pit_loss : float
        Time lost per pit stop (pit lane + stationary).
    rival_pit_lap : int, optional
        Lap on which the main rival pits (for undercut/overcut analysis).
    """

    def __init__(
        self,
        total_laps: int,
        tire_model: TireModel,
        start_compound: str = "SOFT",
        start_tyre_age: int = 0,
        pit_loss: float = PIT_STOP_TIME_LOSS,
        rival_pit_lap: Optional[int] = None,
    ) -> None:
        self.total_laps = total_laps
        self.tire_model = tire_model
        self.start_compound = start_compound
        self.start_tyre_age = start_tyre_age
        self.pit_loss = pit_loss
        self.rival_pit_lap = rival_pit_lap

    # ── Main Optimizer ───────────────────────────────────────────────────

    def optimize(self, max_stops: int = 3, top_n: int = 5) -> pd.DataFrame:
        """
        Evaluate all possible strategies and return the best ones.

        Parameters
        ----------
        max_stops : int
            Maximum number of pit stops to consider (1–3).
        top_n : int
            Number of top strategies to return.

        Returns
        -------
        pd.DataFrame
            Ranked strategies with columns: ``Rank``, ``Name``,
            ``NumStops``, ``PitLaps``, ``Stints``, ``TotalTime``,
            ``PitTimeLoss``, ``Delta``.
        """
        scenarios: List[StrategyScenario] = []

        for n_stops in range(1, max_stops + 1):
            scenarios.extend(self._generate_strategies(n_stops))

        # Score each scenario
        for sc in scenarios:
            sc.total_time = self._calculate_race_time(sc)

        # Sort and rank
        scenarios.sort(key=lambda s: s.total_time)
        for i, sc in enumerate(scenarios, 1):
            sc.rank = i

        best_time = scenarios[0].total_time if scenarios else 0
        rows = []
        for sc in scenarios[:top_n]:
            rows.append({
                "Rank": sc.rank,
                "Name": sc.name,
                "NumStops": sc.num_stops,
                "PitLaps": sc.pit_laps,
                "Stints": self._format_stints(sc),
                "TotalTime": round(sc.total_time, 3),
                "PitTimeLoss": round(sc.total_pit_loss, 3),
                "Delta": round(sc.total_time - best_time, 3),
            })

        result = pd.DataFrame(rows)
        logger.info(
            "Optimizer: evaluated %d strategies, best = %s (%.3fs)",
            len(scenarios),
            scenarios[0].name if scenarios else "N/A",
            best_time,
        )
        return result

    # ── Undercut / Overcut ───────────────────────────────────────────────

    def simulate_undercut_overcut(
        self,
        base_pit_lap: int,
        compound_before: str = "MEDIUM",
        compound_after: str = "HARD",
        window: int = 3,
    ) -> pd.DataFrame:
        """
        Simulate pitting 1–*window* laps earlier (undercut) and later
        (overcut) relative to *base_pit_lap*.

        Parameters
        ----------
        base_pit_lap : int
            The reference pit-stop lap.
        compound_before : str
            Compound used before the stop.
        compound_after : str
            Compound used after the stop.
        window : int
            Number of laps early/late to test.

        Returns
        -------
        pd.DataFrame
            Columns: ``Strategy``, ``PitLap``, ``TotalTime``, ``Delta``,
            ``Advantage``.
        """
        results = []
        base_time = self._stint_time(compound_before, 1, base_pit_lap) + \
                    self.pit_loss + \
                    self._stint_time(compound_after, 1, self.total_laps - base_pit_lap)

        for offset in range(-window, window + 1):
            pit_lap = base_pit_lap + offset
            if pit_lap < 2 or pit_lap >= self.total_laps:
                continue

            stint1_time = self._stint_time(compound_before, 1, pit_lap)
            stint2_time = self._stint_time(compound_after, 1, self.total_laps - pit_lap)
            total = stint1_time + self.pit_loss + stint2_time

            # Apply undercut/overcut bonuses
            advantage = 0.0
            if offset < 0:
                advantage = UNDERCUT_ADVANTAGE_FRESH_TYRES * abs(offset) * 0.5
                total -= advantage
                strategy = f"Undercut ({abs(offset)} lap{'s' if abs(offset)>1 else ''} early)"
            elif offset > 0:
                advantage = OVERCUT_ADVANTAGE_CLEAR_AIR * offset * 0.3
                total -= advantage
                strategy = f"Overcut ({offset} lap{'s' if offset>1 else ''} late)"
            else:
                strategy = "Baseline"

            results.append({
                "Strategy": strategy,
                "PitLap": pit_lap,
                "TotalTime": round(total, 3),
                "Delta": round(total - base_time, 3),
                "Advantage": round(advantage, 3),
            })

        return pd.DataFrame(results).sort_values("TotalTime").reset_index(drop=True)

    # ── Strategy Generation ──────────────────────────────────────────────

    def _generate_strategies(self, n_stops: int) -> List[StrategyScenario]:
        """Generate all compound-combination strategies for *n_stops*."""
        strategies = []

        # Possible compounds for each stint beyond the first
        after_compounds = AVAILABLE_DRY_COMPOUNDS

        # Determine valid pit lap ranges
        min_stint = 5
        max_stint = self.total_laps - min_stint

        if n_stops == 1:
            pit_lap_options = range(
                max(min_stint, 10),
                min(max_stint, self.total_laps - min_stint + 1),
                3,  # step for performance
            )
            for pit_lap, comp2 in product(pit_lap_options, after_compounds):
                # Must use at least 2 different compounds in a dry race
                if comp2 == self.start_compound:
                    continue
                sc = StrategyScenario(
                    name=f"1-Stop: {self.start_compound}→{comp2} (L{pit_lap})",
                    num_stops=1,
                    stints=[
                        {"compound": self.start_compound, "start": 1, "end": pit_lap},
                        {"compound": comp2, "start": pit_lap + 1, "end": self.total_laps},
                    ],
                    pit_laps=[pit_lap],
                )
                strategies.append(sc)

        elif n_stops == 2:
            step = 4
            for pit1 in range(min_stint, self.total_laps - 2 * min_stint, step):
                for pit2 in range(pit1 + min_stint, self.total_laps - min_stint, step):
                    for comp2, comp3 in product(after_compounds, after_compounds):
                        sc = StrategyScenario(
                            name=f"2-Stop: {self.start_compound}→{comp2}→{comp3} (L{pit1},L{pit2})",
                            num_stops=2,
                            stints=[
                                {"compound": self.start_compound, "start": 1, "end": pit1},
                                {"compound": comp2, "start": pit1 + 1, "end": pit2},
                                {"compound": comp3, "start": pit2 + 1, "end": self.total_laps},
                            ],
                            pit_laps=[pit1, pit2],
                        )
                        strategies.append(sc)

        elif n_stops == 3:
            step = 6
            for pit1 in range(min_stint, self.total_laps - 3 * min_stint, step):
                for pit2 in range(pit1 + min_stint, self.total_laps - 2 * min_stint, step):
                    for pit3 in range(pit2 + min_stint, self.total_laps - min_stint, step):
                        for comp2, comp3, comp4 in product(
                            after_compounds, after_compounds, after_compounds
                        ):
                            sc = StrategyScenario(
                                name=(
                                    f"3-Stop: {self.start_compound}→{comp2}→"
                                    f"{comp3}→{comp4} (L{pit1},L{pit2},L{pit3})"
                                ),
                                num_stops=3,
                                stints=[
                                    {"compound": self.start_compound, "start": 1, "end": pit1},
                                    {"compound": comp2, "start": pit1 + 1, "end": pit2},
                                    {"compound": comp3, "start": pit2 + 1, "end": pit3},
                                    {"compound": comp4, "start": pit3 + 1, "end": self.total_laps},
                                ],
                                pit_laps=[pit1, pit2, pit3],
                            )
                            strategies.append(sc)

        logger.info("Generated %d %d-stop strategies", len(strategies), n_stops)
        return strategies

    # ── Race Time Calculation ────────────────────────────────────────────

    def _calculate_race_time(self, scenario: StrategyScenario) -> float:
        """Compute total race time for a strategy scenario."""
        total = 0.0
        scenario.stint_times = []

        for stint in scenario.stints:
            compound = stint["compound"]
            n_laps = stint["end"] - stint["start"] + 1
            stint_time = self._stint_time(compound, 1, n_laps)
            scenario.stint_times.append(stint_time)
            total += stint_time

        pit_time = scenario.num_stops * self.pit_loss
        scenario.total_pit_loss = pit_time
        total += pit_time
        return total

    def _stint_time(
        self, compound: str, start_age: int, n_laps: int,
    ) -> float:
        """Sum predicted lap times for a stint."""
        total = 0.0
        for i in range(n_laps):
            age = start_age + i
            fuel_frac = 1.0 - (age / max(self.total_laps, 1))
            total += self.tire_model.predict_lap_time(compound, age, fuel_frac)
        return total

    @staticmethod
    def _format_stints(scenario: StrategyScenario) -> str:
        """Human-readable stint summary."""
        parts = []
        for i, stint in enumerate(scenario.stints):
            n = stint["end"] - stint["start"] + 1
            parts.append(f"{stint['compound']}({n}L)")
        return " → ".join(parts)
