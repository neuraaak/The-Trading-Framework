# ///////////////////////////////////////////////////////////////
# EXPERIMENTS/WALK_FORWARD
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Walk-forward of the 20 moving average, 2020 to 2025, against pre-registered thresholds."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import hashlib
import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from statistics import median

# Local
from trading_framework.application.backtest import CAPITAL
from trading_framework.application.walk_forward import walk_forward, yearly_folds
from trading_framework.domain.metrics import (
    exposure,
    financing,
    risk_adjusted,
    trade_statistics,
)
from trading_framework.domain.strategies import BuyAndHold, MovingAverage
from trading_framework.infrastructure.data.ev import EvExport
from trading_framework.infrastructure.data.spliced import SplicedSource
from trading_framework.infrastructure.data.touhid import TouhidExport
from trading_framework.infrastructure.execution.simulated import (
    CostModel,
    SimulatedBroker,
)

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

SWITCH = date(2024, 1, 1)
FOLDS = yearly_folds(2020, 2025)
SCENARIOS = {
    "main": CostModel(annual_financing=Decimal("0.05")),
    "stress": CostModel(spread=Decimal("0.60"), annual_financing=Decimal("0.075")),
}
MA20 = MovingAverage(20)


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def summary(result):
    journal = result["journal"]
    keys = ("return_pct", "max_drawdown_pct", "round_trips", "costs_usd")
    return {
        **{key: result[key] for key in keys},
        **exposure(journal),
        "financing_usd": financing(journal),
        # Each fold is one calendar year: its sessions are the yearly count.
        **risk_adjusted(journal, CAPITAL, len(journal)),
        **trade_statistics(journal, CAPITAL),
    }


def scenario(source, costs):
    broker = SimulatedBroker(costs)
    strategy = walk_forward(source, FOLDS, lambda _: MA20, broker)
    ounce = walk_forward(source, FOLDS, lambda _: BuyAndHold(1), broker)
    folds = []
    for fold, ma, one in zip(FOLDS, strategy, ounce, strict=True):
        q = exposure(ma["journal"])["mean_exposure"]
        [equal] = walk_forward(source, [fold], lambda _, q=q: BuyAndHold(q), broker)
        folds.append(
            {
                "year": fold.test_start.year,
                "strategy": summary(ma),
                "one_ounce": summary(one),
                "equal_exposure": summary(equal),
                "gap_equal_points": ma["return_pct"] - equal["return_pct"],
            }
        )
    return folds


def criteria(folds):
    n = len(folds)
    returns = [f["strategy"]["return_pct"] for f in folds]
    gaps = [f["gap_equal_points"] for f in folds]
    return {
        "S1_mean_return_pct": sum(returns) / n,
        "S2_folds_ahead": sum(gap > 0 for gap in gaps),
        "S3_mean_gap_points": sum(gaps) / n,
        "S4_drawdown_within_one_ounce": all(
            f["strategy"]["max_drawdown_pct"] <= f["one_ounce"]["max_drawdown_pct"]
            for f in folds
        ),
        "S5_worst_return_pct": min(returns),
        "S7_round_trips": sum(f["strategy"]["round_trips"] for f in folds),
    }


def verdict(main, stress):
    def s1_s3(c):
        return (
            c["S1_mean_return_pct"] > 0
            and c["S2_folds_ahead"] >= 4
            and c["S3_mean_gap_points"] >= 1
        )

    if main["S7_round_trips"] < 12:
        return "inconclusive"
    passed = (
        s1_s3(main)
        and main["S4_drawdown_within_one_ounce"]
        and main["S5_worst_return_pct"] >= -10
        and s1_s3(stress)
    )
    return "pass" if passed else "fail"


def seam(ev, touhid):
    """Opening gap at the switch, against the gaps of the EV years."""
    bars = ev.bars(date(2019, 1, 1), date(2023, 12, 31))
    gaps = [abs(b.open - a.close) for a, b in zip(bars, bars[1:], strict=False)]
    first = touhid.bars(SWITCH, date(2024, 1, 10))[0]
    return {
        "last_ev_close": bars[-1],
        "first_touhid_bar": first,
        "gap_usd": first.open - bars[-1].close,
        "ev_median_abs_gap_usd": median(gaps),
        "ev_max_abs_gap_usd": max(gaps),
    }


def check_c1(source, archive):
    """2025 fold without financing against the archived 2025 validation."""
    [fold] = walk_forward(source, FOLDS[-1:], lambda _: MA20, SimulatedBroker())
    expected = json.loads(archive.read_text(encoding="utf-8"))["strategy"]
    produced = json.loads(json.dumps(fold, default=str))
    produced.pop("fold")
    # The archive logs the moving average with each decision; compare without it.
    for line in expected["journal"]:
        line.pop("moving_average_20", None)
    return produced == expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="local data folder (.tmp/dukascopy)")
    parser.add_argument("archive_2025", type=Path, help="continuous-backtest-2025.json")
    args = parser.parse_args()
    ev, touhid = EvExport(args.folder), TouhidExport(args.folder)
    source = SplicedSource(ev, touhid, SWITCH)
    main_folds = scenario(source, SCENARIOS["main"])
    stress_folds = scenario(source, SCENARIOS["stress"])
    main_c, stress_c = criteria(main_folds), criteria(stress_folds)
    files = sorted(args.folder.glob("*"))
    report = {
        "sources_sha256": {
            f.name: hashlib.sha256(f.read_bytes()).hexdigest()
            for f in files
            if f.suffix in {".csv", ".gz"}
        },
        "seam": seam(ev, touhid),
        "C1_reproduces_2025_archive": check_c1(source, args.archive_2025),
        "scenarios": {
            name: {"costs": vars(costs), "folds": folds, "criteria": c}
            for name, costs, folds, c in (
                ("main", SCENARIOS["main"], main_folds, main_c),
                ("stress", SCENARIOS["stress"], stress_folds, stress_c),
            )
        },
        "verdict": verdict(main_c, stress_c),
    }
    print(json.dumps(report, default=str, indent=2))


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
