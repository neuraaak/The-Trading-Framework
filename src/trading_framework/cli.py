# ///////////////////////////////////////////////////////////////
# CLI - Command line of The Trading Framework, for the tasks of its users
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Command line of The Trading Framework, for the tasks of its users."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import json
from bisect import bisect_left
from collections.abc import Sequence
from dataclasses import fields
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Annotated, Any

# Third-party
import polars as pl
import typer
from rich import box
from rich.console import Console, RenderableType
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

# Local
from trading_framework.application.backtest import CAPITAL, replay
from trading_framework.domain.metrics import (
    exposure,
    financing,
    performance,
    risk_adjusted,
    trade_statistics,
)
from trading_framework.domain.strategies import BuyAndHold, MeanReversion, MovingAverage
from trading_framework.infrastructure.data.home import data_home
from trading_framework.infrastructure.data.jforex import (
    JForexTicks,
    import_exports,
    load_lock,
    lock_of,
    store_status,
    verify_store,
)
from trading_framework.infrastructure.execution.simulated import (
    SPREAD,
    CostModel,
    SimulatedBroker,
)

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

STRATEGIES = {
    "moving-average": MovingAverage,
    "mean-reversion": MeanReversion,
    "buy-and-hold": BuyAndHold,
}
HISTORY_DAYS = 400  # calendar days loaded before --from, to warm the indicators
DATE = ["%Y-%m-%d"]
# Keys every journal line may carry; the others come from the strategy's context.
JOURNAL_KEYS = {
    "date",
    "previous_close",
    "target",
    "open",
    "order",
    "cash_after_open",
    "liquidation",
    "financing",
    "close",
    "position",
    "cash",
    "value",
}
# Label and unit of each metric shown by `ttf backtest`.
METRICS = {
    "return_pct": ("Return", "%"),
    "max_drawdown_pct": ("Max drawdown", "%"),
    "round_trips": ("Round trips", ""),
    "costs_usd": ("Costs", "USD"),
    "financing_usd": ("Financing", "USD"),
    "days_in_position": ("Days in position", ""),
    "mean_exposure": ("Mean exposure", "oz"),
    "sharpe": ("Sharpe", ""),
    "sortino": ("Sortino", ""),
    "trades": ("Trades", ""),
    "win_rate_pct": ("Win rate", "%"),
    "profit_factor": ("Profit factor", ""),
    "expectancy_usd": ("Expectancy", "USD"),
}
ACTIONS = {"buy": "green", "sell": "red", "refusal": "yellow", "liquidation": "magenta"}
# Same look as Typer's help: rounded dim panels, cyan names, yellow values.
NAME, VALUE = "bold cyan", "yellow"

StoreOption = Annotated[
    Path | None,
    typer.Option(help="Parquet store.", show_default="<data home>/XAUUSD"),
]
JsonOption = Annotated[bool, typer.Option("--json", help="Print JSON.")]

console = Console(highlight=False)
errors = Console(stderr=True, highlight=False)


# ///////////////////////////////////////////////////////////////
# COMMAND GROUPS
# ///////////////////////////////////////////////////////////////

app = typer.Typer(no_args_is_help=True, add_completion=False, help=__doc__)
data = typer.Typer(
    no_args_is_help=True,
    help="Local market data: import, status and integrity. "
    "The data home is ~/.the-trading-framework, or $TTF_DATA_HOME.",
)
data_import = typer.Typer(no_args_is_help=True, help="Import market data by source.")
app.add_typer(data, name="data")
data.add_typer(data_import, name="import")


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def _panel(body: RenderableType, title: str, style: str = "dim") -> Panel:
    return Panel(
        body, title=title, title_align="left", border_style=style, box=box.ROUNDED
    )


