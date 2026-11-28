"""Financial metrics recomputed from the backtest journal alone."""

from collections.abc import Iterator, Sequence
from decimal import Decimal
from typing import Any

__all__ = ["Journal", "exposure", "financing", "performance"]

type Journal = Sequence[dict[str, Any]]

_TRADES = ("buy", "sell")


def _executions(journal: Journal) -> Iterator[tuple[Any, list[tuple[Any, Decimal]]]]:
    """Position held between open and close, and (quantity, unit cost) executed."""
    position = 0
    for line in journal:
        trades = []
        order = line["order"]
        if order["action"] in _TRADES:
            trades.append((line["target"] - position, order["unit_cost"]))
            position = line["target"]
        liquidation = line.get("liquidation", {})
        if liquidation.get("action") == "sell":
            trades.append((-position, liquidation["unit_cost"]))
        yield position, trades
        position = line["position"]


def performance(journal: Journal, capital: Decimal) -> dict[str, Any]:
    """Net return, max drawdown at closes, round trips and simulated costs."""
    if not journal:
        raise ValueError("The journal contains no session")
    peak, drawdown = capital, Decimal(0)
    for line in journal:
        peak = max(peak, line["value"])
        drawdown = max(drawdown, 100 * (peak - line["value"]) / peak)
    trades = [trade for _, executed in _executions(journal) for trade in executed]
    cash = journal[-1]["cash"]
    return {
        "final_cash": cash,
        "return_pct": 100 * (cash - capital) / capital,
        "max_drawdown_pct": drawdown,
        "round_trips": sum(quantity < 0 for quantity, _ in trades),
        "costs_usd": sum((abs(q) * cost for q, cost in trades), Decimal(0)),
    }


def exposure(journal: Journal) -> dict[str, Any]:
    """Exposure between open and close, final liquidation included."""
    positions = [position for position, _ in _executions(journal)]
    return {
        "days_in_position": sum(p > 0 for p in positions),
        "mean_exposure": sum(positions, Decimal(0)) / len(positions),
    }


def financing(journal: Journal) -> Decimal:
    """Cumulated carry costs, already deducted from cash and thus from the return."""
    return sum((line.get("financing", Decimal(0)) for line in journal), Decimal(0))
