# ///////////////////////////////////////////////////////////////
# DOMAIN/METRICS - Financial metrics recomputed from the backtest journal alone
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Financial metrics recomputed from the backtest journal alone."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
from collections.abc import Iterator, Sequence
from decimal import Decimal
from itertools import pairwise
from statistics import mean, stdev
from typing import Any

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

type Journal = Sequence[dict[str, Any]]

_TRADES = ("buy", "sell")


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def _after_open(line: dict[str, Any]) -> Any:
    """The position after a filled open: the journal keeps the strategy's target,
    and every risk limit that overrides it forces 0.
    """
    return 0 if "risk" in line else line["target"]


def _executions(journal: Journal) -> Iterator[tuple[Any, list[tuple[Any, Decimal]]]]:
    """Position held between open and close, and (quantity, unit cost) executed."""
    position = 0
    for line in journal:
        trades = []
        order = line["order"]
        if order["action"] in _TRADES:
            trades.append((_after_open(line) - position, order["unit_cost"]))
            position = _after_open(line)
        liquidation = line.get("liquidation", {})
        if liquidation.get("action") == "sell":
            trades.append((-position, liquidation["unit_cost"]))
        yield position, trades
        position = line["position"]


def session_closes(journal: Journal) -> Journal:
    """The lines that close a session: every daily line, the last intraday bar of
    each session, and the last line of the run.
    """
    return [line for line in journal if line.get("session_close", True)]


def _drawdown(journal: Journal, capital: Decimal) -> Decimal:
    peak, drawdown = capital, Decimal(0)
    for line in journal:
        peak = max(peak, line["value"])
        drawdown = max(drawdown, 100 * (peak - line["value"]) / peak)
    return drawdown


def performance(journal: Journal, capital: Decimal) -> dict[str, Any]:
    """Net return, max drawdown at session closes, round trips and simulated costs.

    An intraday journal also gives the drawdown over every close of its bars.
    """
    if not journal:
        raise ValueError("The journal contains no session")
    trades = [trade for _, executed in _executions(journal) for trade in executed]
    cash = journal[-1]["cash"]
    closes = session_closes(journal)
    bars = (
        {}
        if len(closes) == len(journal)
        else {"max_drawdown_bars_pct": _drawdown(journal, capital)}
    )
    return {
        "final_cash": cash,
        "return_pct": 100 * (cash - capital) / capital,
        "max_drawdown_pct": _drawdown(closes, capital),
        **bars,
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


def returns(journal: Journal, capital: Decimal) -> list[Decimal]:
    """Return of the portfolio value from one session close to the next, capital
    first.
    """
    values = [capital, *(line["value"] for line in session_closes(journal))]
    return [after / before - 1 for before, after in pairwise(values)]


def risk_adjusted(
    journal: Journal, capital: Decimal, periods_per_year: int
) -> dict[str, Decimal | None]:
    """Annualised Sharpe and Sortino ratios, cash earning no interest.

    Sharpe divides the mean return by its sample standard deviation; Sortino by
    the root mean square of the negative returns, over every session. Each ratio
    is None when its denominator is zero or undefined.
    """
    series = returns(journal, capital)
    scale = Decimal(periods_per_year).sqrt()
    average = mean(series)
    spread = stdev(series) if len(series) > 1 else Decimal(0)
    downside = (
        sum((min(r, Decimal(0)) ** 2 for r in series), Decimal(0)) / len(series)
    ).sqrt()
    return {
        "sharpe": average / spread * scale if spread else None,
        "sortino": average / downside * scale if downside else None,
    }


def trade_results(journal: Journal, capital: Decimal) -> list[Decimal]:
    """Net result of each trade, from leaving flat to returning flat.

    Costs and carry paid while the position is open count in the trade.
    """
    results, held, cash, entry = [], 0, capital, capital
    for line in journal:
        after_open = _after_open(line) if line["order"]["action"] in _TRADES else held
        events = (
            (after_open, line["cash_after_open"]),
            (line["position"], line["cash"]),
        )
        for position, now in events:
            if position and not held:
                entry = cash
            elif held and not position:
                results.append(now - entry)
            held, cash = position, now
    return results


def trade_statistics(journal: Journal, capital: Decimal) -> dict[str, Any]:
    """Trades, win rate, profit factor and expectancy; None without a trade or loss."""
    results = trade_results(journal, capital)
    gains = sum((r for r in results if r > 0), Decimal(0))
    losses = -sum((r for r in results if r < 0), Decimal(0))
    n = len(results)
    factor = gains / losses if losses else None
    if factor is not None and not gains:
        factor = Decimal(0)  # 0 / x keeps x's exponent, 0E+24 in the reports
    return {
        "trades": n,
        "win_rate_pct": 100 * Decimal(sum(r > 0 for r in results)) / n if n else None,
        "profit_factor": factor,
        "expectancy_usd": sum(results, Decimal(0)) / n if n else None,
    }


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = [
    "Journal",
    "exposure",
    "financing",
    "performance",
    "returns",
    "risk_adjusted",
    "session_closes",
    "trade_results",
    "trade_statistics",
]
