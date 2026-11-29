# ///////////////////////////////////////////////////////////////
# EXPERIMENTS/INSTRUMENT_DECISION
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Instrument decision: yearly costs of five archived profiles at each candidate's conditions."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import json
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path

# Third-party
import polars as pl

# Experiments of this folder
from hmm_regimes import EXPANDING
from measured_spread import MEASURED_TO
from tick_replay import TICKS_FROM
from walk_forward import FOLDS

# Local
from trading_framework.application.backtest import CAPITAL
from trading_framework.application.campaign import summary
from trading_framework.application.models import model_selector
from trading_framework.application.walk_forward import walk_forward
from trading_framework.domain.market import Bar
from trading_framework.domain.orders import Fill, Order, Timing
from trading_framework.domain.regimes import calm_regime
from trading_framework.domain.strategies import BuyAndHold, MeanReversion, MovingAverage
from trading_framework.infrastructure.data.ev import EvExport
from trading_framework.infrastructure.data.jforex import JForexTicks, lock_of
from trading_framework.infrastructure.data.spliced import SplicedSource
from trading_framework.infrastructure.execution.simulated import SLIPPAGE, SPREAD
from trading_framework.infrastructure.models.gradient_boosting import (
    LightGbmClassifier,
)

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

CONDITIONS = Path(__file__).with_name("instrument_conditions.toml")
LIGHTGBM_SEED = 20261128  # the seed of the archived LightGBM experiment
TIE_USD = Decimal(20)  # two candidates this close: the simpler one wins
SIMPLICITY = ["C1", "C2", "C3"]


# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////


@dataclass(frozen=True)
class ConditionsBroker:
    """Fills at mid price plus a broker's documented costs for one ounce.

    shortcut: the commission minimum is charged per ounce, exact for the
    one-ounce orders of the profiles; per order when sizes vary.
    """

    spread: Decimal | None  # None: the measured tick spread
    spread_share: Decimal
    commission_share: Decimal
    commission_min: Decimal
    financing: Decimal
    measured: Mapping[date, tuple[Decimal, Decimal]]
    # Exchange open and close mid of each session, when the instrument trades on one.
    hours: Mapping[date, tuple[Decimal, Decimal]] = field(default_factory=dict)

    def quote(self, order: Order, bar: Bar) -> Fill:
        at_open = order.timing is Timing.OPEN
        mid = bar.open if at_open else bar.close
        if bar.day in self.hours:
            mid = self.hours[bar.day][0 if at_open else 1]
        spread = self.spread
        if spread is None:
            measured = self.measured.get(bar.day)
            spread = SPREAD if measured is None else measured[0 if at_open else 1]
        commission = max(self.commission_share * mid, self.commission_min)
        cost = (spread + self.spread_share * mid) / 2 + SLIPPAGE + commission
        return Fill(mid + cost if order.quantity > 0 else mid - cost, cost)

    def carry(self, position, bar, next_day):
        nights = (next_day - bar.day).days
        return position * bar.close * self.financing * nights / 365


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def exchange_hours(ticks, zone, opens, closes):
    """Mid of the first minute from `opens` and of the last before `closes`, local time.

    shortcut: every tick session counts, exchange holidays included.
    """
    local = pl.col("time").dt.convert_time_zone(zone)
    clock = local.dt.strftime("%H:%M")
    minutes = (
        ticks.minutes(TICKS_FROM, MEASURED_TO)
        .filter((clock >= opens) & (clock < closes))
        .group_by(day=local.dt.date(), maintain_order=True)
        .agg(first=pl.col("open").first(), last=pl.col("close").last())
    )
    return {day: (first, last) for day, first, last in minutes.iter_rows()}


def cached(select):
    """The selector fitted once per training window, whatever the broker."""
    fitted = {}

    def once(training):
        key = (training[0].day, training[-1].day)
        if key not in fitted:
            fitted[key] = select(training)
        return fitted[key]

    return once


def profiles(reference):
    """The five archived profiles: folds and selector of each."""
    archived = reference["measured"]["mean_reversion"]["folds"]["main"]
    chosen = {
        row["year"]: MeanReversion(
            row["selected"]["window"], Decimal(row["selected"]["entry"])
        )
        for row in archived
    }
    return {
        "buy_and_hold": (FOLDS, lambda _: BuyAndHold(1)),
        "moving_average": (FOLDS, lambda _: MovingAverage(20)),
        "mean_reversion": (FOLDS, lambda t: chosen[t[-1].day.year + 1]),
        "lightgbm": (
            EXPANDING,
            cached(model_selector(LightGbmClassifier(seed=LIGHTGBM_SEED))),
        ),
        "calm_regime": (EXPANDING, cached(calm_regime)),
    }


