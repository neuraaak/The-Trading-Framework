# ///////////////////////////////////////////////////////////////
# EXPERIMENTS/INTRADAY_REPLAY
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Acceptance checks R2 to R5 and R7 of the four-hour replay, over 2020-2025."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import json
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

# Third-party
import polars as pl

# Local
from trading_framework.application.backtest import replay
from trading_framework.domain.metrics import financing, session_closes
from trading_framework.domain.risk import RiskManager
from trading_framework.domain.strategies import BuyAndHold
from trading_framework.infrastructure.data.jforex import (
    JForexTicks,
    intraday_bars,
    lock_of,
)
from trading_framework.infrastructure.execution.simulated import (
    CostModel,
    SimulatedBroker,
)

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

START, END = date(2020, 1, 1), date(2025, 12, 31)
# The first evaluated day; the bars before it are the history the replay needs.
EVALUATED = date(2020, 1, 2)
COSTS = CostModel(annual_financing=Decimal("0.0692"))
CARRY_TOLERANCE = Decimal("0.01")
OHLC = ("open", "high", "low", "close")


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def bars_check(minutes, archived):
    """R2: the cut bars merged per window give back the whole four-hour windows."""
    cut = intraday_bars(minutes, "4h")
    merged = (
        cut.sort("first")
        .group_by("time", maintain_order=True)
        .agg(
            pl.col("open").first(),
            pl.col("high").max(),
            pl.col("low").min(),
            pl.col("close").last(),
        )
        .sort("time")
    )
    whole = (
        minutes.sort("time")
        .group_by_dynamic("time", every="4h", label="left")
        .agg(
            pl.col("open").first(),
            pl.col("high").max(),
            pl.col("low").min(),
            pl.col("close").last(),
        )
    )
    counts = {
        str(year): n
        for year, n in merged.group_by(pl.col("time").dt.year())
        .len()
        .sort("time")
        .iter_rows()
    }
    archived_counts = {
        y: v["bars"] for y, v in archived["horizons"]["H4"]["years"].items()
    }
    return {
        "cut_bars": cut.height,
        "windows": merged.height,
        "windows_per_year": counts,
        "same_counts_as_horizons": counts == archived_counts,
        "same_bars_as_whole_windows": merged.select("time", *OHLC).equals(
            whole.select("time", *OHLC)
        ),
    }


def nights(bars, start):
    """Carry nights the replay charges from `bars[start]` to the end."""
    return sum(
        (bars[i + 1].day - bars[i].day).days
        for i in range(start, len(bars) - 1)
        if bars[i].last_of_session
    )


def first_index(bars, intraday):
    if intraday:
        midnight = datetime(EVALUATED.year, EVALUATED.month, EVALUATED.day, tzinfo=UTC)
        return next(i for i, bar in enumerate(bars) if bar.time >= midnight)
    return next(i for i, bar in enumerate(bars) if bar.day >= EVALUATED)


def buy_and_hold(bars, spreads, intraday, risk=RiskManager()):
    start = first_index(bars, intraday)
    broker = SimulatedBroker(COSTS, spreads)
    result = replay(bars, start, BuyAndHold(1), broker, risk=risk)
    journal = result["journal"]
    return start, journal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("store", type=Path, help="tick store (<data home>/XAUUSD)")
    parser.add_argument("horizons", type=Path, help="archive of the horizons decision")
    args = parser.parse_args()
    ticks = JForexTicks(args.store, lock_of(args.store))
    archived = json.loads(args.horizons.read_text(encoding="utf-8"))

    daily, daily_spreads = ticks.bars(START, END), ticks.spreads(START, END)
    h4, h4_spreads = ticks.four_hour(START, END)
    d_start, d_journal = buy_and_hold(daily, daily_spreads, False)
    h_start, h_journal = buy_and_hold(h4, h4_spreads, True)
    entry = (d_journal[0]["order"]["price"], h_journal[0]["order"]["price"])
    exit_ = (
        d_journal[-1]["liquidation"]["price"],
        h_journal[-1]["liquidation"]["price"],
    )
    carry = (financing(d_journal), financing(h_journal))
    gap = abs(carry[1] / carry[0] - 1)

    flat = RiskManager(flat_overnight=True)
    _, f_journal = buy_and_hold(h4, h4_spreads, True, flat)
    _, again = buy_and_hold(h4, h4_spreads, True, flat)

    report = {
        "period": [EVALUATED, END],
        "costs": vars(COSTS),
        "R2_bars": bars_check(ticks.minutes(START, END), archived),
        "R3_buy_and_hold": {
            "first_open": [daily[d_start].open, h4[h_start].open],
            "last_close": [daily[-1].close, h4[-1].close],
            "entry_fill": entry,
            "exit_fill": exit_,
            "met": entry[0] == entry[1] and exit_[0] == exit_[1],
        },
        "R4_carry": {
            "nights": [nights(daily, d_start), nights(h4, h_start)],
            "carry_usd": [round(c, 2) for c in carry],
            "relative_gap": round(gap, 5),
            "met": nights(daily, d_start) == nights(h4, h_start)
            and gap <= CARRY_TOLERANCE,
        },
        "R5_flat_overnight": {
            "session_closes": len(session_closes(f_journal)),
            "held_at_a_session_close": sum(
                line["position"] != 0 for line in session_closes(f_journal)
            ),
            "carry_usd": financing(f_journal),
            "met": all(line["position"] == 0 for line in session_closes(f_journal))
            and financing(f_journal) == 0,
        },
        "R7_determinism": {"met": f_journal == again},
    }
    report["R2_bars"]["met"] = (
        report["R2_bars"]["same_counts_as_horizons"]
        and report["R2_bars"]["same_bars_as_whole_windows"]
    )
    print(json.dumps(report, default=str, indent=2))


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
