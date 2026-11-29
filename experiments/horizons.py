# ///////////////////////////////////////////////////////////////
# EXPERIMENTS/HORIZONS
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Cost ratio and coverage of four horizons, from the M1 bars of the tick store."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import json
from datetime import date, time, timedelta
from pathlib import Path

# Third-party
import polars as pl

# Local
from trading_framework.infrastructure.data.jforex import JForexTicks, lock_of
from trading_framework.infrastructure.execution.simulated import SLIPPAGE

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

START, END = date(2020, 1, 1), date(2025, 12, 31)
CARRY = 0.0692
# Candidate, bar length, carried overnight; shortest last, for rule 2.
HORIZONS = [("D1", "1d", True), ("H4", "4h", False), ("H1", "1h", False)]
HORIZONS += [("M15", "15m", False)]
MAX_COST_RATIO = 0.10
MIN_COVERAGE = 0.98
SESSION_GAP = timedelta(minutes=30)
EDGE_FROM, EDGE_TO = time(20, 30), time(23, 0)


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def with_sessions(minutes):
    """M1 bars with the first and last minute of their session (daily break, weekend)."""
    gap = pl.col("time").diff()
    absent = (pl.col("time").shift(1) + timedelta(minutes=1)).dt.time()
    edge = (gap > SESSION_GAP) & absent.is_between(EDGE_FROM, EDGE_TO, closed="left")
    return (
        minutes.sort("time")
        .with_columns(session=edge.fill_null(True).cum_sum())
        .with_columns(
            session_first=pl.col("time").min().over("session"),
            session_last=pl.col("time").max().over("session"),
        )
    )


def horizon_bars(minutes, every):
    """Bars of the horizon at mid price, with their opening spread and true range."""
    bars = minutes.group_by_dynamic(
        "time", every=every, closed="left", label="left", include_boundaries=True
    ).agg(
        open=pl.col("open").first().cast(pl.Float64),
        high=pl.col("high").max().cast(pl.Float64),
        low=pl.col("low").min().cast(pl.Float64),
        close=pl.col("close").last().cast(pl.Float64),
        opening_spread=pl.col("spread").first(),
        minutes=pl.len(),
        sessions=pl.col("session").n_unique(),
        session_first=pl.col("session_first").first(),
        session_last=pl.col("session_last").first(),
    )
    previous = pl.col("close").shift(1)
    full = (pl.col("_upper_boundary") - pl.col("_lower_boundary")).dt.total_minutes()
    inside = (
        (pl.col("sessions") == 1)
        & (pl.col("session_first") <= pl.col("_lower_boundary"))
        & (pl.col("session_last") >= pl.col("_upper_boundary") - timedelta(minutes=1))
    )
    return bars.with_columns(
        year=pl.col("time").dt.year(),
        true_range=pl.max_horizontal(
            pl.col("high") - pl.col("low"),
            (pl.col("high") - previous).abs(),
            (pl.col("low") - previous).abs(),
        ),
        inside=inside,
        half_full=pl.col("minutes") >= full / 2,
    )


def yearly(bars, carried):
    """Measures and criteria of one horizon, per year."""
    report = {}
    for year, group in sorted(bars.group_by("year"), key=lambda g: g[0]):
        spread = group["opening_spread"].median()
        carry = CARRY / 365 * group["close"].median() if carried else 0.0
        cost = spread + 2 * float(SLIPPAGE) + carry
        move = group["true_range"].median()
        inside = group.filter(pl.col("inside"))
        coverage = inside["half_full"].mean() if inside.height else None
        report[year[0]] = {
            "bars": group.height,
            "opening_spread": round(spread, 4),
            "carry": round(carry, 4),
            "round_trip_cost": round(cost, 4),
            "typical_move": round(move, 4),
            "cost_ratio": round(cost / move, 4),
            "bars_inside": inside.height,
            "coverage": None if coverage is None else round(coverage, 4),
            "K1": cost / move <= MAX_COST_RATIO,
            "K2": None if coverage is None else coverage >= MIN_COVERAGE,
        }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("store", type=Path, help="tick store (<data home>/XAUUSD)")
    args = parser.parse_args()
    minutes = with_sessions(
        JForexTicks(args.store, lock_of(args.store)).minutes(START, END)
    )
    horizons = {}
    for name, every, carried in HORIZONS:
        years = yearly(horizon_bars(minutes, every), carried)
        # Rule 1 keeps D1 whatever its criteria: they are reported, not applied.
        met = all(y["K1"] and y["K2"] for y in years.values())
        horizons[name] = {"years": years, "retained": True if carried else met}
    intraday = [name for name, _, carried in HORIZONS if not carried]
    passed = [name for name in intraday if horizons[name]["retained"]]
    report = {
        "period": [START, END],
        "slippage_usd": SLIPPAGE,
        "carry": CARRY,
        "thresholds": {"max_cost_ratio": MAX_COST_RATIO, "min_coverage": MIN_COVERAGE},
        "horizons": horizons,
        "decision": {
            "reference": "D1",
            "day_trading": passed[-1] if passed else None,
            "rule": 2 if passed else 3,
        },
    }
    print(json.dumps(report, default=str, indent=2))


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