def _fields(rows: Sequence[tuple[str, RenderableType]]) -> Table:
    """Name and value pairs, aligned like the options of a Typer help panel."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column(style=NAME, no_wrap=True)
    grid.add_column()
    for name, value in rows:
        grid.add_row(name, value)
    return grid


def _table(*columns: str, right: tuple[str, ...] = ()) -> Table:
    table = Table(box=None, header_style="dim", padding=(0, 1), pad_edge=False)
    for column in columns:
        table.add_column(column, justify="right" if column in right else "left")
    return table


def _store(store: Path | None) -> Path:
    return store or data_home() / "XAUUSD"


def _fail(message: object) -> typer.Exit:
    errors.print(_panel(escape(str(message)), "Error", "red"))
    return typer.Exit(1)


def _defaults(name: str) -> dict[str, Any]:
    return {f.name: f.default for f in fields(STRATEGIES[name])}


def _strategy(name: str, params: list[str]) -> tuple[Any, dict[str, Any]]:
    """The strategy `name` with its defaults overridden by NAME=VALUE pairs."""
    if name not in STRATEGIES:
        raise _fail(f"Unknown strategy {name!r}; see `ttf strategies`")
    values = _defaults(name)
    for pair in params:
        key, _, raw = pair.partition("=")
        if key not in values:
            raise _fail(f"{name} has no parameter {key!r}: {', '.join(values)}")
        try:
            value = Decimal(raw)
        except InvalidOperation:
            raise _fail(f"{key}: {raw!r} is not a number") from None
        whole = isinstance(values[key], int) and value == value.to_integral_value()
        values[key] = int(value) if whole else value
    return STRATEGIES[name](**values), values


def _summary(result: dict[str, Any], capital: Decimal) -> dict[str, Any]:
    journal = result["journal"]
    days = (journal[-1]["date"] - journal[0]["date"]).days + 1
    keys = ("return_pct", "max_drawdown_pct", "round_trips", "costs_usd")
    return {
        **{key: performance(journal, capital)[key] for key in keys},
        "financing_usd": financing(journal),
        **exposure(journal),
        **risk_adjusted(journal, capital, round(len(journal) * 365.25 / days)),
        **trade_statistics(journal, capital),
    }


def _number(value: Any, unit: str = "") -> str:
    if value is None:
        return "-"
    text = f"{value:,.2f}" if isinstance(value, Decimal) else f"{value:,}"
    return f"{text} {unit}" if unit else text


def _signed(value: Any, unit: str) -> Text:
    """A return in green when positive, in red when negative."""
    style = "" if value is None or not value else ("green" if value > 0 else "red")
    return Text(_number(value, unit), style=style)


def _days(days: list[date]) -> str:
    if not days:
        return "0 days"
    span = f"{days[0]}" if len(days) == 1 else f"{min(days)} to {max(days)}"
    return f"{len(days):,} day{'s' if len(days) > 1 else ''}, {span}"


def _decisions(journal: list[dict[str, Any]]) -> Table:
    """One row per session that traded, was refused or liquidated."""
    context = [key for key in journal[0] if key not in JOURNAL_KEYS]
    table = _table(
        "Date", "Action", "Target", *context, "Price", "Reason",
        right=("Target", *context, "Price"),
    )  # fmt: skip
    for line in journal:
        order = line["order"]
        events = [] if order["action"] == "hold" else [order]
        if "liquidation" in line and line["liquidation"]["action"] != "hold":
            events.append({**line["liquidation"], "action": "liquidation"})
        for event in events:
            action = event["action"]
            table.add_row(
                str(line["date"]),
                Text(action, style=ACTIONS.get(action, "")),
                str(line["target"]),
                *(_number(line[key]) for key in context),
                _number(event.get("price")),
                escape(event.get("reason", "")),
            )
    return table


# ///////////////////////////////////////////////////////////////
# COMMANDS
# ///////////////////////////////////////////////////////////////


@data_import.command("jforex")
def import_jforex(
    exports: Annotated[
        Path | None,
        typer.Option(
            help="Folder of the JForex CSV exports.", show_default="<data home>/jforex"
        ),
    ] = None,
    store: StoreOption = None,
) -> None:
    """Import JForex tick exports into the tick scope, and derive M1 and daily bars.

    Each imported day is pinned in the store's lock; an imported export is deleted.
    """
    exports = exports or data_home() / "jforex"
    store = _store(store)
    files = sorted(exports.glob("*.csv"))
    try:
        with console.status(f"Importing {len(files)} exports…"):
            report = import_exports(files, store, lock_of(store))
    except (OSError, ValueError, pl.exceptions.PolarsError) as error:
        raise _fail(error) from error
    rows = [("exports", f"{len(files)} in {exports}"), ("store", str(store))]
    rows += [(status, _days(days)) for status, days in report.items()]
    console.print(_panel(_fields(rows), "Import"))


@data.command("status")
def data_status(store: StoreOption = None, as_json: JsonOption = False) -> None:
    """Period, sessions, missing days and size of the local store."""
    status = store_status(_store(store), lock_of(_store(store)))
    if as_json:
        print(json.dumps(status, default=str, indent=2))
        return
    if not status["days"]:
        empty = f"{status['store']}\nEmpty: import data with `ttf data import jforex`."
        console.print(_panel(escape(empty), "Store", "yellow"))
        return
    missing = status["missing_days"]
    rows = [
        ("store", status["store"]),
        ("period", f"{status['first_day']} to {status['last_day']}"),
        ("days pinned", f"{status['days']:,}"),
        ("sessions", f"{status['sessions']:,} ({status['closed_days']:,} closed days)"),
        ("missing days", Text(f"{len(missing):,}", style="yellow" if missing else "")),
        ("ticks", f"{status['ticks']:,}"),
        ("size", f"{status['size_bytes'] / 1e6:,.0f} MB"),
    ]
    console.print(_panel(_fields(rows), "Store"))
    if missing:
        shown = ", ".join(str(day) for day in missing[:10])
        more = f" and {len(missing) - 10} more" if len(missing) > 10 else ""
        console.print(_panel(shown + more, "Missing days", "yellow"))


@data.command("verify")
def data_verify(
    store: StoreOption = None,
    start: Annotated[
        datetime | None,
        typer.Option("--from", formats=DATE, metavar="YYYY-MM-DD", help="First day."),
    ] = None,
    end: Annotated[
        datetime | None,
        typer.Option("--to", formats=DATE, metavar="YYYY-MM-DD", help="Last day."),
    ] = None,
) -> None:
    """Check every stored tick day against its count and fingerprint in the lock."""
    store = _store(store)
    pinned = load_lock(lock_of(store))
    if not pinned:
        raise _fail("The store is empty: import data with `ttf data import jforex`")
    first = start.date() if start else min(pinned)
    last = end.date() if end else max(pinned)
    table = _table("Year", "Sessions", "Result", right=("Sessions",))
    problems = {}
    for year in range(first.year, last.year + 1):
        with console.status(f"Checking {year}…"):
            found = verify_store(
                store,
                lock_of(store),
                max(first, date(year, 1, 1)),
                min(last, date(year, 12, 31)),
            )
        sessions = sum(
            1
            for day, (n, _) in pinned.items()
            if n and day.year == year and first <= day <= last
        )
        result = Text(f"{len(found)} problems", "red") if found else Text("ok", "green")
        table.add_row(str(year), f"{sessions:,}", result)
        problems |= found
    console.print(_panel(table, "Integrity", "red" if problems else "dim"))
    if problems:
        listed = _table("Day", "Reason")
        for day, reason in problems.items():
            listed.add_row(str(day), reason)
        console.print(_panel(listed, "Problems", "red"))
        raise typer.Exit(1)


@app.command("strategies")
def list_strategies() -> None:
    """Strategies available to `ttf backtest`, with their default parameters."""
    table = _table("Name", "Parameters", "Description")
    for name, strategy in STRATEGIES.items():
        params = ", ".join(f"{k}={v}" for k, v in _defaults(name).items())
        summary = (strategy.__doc__ or "").strip().splitlines()[0]
        table.add_row(Text(name, NAME), Text(params, VALUE), summary)
    console.print(_panel(table, "Strategies"))


@app.command("backtest", no_args_is_help=True)
def backtest(
    strategy: Annotated[
        str,
        typer.Argument(
            metavar="STRATEGY",
            help=f"One of {', '.join(STRATEGIES)}; see `ttf strategies`.",
        ),
    ],
    start: Annotated[
        datetime,
        typer.Option(
            "--from", formats=DATE, metavar="YYYY-MM-DD", help="First evaluated day."
        ),
    ],
    end: Annotated[
        datetime,
        typer.Option("--to", formats=DATE, metavar="YYYY-MM-DD", help="Last day."),
    ],
    param: Annotated[
        list[str] | None,
        typer.Option(
            "--param",
            "-p",
            metavar="NAME=VALUE",
            help="Strategy parameter; repeatable.",
        ),
    ] = None,
    spread: Annotated[
        str,
        typer.Option(help="'measured' in the ticks at each fill, or USD per ounce."),
    ] = "measured",
    slippage: Annotated[
        float, typer.Option(help="USD per ounce and execution.")
    ] = 0.10,
    financing_rate: Annotated[
        float, typer.Option("--financing", help="Annual rate on the position held.")
    ] = 0.05,
    capital: Annotated[float, typer.Option(help="Fictitious USD.")] = float(CAPITAL),
    journal: Annotated[
        bool, typer.Option("--journal", help="Also show every decision.")
    ] = False,
    store: StoreOption = None,
    as_json: JsonOption = False,
) -> None:
    """Backtest a strategy on the local store, next to buy-and-hold of one ounce.

    BACKTEST mode only: simulated fills at the open, liquidation at the last close.
    """
    chosen, values = _strategy(strategy, param or [])
    first, last = start.date(), end.date()
    store = _store(store)
    pinned = load_lock(lock_of(store))
    if not pinned or first < min(pinned) or last > max(pinned):
        raise _fail("The period is not in the store; see `ttf data status`")
    ticks = JForexTicks(store, lock_of(store))
    measured = spread == "measured"
    try:
        fixed = SPREAD if measured else Decimal(spread)
    except InvalidOperation:
        raise _fail(
            f"--spread: {spread!r} is neither 'measured' nor a number"
        ) from None
    try:
        with console.status("Replaying…"):
            bars = ticks.bars(
                max(min(pinned), first - timedelta(days=HISTORY_DAYS)), last
            )
            begin = bisect_left([bar.day for bar in bars], first)
            if begin >= len(bars):
                raise ValueError("No session in the period")
            costs = CostModel(
                spread=fixed,
                slippage=Decimal(str(slippage)),
                annual_financing=Decimal(str(financing_rate)),
            )
            spreads = ticks.spreads(first, last) if measured else {}
            broker = SimulatedBroker(costs, spreads)
            money = Decimal(str(capital))
            context = getattr(chosen, "context", None)
            result = replay(bars, begin, chosen, broker, money, context=context)
            reference = replay(bars, begin, BuyAndHold(1), broker, money)
    except (InvalidOperation, ValueError) as error:
        raise _fail(error) from error

    report = {
        "strategy": strategy,
        "parameters": values,
        "period": {
            "from": bars[begin].day,
            "to": bars[-1].day,
            "sessions": len(bars) - begin,
        },
        "costs": {
            "spread": spread,
            **{k: v for k, v in vars(costs).items() if k != "spread"},
        },
        "capital": money,
        "strategy_metrics": _summary(result, money),
        "one_ounce_metrics": _summary(reference, money),
    }
    if as_json:
        if journal:
            report["journal"] = result["journal"]
        print(json.dumps(report, default=str, indent=2))
        return

    period = report["period"]
    params = ", ".join(f"{k}={v}" for k, v in values.items())
    rows = [
        ("strategy", Text.assemble((strategy, NAME), "  ", (params, VALUE))),
        (
            "period",
            f"{period['from']} to {period['to']}, {period['sessions']} sessions",
        ),
        (
            "costs",
            f"spread {spread}, slippage {slippage} USD, financing {financing_rate:.1%}",
        ),
        ("capital", f"{money:,.0f} USD"),
    ]
    console.print(_panel(_fields(rows), "Backtest"))
    metrics = _table("", "Strategy", "One ounce", right=("Strategy", "One ounce"))
    for key, (label, unit) in METRICS.items():
        mine, other = report["strategy_metrics"][key], report["one_ounce_metrics"][key]
        if key == "return_pct":
            metrics.add_row(
                Text(label, NAME), _signed(mine, unit), _signed(other, unit)
            )
        else:
            metrics.add_row(
                Text(label, NAME), _number(mine, unit), _number(other, unit)
            )
    console.print(_panel(metrics, "Metrics"))
    if journal:
        console.print(_panel(_decisions(result["journal"]), "Decisions"))


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["app"]
