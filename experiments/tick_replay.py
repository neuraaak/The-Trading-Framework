# ///////////////////////////////////////////////////////////////
# EXPERIMENTS/TICK_REPLAY
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Archived walk-forward campaigns replayed on tick-derived daily bars, against R1 to R4."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

# Experiments of this folder
import mean_reversion as mr_campaign
import walk_forward as ma_campaign

# Local
from trading_framework.application.walk_forward import walk_forward
from trading_framework.infrastructure.data.ev import EvExport
from trading_framework.infrastructure.data.jforex import JForexTicks, lock_of
from trading_framework.infrastructure.data.spliced import SplicedSource
from trading_framework.infrastructure.data.touhid import TouhidExport
from trading_framework.infrastructure.execution.simulated import SimulatedBroker

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

TICKS_FROM = date(2020, 1, 1)  # the store starts on 30 December 2019
R3_POINTS = Decimal("0.05")
REFERENCES = ("strategy", "one_ounce", "equal_exposure")


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def campaigns(source):
    """Fold summaries, criteria and verdict of both campaigns, and their journals."""
    ma = {
        name: ma_campaign.scenario(source, SimulatedBroker(c))
        for name, c in ma_campaign.SCENARIOS.items()
    }
    mr = {
        name: mr_campaign.scenario(source, SimulatedBroker(c))
        for name, c in mr_campaign.SCENARIOS.items()
    }
    ma_c = {name: ma_campaign.criteria(folds) for name, folds in ma.items()}
    mr_c = {name: mr_campaign.with_s8(folds) for name, folds in mr.items()}
    journals = {
        "moving_average": {
            name: walk_forward(
                source,
                ma_campaign.FOLDS,
                lambda _: ma_campaign.MA20,
                SimulatedBroker(c),
            )
            for name, c in ma_campaign.SCENARIOS.items()
        },
        "mean_reversion": {
            name: walk_forward(
                source, mr_campaign.FOLDS, mr_campaign.SELECT, SimulatedBroker(c)
            )
            for name, c in mr_campaign.SCENARIOS.items()
        },
    }
    return {
        "moving_average": {
            "folds": ma,
            "verdict": ma_campaign.verdict(ma_c["main"], ma_c["stress"]),
        },
        "mean_reversion": {
            "folds": mr,
            "verdict": mr_campaign.verdict(mr_c["main"], mr_c["stress"]),
        },
    }, journals


def sessions(result):
    return [line["date"] for line in result["journal"]]


def trades(result):
    return [
        (line["date"], line["order"]["action"], line["target"])
        for line in result["journal"]
        if line["order"]["action"] in {"buy", "sell"}
    ]


def compare(candles, ticks, candle_journals, tick_journals):
    """R1 to R4, with the divergent folds of each criterion."""
    r1, r2, r3 = [], [], []
    for strategy, scenarios in candle_journals.items():
        for scenario, folds in scenarios.items():
            pairs = zip(folds, tick_journals[strategy][scenario], strict=True)
            for year, (a, b) in enumerate(
                pairs, start=ma_campaign.FOLDS[0].test_start.year
            ):
                where = {"strategy": strategy, "scenario": scenario, "year": year}
                if sessions(a) != sessions(b):
                    r1.append(where)
                if trades(a) != trades(b):
                    r2.append(where | {"candles": trades(a), "ticks": trades(b)})
    gaps = []
    for strategy, campaign in candles.items():
        for scenario, folds in campaign["folds"].items():
            for a, b in zip(folds, ticks[strategy]["folds"][scenario], strict=True):
                where = {"strategy": strategy, "scenario": scenario, "year": a["year"]}
                if a.get("selected") != b.get("selected"):
                    r2.append(
                        where | {"candles": a["selected"], "ticks": b["selected"]}
                    )
                for ref in REFERENCES:
                    gap = b[ref]["return_pct"] - a[ref]["return_pct"]
                    gaps.append(abs(gap))
                    if abs(gap) > R3_POINTS:
                        r3.append(where | {"reference": ref, "gap_points": gap})
    verdicts = {name: campaign["verdict"] for name, campaign in ticks.items()}
    r4 = verdicts == {"moving_average": "fail", "mean_reversion": "pass"}
    return {
        "R1_same_sessions": {"met": not r1, "divergent": r1},
        "R2_same_decisions": {"met": not r2, "divergent": r2},
        "R3_returns_within_points": {
            "threshold": R3_POINTS,
            "max_abs_gap_points": max(gaps),
            "met": not r3,
            "divergent": r3,
        },
        "R4_verdicts_unchanged": {"met": r4, "tick_verdicts": verdicts},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="local data folder (.tmp/dukascopy)")
    parser.add_argument("store", type=Path, help="tick store (<data home>/XAUUSD)")
    args = parser.parse_args()
    ev = EvExport(args.folder)
    candle_source = SplicedSource(ev, TouhidExport(args.folder), ma_campaign.SWITCH)
    tick_source = SplicedSource(
        ev, JForexTicks(args.store, lock_of(args.store)), TICKS_FROM
    )
    candles, candle_journals = campaigns(candle_source)
    ticks, tick_journals = campaigns(tick_source)
    checks = compare(candles, ticks, candle_journals, tick_journals)
    report = {
        "ticks_from": TICKS_FROM,
        "candles": candles,
        "ticks": ticks,
        "criteria": checks,
        "verdict": "pass" if all(c["met"] for c in checks.values()) else "fail",
    }
    print(json.dumps(report, default=str, indent=2))


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
