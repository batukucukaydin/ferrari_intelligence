"""
Ferrari Race Intelligence Platform — Scenario Simulator
=======================================================

Answers "What if Ferrari had done X instead?" by running counterfactual
simulations against real race data.  Identifies critical decision points
in a race and evaluates alternative strategies.

Classes
-------
ScenarioSimulator
    Detects critical moments and simulates alternative outcomes.

Example
-------
>>> from strategy.scenario_simulator import ScenarioSimulator
>>> sim = ScenarioSimulator(session, tire_model, driver="LEC")
>>> results = sim.run_counterfactual()
>>> print(results)
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from config import PIT_STOP_TIME_LOSS, TIRE_COMPOUNDS
from strategy.tire_model import TireModel
from strategy.pit_optimizer import RaceStrategyOptimizer

logger = logging.getLogger(__name__)


class ScenarioSimulator:
    """
    Counterfactual race simulator for Ferrari strategy analysis.

    Identifies 3–5 critical moments from real race data (pit windows,
    safety cars, position changes) and simulates what would have
    happened with different decisions.

    Parameters
    ----------
    laps_data : pd.DataFrame
        Cleaned lap data for the driver of interest.
    all_laps : pd.DataFrame
        Cleaned lap data for ALL drivers (for relative analysis).
    tire_model : TireModel
        Fitted tyre degradation model.
    driver : str
        Three-letter driver code (e.g. ``"LEC"``).
    total_laps : int
        Total laps in the race.
    """

    def __init__(
        self,
        laps_data: pd.DataFrame,
        all_laps: pd.DataFrame,
        tire_model: TireModel,
        driver: str,
        total_laps: int,
    ) -> None:
        self.laps = laps_data
        self.all_laps = all_laps
        self.tire_model = tire_model
        self.driver = driver
        self.total_laps = total_laps
        self.critical_moments: List[Dict] = []
        self.results: List[Dict] = []

    # ── Critical Moment Detection ────────────────────────────────────────

    def detect_critical_moments(self) -> List[Dict]:
        """
        Identify 3–5 critical decision points in the race.

        Criteria:
        - **Pit stop windows**: laps where a stop was or could have been made.
        - **Position changes**: laps where the driver gained/lost ≥ 2 positions.
        - **Pace anomalies**: laps with sudden pace degradation (tyre cliff).

        Returns
        -------
        list[dict]
            Each dict has keys: ``lap``, ``type``, ``description``,
            ``actual_action``.
        """
        moments = []

        # 1. Detect actual pit stops
        if "PitOutTime" in self.laps.columns or "PitInTime" in self.laps.columns:
            # Use the original (un-cleaned) data via LapNumber gaps
            pass  # We'll reconstruct from compound changes

        # Detect compound changes → pit stop laps
        if "Compound" in self.laps.columns and len(self.laps) > 1:
            compounds = self.laps[["LapNumber", "Compound"]].dropna()
            for i in range(1, len(compounds)):
                if compounds.iloc[i]["Compound"] != compounds.iloc[i - 1]["Compound"]:
                    pit_lap = int(compounds.iloc[i]["LapNumber"])
                    old_c = compounds.iloc[i - 1]["Compound"]
                    new_c = compounds.iloc[i]["Compound"]
                    moments.append({
                        "lap": pit_lap,
                        "type": "pit_stop",
                        "description": f"Pit stop: {old_c} → {new_c}",
                        "actual_action": f"Stopped at lap {pit_lap}, changed to {new_c}",
                    })

        # 2. Detect position changes (≥ 2 places in one lap)
        if "Position" in self.laps.columns:
            pos = self.laps[["LapNumber", "Position"]].dropna()
            if len(pos) > 1:
                pos = pos.sort_values("LapNumber")
                pos["PosChange"] = pos["Position"].diff()
                big_changes = pos[pos["PosChange"].abs() >= 2]
                for _, row in big_changes.head(2).iterrows():
                    direction = "gained" if row["PosChange"] < 0 else "lost"
                    moments.append({
                        "lap": int(row["LapNumber"]),
                        "type": "position_change",
                        "description": (
                            f"{direction.title()} {abs(int(row['PosChange']))} "
                            f"positions on lap {int(row['LapNumber'])}"
                        ),
                        "actual_action": f"Position changed by {int(row['PosChange'])}",
                    })

        # 3. Detect pace degradation (sudden > 1s slower)
        time_col = "LapTimeCorrected" if "LapTimeCorrected" in self.laps.columns else "LapTime"
        if time_col in self.laps.columns:
            times = self.laps[["LapNumber", time_col]].dropna().sort_values("LapNumber")
            if len(times) > 3:
                times["Delta"] = times[time_col].diff()
                cliff_laps = times[times["Delta"] > 1.0]
                for _, row in cliff_laps.head(2).iterrows():
                    moments.append({
                        "lap": int(row["LapNumber"]),
                        "type": "pace_drop",
                        "description": (
                            f"Pace dropped {row['Delta']:.2f}s on "
                            f"lap {int(row['LapNumber'])} (potential tyre cliff)"
                        ),
                        "actual_action": "Stayed out on degrading tyres",
                    })

        # Deduplicate by lap (keep first of each type)
        seen_laps = set()
        unique = []
        for m in moments:
            if m["lap"] not in seen_laps:
                seen_laps.add(m["lap"])
                unique.append(m)

        self.critical_moments = sorted(unique, key=lambda x: x["lap"])[:5]
        logger.info(
            "Detected %d critical moments for %s",
            len(self.critical_moments), self.driver,
        )
        return self.critical_moments

    # ── Counterfactual Simulation ────────────────────────────────────────

    def run_counterfactual(self) -> pd.DataFrame:
        """
        Run counterfactual simulations for each critical moment.

        For each moment, evaluate 2–3 alternative actions and compare
        the projected race outcome against what actually happened.

        Returns
        -------
        pd.DataFrame
            Columns: ``ScenarioName``, ``CriticalLap``, ``Type``,
            ``ActualAction``, ``AlternativeAction``, ``TimeDelta``,
            ``Verdict``.
        """
        if not self.critical_moments:
            self.detect_critical_moments()

        results = []

        for moment in self.critical_moments:
            alternatives = self._generate_alternatives(moment)
            for alt in alternatives:
                delta = self._simulate_alternative(moment, alt)
                verdict = "BETTER" if delta < -0.5 else ("WORSE" if delta > 0.5 else "NEUTRAL")
                results.append({
                    "ScenarioName": alt["name"],
                    "CriticalLap": moment["lap"],
                    "Type": moment["type"],
                    "ActualAction": moment["actual_action"],
                    "AlternativeAction": alt["description"],
                    "TimeDelta": round(delta, 3),
                    "Verdict": verdict,
                })

        self.results = results
        df = pd.DataFrame(results)
        if not df.empty:
            df = df.sort_values("TimeDelta")

        logger.info(
            "Counterfactual analysis complete: %d scenarios evaluated for %s",
            len(results), self.driver,
        )
        return df

    # ── Alternative Generation ───────────────────────────────────────────

    def _generate_alternatives(self, moment: Dict) -> List[Dict]:
        """Generate 2–3 alternative actions for a critical moment."""
        alternatives = []
        lap = moment["lap"]

        if moment["type"] == "pit_stop":
            # Alternative 1: Pit 2 laps earlier
            if lap > 3:
                alternatives.append({
                    "name": f"Early stop (lap {lap - 2})",
                    "description": f"Pit at lap {lap - 2} instead of {lap}",
                    "pit_lap": lap - 2,
                    "offset": -2,
                })
            # Alternative 2: Pit 3 laps later
            if lap + 3 < self.total_laps:
                alternatives.append({
                    "name": f"Late stop (lap {lap + 3})",
                    "description": f"Pit at lap {lap + 3} instead of {lap}",
                    "pit_lap": lap + 3,
                    "offset": 3,
                })
            # Alternative 3: Different compound
            alternatives.append({
                "name": f"Different compound at lap {lap}",
                "description": f"Switch to HARD instead at lap {lap}",
                "pit_lap": lap,
                "offset": 0,
                "compound": "HARD",
            })

        elif moment["type"] == "position_change":
            # Could have defended/attacked differently
            alternatives.append({
                "name": f"Aggressive defence at lap {lap}",
                "description": "Push harder to defend/attack position",
                "pit_lap": None,
                "offset": 0,
                "pace_delta": -0.3,
            })

        elif moment["type"] == "pace_drop":
            # Should have pitted before the cliff
            if lap > 3:
                alternatives.append({
                    "name": f"Pre-cliff stop (lap {lap - 2})",
                    "description": f"Pit at {lap - 2} before tyre cliff",
                    "pit_lap": lap - 2,
                    "offset": -2,
                })
                alternatives.append({
                    "name": f"Pre-cliff stop (lap {lap - 1})",
                    "description": f"Pit at {lap - 1} before tyre cliff",
                    "pit_lap": lap - 1,
                    "offset": -1,
                })

        return alternatives

    # ── Alternative Simulation ───────────────────────────────────────────

    def _simulate_alternative(self, moment: Dict, alternative: Dict) -> float:
        """
        Estimate the time delta of an alternative action.

        Returns
        -------
        float
            Negative = alternative is FASTER (better for Ferrari).
            Positive = alternative is SLOWER.
        """
        if alternative.get("pace_delta") is not None:
            # Simple pace-based scenario
            remaining_laps = self.total_laps - moment["lap"]
            return alternative["pace_delta"] * remaining_laps * 0.3

        # Pit-based scenario
        offset = alternative.get("offset", 0)
        actual_lap = moment["lap"]
        alt_lap = actual_lap + offset

        if alt_lap < 1 or alt_lap >= self.total_laps:
            return 0.0

        # Estimate time difference from stint length changes
        # Earlier pit → shorter first stint + longer second stint
        compound = alternative.get("compound", "MEDIUM")

        # Time on degrading tyres for the offset laps
        time_col = "LapTimeCorrected" if "LapTimeCorrected" in self.laps.columns else "LapTime"
        relevant = self.laps[
            (self.laps["LapNumber"] >= min(actual_lap, alt_lap)) &
            (self.laps["LapNumber"] <= max(actual_lap, alt_lap))
        ]

        if not relevant.empty and time_col in relevant.columns:
            avg_old_pace = relevant[time_col].mean()
        else:
            avg_old_pace = self.tire_model.predict_lap_time("MEDIUM", 15, 0.5)

        # Predict pace on fresh tyres
        fresh_pace = self.tire_model.predict_lap_time(compound, 1, 0.5)

        # Delta = (fresh tyre advantage per lap) * offset laps - any extra pit loss
        laps_affected = abs(offset)
        tyre_advantage = (avg_old_pace - fresh_pace) * laps_affected

        # If pitting earlier, we gain tyre advantage but the total
        # number of pit stops doesn't change
        if offset < 0:
            delta = -tyre_advantage * 0.6  # discounted
        else:
            delta = tyre_advantage * 0.4   # overcut partial benefit

        return delta


def create_scenario_summary(results_df: pd.DataFrame) -> str:
    """
    Create a human-readable summary of the counterfactual analysis.

    Parameters
    ----------
    results_df : pd.DataFrame
        Output from ``ScenarioSimulator.run_counterfactual()``.

    Returns
    -------
    str
        Formatted summary text.
    """
    if results_df.empty:
        return "No scenarios to analyse."

    lines = ["═" * 60, "FERRARI COUNTERFACTUAL ANALYSIS", "═" * 60, ""]

    better = results_df[results_df["Verdict"] == "BETTER"]
    worse = results_df[results_df["Verdict"] == "WORSE"]

    lines.append(f"Total scenarios evaluated: {len(results_df)}")
    lines.append(f"  Better alternatives:  {len(better)}")
    lines.append(f"  Worse alternatives:   {len(worse)}")
    lines.append("")

    if not better.empty:
        best = better.iloc[0]
        lines.append("★ BEST ALTERNATIVE:")
        lines.append(f"  {best['ScenarioName']}")
        lines.append(f"  Action: {best['AlternativeAction']}")
        lines.append(f"  Time saved: {abs(best['TimeDelta']):.3f}s")
        lines.append("")

    lines.append("─" * 60)
    for _, row in results_df.iterrows():
        emoji = "✅" if row["Verdict"] == "BETTER" else "❌" if row["Verdict"] == "WORSE" else "➖"
        lines.append(
            f"{emoji} {row['ScenarioName']:40s}  Δ{row['TimeDelta']:+.3f}s  "
            f"[{row['Verdict']}]"
        )

    lines.append("═" * 60)
    return "\n".join(lines)
