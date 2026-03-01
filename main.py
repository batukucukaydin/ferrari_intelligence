"""
Ferrari Race Intelligence Platform — Main Entry Point
=====================================================

CLI entry that:
1. Loads the 2023 Bahrain GP data via FastF1.
2. Runs the strategy optimization engine.
3. Performs counterfactual scenario analysis.
4. Launches the interactive Dash dashboard.

Usage
-----
    python main.py              # Full pipeline + dashboard
    python main.py --no-dash    # Analysis only, skip dashboard
    python main.py --dash-only  # Skip analysis, launch dashboard

"""

from __future__ import annotations

import argparse
import logging
import sys

from utils.helpers import setup_logging

logger = logging.getLogger(__name__)


def run_analysis(year: int, race: str, drivers: list[str]) -> None:
    """
    Execute the complete strategy analysis pipeline.

    Parameters
    ----------
    year : int
        Season year.
    race : str
        Grand Prix name.
    drivers : list[str]
        Driver codes to analyse.
    """
    from data.loader import get_race_session, get_laps_data
    from data.preprocessor import preprocess_laps, compute_compound_pace
    from strategy.tire_model import TireModel
    from strategy.pit_optimizer import RaceStrategyOptimizer
    from strategy.scenario_simulator import ScenarioSimulator, create_scenario_summary

    print("\n" + "═" * 60)
    print("  🏎️  FERRARI RACE INTELLIGENCE PLATFORM")
    print("═" * 60)
    print(f"  Season:  {year}")
    print(f"  Race:    {race}")
    print(f"  Drivers: {', '.join(drivers)}")
    print("═" * 60 + "\n")

    # ── Step 1: Load Data ────────────────────────────────────────────
    logger.info("Step 1 / 4 — Loading race data …")
    session = get_race_session(year, race)
    total_laps = int(session.laps["LapNumber"].max())
    print(f"✅ Session loaded — {total_laps} laps\n")

    all_clean = {}
    for drv in drivers:
        raw = get_laps_data(session, drv)
        if raw.empty:
            print(f"⚠️  No data for {drv}")
            continue
        clean = preprocess_laps(raw, total_laps)
        clean["Driver"] = drv
        all_clean[drv] = clean
        pace = compute_compound_pace(clean)
        print(f"📊 {drv} — {len(clean)} clean laps")
        print(pace.to_string(index=False))
        print()

    if not all_clean:
        print("❌ No usable lap data. Exiting.")
        return

    # ── Step 2: Fit Tire Model ───────────────────────────────────────
    logger.info("Step 2 / 4 — Fitting tyre degradation model …")
    import pandas as pd
    combined = pd.concat(all_clean.values(), ignore_index=True)

    tire_model = TireModel()
    tire_model.fit(combined)
    summary = tire_model.comparison_summary()
    print("🔧 Tyre Degradation Model")
    print(summary.to_string(index=False))
    print()

    # ── Step 3: Optimize Strategy ────────────────────────────────────
    logger.info("Step 3 / 4 — Running pit stop optimizer …")
    first_driver = drivers[0]
    first_clean = all_clean[first_driver]
    start_compound = first_clean.iloc[0]["Compound"] if "Compound" in first_clean.columns else "SOFT"

    optimizer = RaceStrategyOptimizer(
        total_laps=total_laps,
        tire_model=tire_model,
        start_compound=start_compound,
    )
    results = optimizer.optimize(max_stops=3, top_n=5)
    print("🏁 Top 5 Strategies")
    print(results.to_string(index=False))
    print()

    # Undercut / overcut
    uc_oc = optimizer.simulate_undercut_overcut(base_pit_lap=total_laps // 3)
    if not uc_oc.empty:
        print("⚔️  Undercut / Overcut Analysis")
        print(uc_oc.to_string(index=False))
        print()

    # ── Step 4: Counterfactual Simulation ────────────────────────────
    logger.info("Step 4 / 4 — Running counterfactual analysis …")
    simulator = ScenarioSimulator(
        laps_data=first_clean,
        all_laps=combined,
        tire_model=tire_model,
        driver=first_driver,
        total_laps=total_laps,
    )
    cf_results = simulator.run_counterfactual()
    print(create_scenario_summary(cf_results))
    print()

    print("═" * 60)
    print("  ✅  ANALYSIS COMPLETE")
    print("═" * 60 + "\n")


def run_dashboard() -> None:
    """Launch the interactive Dash dashboard."""
    print("\n🌐 Starting Ferrari Race Intelligence Dashboard …")
    print("   Open: http://127.0.0.1:8050\n")
    from dashboard.app import run_dashboard as _run
    _run()


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Ferrari Race Intelligence Platform",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--year", type=int, default=2023, help="Season year")
    parser.add_argument("--race", type=str, default="Bahrain", help="Grand Prix name")
    parser.add_argument(
        "--drivers", nargs="+", default=["LEC", "SAI"],
        help="Driver codes (e.g. LEC SAI)",
    )
    parser.add_argument("--no-dash", action="store_true", help="Skip dashboard launch")
    parser.add_argument("--dash-only", action="store_true", help="Skip analysis, launch dashboard only")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")

    args = parser.parse_args()
    setup_logging(logging.DEBUG if args.debug else logging.INFO)

    if args.dash_only:
        run_dashboard()
        return

    try:
        run_analysis(args.year, args.race, args.drivers)
    except Exception as e:
        logger.error("Analysis failed: %s", e)
        print(f"\n❌ Analysis failed: {e}")
        print("   You can still launch the dashboard with: python main.py --dash-only\n")

    if not args.no_dash:
        run_dashboard()


if __name__ == "__main__":
    main()