def broker(terms, reference_rate, measured, ticks):
    rate = Decimal(terms["markup"])
    if terms.get("plus_reference", True):
        rate += reference_rate
    hours = exchange_hours(ticks, *terms["exchange"]) if "exchange" in terms else {}
    return ConditionsBroker(
        Decimal(terms["spread"]) if "spread" in terms else None,
        Decimal(terms.get("spread_share", 0)),
        Decimal(terms["commission_share"]),
        Decimal(terms["commission_min"]),
        rate,
        measured,
        hours,
    ), rate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="local data folder (.tmp/dukascopy)")
    parser.add_argument("store", type=Path, help="tick store (<data home>/XAUUSD)")
    parser.add_argument("reference", type=Path, help="measured-spread.json")
    args = parser.parse_args()
    ticks = JForexTicks(args.store, lock_of(args.store))
    source = SplicedSource(EvExport(args.folder), ticks, TICKS_FROM)
    measured = ticks.spreads(TICKS_FROM, MEASURED_TO)
    conditions = tomllib.loads(CONDITIONS.read_text(encoding="utf-8"))
    reference_rate = Decimal(conditions["reference_rate"])
    runs = profiles(json.loads(args.reference.read_text(encoding="utf-8")))
    highest = max(b.close for b in ticks.bars(date(2025, 1, 1), MEASURED_TO))

    brokers = {}
    for name, terms in conditions["brokers"].items():
        met = {c: terms[c] for c in ("E1", "E2", "E3")}
        met["E2"] = met["E2"] and highest < CAPITAL  # one ounce, fully funded
        row = {"candidate": terms["candidate"], "criteria": met}
        if all(met.values()):
            simulated, rate = broker(terms, reference_rate, measured, ticks)
            costs, returns = {}, {}
            for profile, (folds, select) in runs.items():
                results = walk_forward(source, folds, select, simulated)
                costs[profile] = {}
                returns[profile] = {}
                for fold, result in zip(folds, results, strict=True):
                    s = summary(result)
                    year = fold.test_start.year
                    costs[profile][year] = s["costs_usd"] + s["financing_usd"]
                    returns[profile][year] = s["return_pct"]
            # shortcut: no candidate pays interest on a 5,000 USD balance, so none
            # is deducted; deduct it when a broker's documented rate is not zero.
            cash = Decimal(terms["cash_interest"])
            if cash:
                raise ValueError(f"{name}: cash interest is not deducted yet")
            yearly = [c for by_year in costs.values() for c in by_year.values()]
            row |= {
                "yearly_rate": rate,
                "cash_interest": cash,
                "costs_usd": costs,
                "returns_pct": returns,
                "mean_yearly_cost_usd": sum(yearly) / len(yearly),
            }
        brokers[name] = row

    # Each candidate takes its cheapest eligible broker.
    candidates = {}
    for name, row in brokers.items():
        if "mean_yearly_cost_usd" not in row:
            continue
        best = candidates.get(row["candidate"])
        if best is None or row["mean_yearly_cost_usd"] < best[1]:
            candidates[row["candidate"]] = (name, row["mean_yearly_cost_usd"])
    ranked = sorted(candidates.items(), key=lambda item: item[1][1])
    if not ranked:
        decision = {"instrument": "C1", "rule": "3: no candidate meets E1 to E3"}
    else:
        winner = ranked[0]
        close = [c for c in ranked if c[1][1] - winner[1][1] <= TIE_USD]
        simplest = min(close, key=lambda c: SIMPLICITY.index(c[0]))
        rule = "1: lowest cost" if simplest == winner else "2: within 20 USD, simpler"
        decision = {"instrument": simplest[0], "broker": simplest[1][0], "rule": rule}

    report = {
        "conditions": conditions,
        "highest_close_2025": highest,
        "brokers": brokers,
        "candidates": {
            c: {"broker": n, "mean_yearly_cost_usd": v} for c, (n, v) in ranked
        },
        "decision": decision,
    }
    print(json.dumps(report, default=str, indent=2))


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
