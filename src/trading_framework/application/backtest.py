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

    Every order goes through the risk veto before reaching the broker, and the
    risk limits may force the target to 0; `risk` then logs their reason. `context`
    adds to the journal indicators computed on the same closed sessions. Carry is
    charged from the last bar of a session to the next one; an intraday line also
    carries `time` and `session_close`.
    """
    if not 1 <= start < len(bars):
        raise ValueError(
            "One previous close and at least one test session are required"
        )
    portfolio = Portfolio(capital)
    guard = risk.guard(capital)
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
        wanted = strategy(history)
        target, reason = guard.target(wanted)
        order = adjust(target, bar, Timing.OPEN)
        if reason and order["action"] != "hold":
            order["reason"] = reason
        bought = order["price"] if order["action"] == "buy" else None
        guard.opened(portfolio.position, bought)
        last = i == len(bars) - 1
        line = {
            "date": bar.day,
            **({} if bar.time is None else {"time": bar.time}),
            "previous_close": history[-1].close,
            **(context(history) if context else {}),
            "target": wanted,
            **({"risk": reason} if reason else {}),
            "open": bar.open,
            "order": order,
            "cash_after_open": portfolio.cash,
        }
        if last:
            line["liquidation"] = adjust(0, bar, Timing.CLOSE)
        elif bar.last_of_session and portfolio.position and risk.flat_overnight:
            line["liquidation"] = adjust(0, bar, Timing.CLOSE) | {
                "reason": "flat overnight"
            }
            guard.opened(portfolio.position, None)
        elif bar.last_of_session and portfolio.position:
            carry = broker.carry(portfolio.position, bar, bars[i + 1].day)
            if carry:  # key left out without carry, so cost-free journals stay lean
                line["financing"] = carry
                portfolio.charge(carry)
        value = portfolio.value(bar.close)
        guard.closed(bar.close, value, bar.last_of_session)
        journal.append(
            line
            | {
                "close": bar.close,
                "position": portfolio.position,
                "cash": portfolio.cash,
                "value": value,
            }
            | (
                {}
                if bar.time is None
                else {"session_close": bar.last_of_session or last}
            )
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
