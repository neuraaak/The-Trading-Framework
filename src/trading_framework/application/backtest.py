# ///////////////////////////////////////////////////////////////
# APPLICATION/BACKTEST
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Backtest use case: strategy, risk veto, then broker, session after session."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from collections.abc import Callable, Sequence
from datetime import date
from decimal import Decimal
from typing import Any

# Local
from trading_framework.application.ports import BarSource, Broker
from trading_framework.domain.market import Bar
from trading_framework.domain.metrics import performance
from trading_framework.domain.orders import Order, Quantity, Timing
from trading_framework.domain.portfolio import Portfolio
from trading_framework.domain.risk import RiskManager
from trading_framework.domain.strategies import Strategy

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

CAPITAL = Decimal("5000")

type Context = Callable[[Sequence[Bar]], dict[str, Any]]


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def replay(
    bars: Sequence[Bar],
    start: int,
    strategy: Strategy,
    broker: Broker,
    capital: Decimal = CAPITAL,
    risk: RiskManager = RiskManager(),
    context: Context | None = None,
) -> dict[str, Any]:
    """Replay `strategy` from `bars[start]` to the end, final liquidation included.

    Every order goes through the risk veto before reaching the broker. `context`
    adds to the journal indicators computed on the same closed sessions.
    """
    if not 1 <= start < len(bars):
        raise ValueError(
            "One previous close and at least one test session are required"
        )
    portfolio = Portfolio(capital)
    journal = []

    def adjust(target: Quantity, bar: Bar, timing: Timing) -> dict[str, Any]:
        quantity = target - portfolio.position
        if not quantity:
            return {"action": "hold"}
        fill = broker.quote(Order(quantity, timing), bar)
        reason = risk.veto(portfolio.position, quantity, fill.price, portfolio.cash)
        if reason is not None:
            return {"action": "refusal", "reason": reason, "price": fill.price}
        portfolio.move_to(target, fill.price)
        action = "buy" if quantity > 0 else "sell"
        return {"action": action, "price": fill.price, "unit_cost": fill.unit_cost}

    for i in range(start, len(bars)):
        bar, history = bars[i], bars[:i]
        target = strategy(history)
        line = {
            "date": bar.day,
            "previous_close": history[-1].close,
            **(context(history) if context else {}),
            "target": target,
            "open": bar.open,
            "order": adjust(target, bar, Timing.OPEN),
            "cash_after_open": portfolio.cash,
        }
        if i == len(bars) - 1:
            line["liquidation"] = adjust(0, bar, Timing.CLOSE)
        elif portfolio.position:
            carry = broker.carry(portfolio.position, bar, bars[i + 1].day)
            if carry:  # key left out without carry, so cost-free journals stay lean
                line["financing"] = carry
                portfolio.charge(carry)
        journal.append(
            line
            | {
                "close": bar.close,
                "position": portfolio.position,
                "cash": portfolio.cash,
                "value": portfolio.value(bar.close),
            }
        )
    return {**performance(journal, capital), "journal": journal}


def run_backtest(
    source: BarSource,
    history_start: date,
    evaluation_start: date,
    end: date,
    strategy: Strategy,
    broker: Broker,
    capital: Decimal = CAPITAL,
    risk: RiskManager = RiskManager(),
    context: Context | None = None,
) -> dict[str, Any]:
    """Load the sessions from `source`, then replay from the first evaluated one."""
    bars = source.bars(history_start, end)
    days = [bar.day for bar in bars]
    if evaluation_start not in days:
        raise ValueError(f"{evaluation_start} is not a quoted session of the period")
    return replay(
        bars, days.index(evaluation_start), strategy, broker, capital, risk, context
    )


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["CAPITAL", "Context", "replay", "run_backtest"]
