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
import sys
from bisect import bisect_left
from collections.abc import Sequence
from dataclasses import fields
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from itertools import product
from pathlib import Path
from typing import Annotated, Any, Literal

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
from trading_framework.application.campaign import (
    campaign,
    checks,
    criteria,
    thresholds,
    verdict,
)
from trading_framework.application.ports import BarSource
from trading_framework.application.walk_forward import grid_selector, yearly_folds
from trading_framework.domain.metrics import (
    exposure,
    financing,
    performance,
    risk_adjusted,
    session_closes,
    trade_statistics,
)
from trading_framework.domain.risk import RiskManager
from trading_framework.domain.strategies import BuyAndHold, MeanReversion, MovingAverage
from trading_framework.infrastructure.data.home import data_home
from trading_framework.infrastructure.data.jforex import (
    FourHourBars,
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
from trading_framework.infrastructure.reports.backtest import (
    backtest_report,
    is_backtest,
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
# Yearly carry of a long gold CFD at IG: 30-day SOFR of 12 November 2026 plus 3 %.
FINANCING = 0.0692
STRESS = Decimal("1.5")  # spread and financing factor of the stress costs
DATE = ["%Y-%m-%d"]
# Keys every journal line may carry; the others come from the strategy's context.
JOURNAL_KEYS = {
    "date",
    "time",
    "session_close",
    "previous_close",
    "target",
    "open",
    "order",
    "cash_after_open",
    "liquidation",
    "financing",
    "risk",
    "close",
    "position",
    "cash",
    "value",
}
# Label and unit of each metric shown by `ttf backtest`.
METRICS = {
    "return_pct": ("Return", "%"),
    "max_drawdown_pct": ("Max drawdown", "%"),
    "max_drawdown_bars_pct": ("Max drawdown, every bar", "%"),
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
# Criteria shown by `ttf walk-forward`: code, label, measured key and unit.
CRITERIA = [
    ("S1", "Mean return", "S1_mean_return_pct", "%"),
    ("S2", "Folds ahead of equal exposure", "S2_folds_ahead", ""),
    ("S3", "Mean gap to equal exposure", "S3_mean_gap_points", "pt"),
    ("S4", "Drawdown within one ounce", "S4_drawdown_within_one_ounce", ""),
    ("S5", "Worst fold", "S5_worst_return_pct", "%"),
    ("S6", "Cost robustness", None, ""),
    ("S7", "Round trips", "S7_round_trips", ""),
    ("S8", "Test gap over training gap", "S8_test_over_training", ""),
]
ACTIONS = {"buy": "green", "sell": "red", "refusal": "yellow", "liquidation": "magenta"}
# Same look as Typer's help: rounded dim panels, cyan names, yellow values.
NAME, VALUE = "bold cyan", "yellow"

StoreOption = Annotated[
    Path | None,
    typer.Option(help="Parquet store.", show_default="<data home>/XAUUSD"),
]
JsonOption = Annotated[bool, typer.Option("--json", help="Print JSON.")]
StrategyArgument = Annotated[
    str,
    typer.Argument(
        metavar="STRATEGY",
        help=f"One of {', '.join(STRATEGIES)}; see `ttf strategies`.",
    ),
]
ParamOption = Annotated[
    list[str] | None,
    typer.Option(
        "--param",
        "-p",
        metavar="NAME=VALUE",
        help="Strategy parameter; repeatable. Comma-separated values make a grid.",
    ),
]
SpreadOption = Annotated[
    str, typer.Option(help="'measured' in the ticks at each fill, or USD per ounce.")
]
SlippageOption = Annotated[float, typer.Option(help="USD per ounce and execution.")]
FinancingOption = Annotated[
    float, typer.Option("--financing", help="Annual rate on the position held.")
]
CapitalOption = Annotated[float, typer.Option(help="Fictitious USD.")]
StopLossOption = Annotated[
    float | None,
    typer.Option(
        min=0, help="Exit at the next open after a close this share below the entry."
    ),
]
TakeProfitOption = Annotated[
    float | None,
    typer.Option(
        min=0, help="Exit at the next open after a close this share above the entry."
    ),
]
DrawdownOption = Annotated[
    float | None,
    typer.Option(
        min=0,
        help="Kill switch for the rest of the run past this drawdown of the account.",
    ),
]
HorizonOption = Annotated[
    Literal["d1", "h4"],
    typer.Option(help="Daily bars, or four-hour bars cut at the session edges."),
]
DailyLossOption = Annotated[
    float | None,
    typer.Option(
        min=0,
        help="Exit at the next open, then no entry until the next session, after a "
        "close this share below the last close of the previous session.",
    ),
]
FlatOvernightOption = Annotated[
    bool,
    typer.Option(
        "--flat-overnight", help="Exit at the close of the last bar of each session."
    ),
]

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


def _grid(name: str, params: list[str]) -> list[tuple[Any, dict[str, Any]]]:
    """Every strategy `name` whose defaults NAME=V1,V2 pairs override: a grid."""
    if name not in STRATEGIES:
        raise _fail(f"Unknown strategy {name!r}; see `ttf strategies`")
    defaults = _defaults(name)
    choices: dict[str, list[Any]] = {key: [value] for key, value in defaults.items()}
    for pair in params:
        key, _, raw = pair.partition("=")
        if key not in defaults:
            raise _fail(f"{name} has no parameter {key!r}: {', '.join(defaults)}")
        choices[key] = []
        for item in raw.split(","):
            try:
                value = Decimal(item)
            except InvalidOperation:
                raise _fail(f"{key}: {item!r} is not a number") from None
            whole = (
                isinstance(defaults[key], int) and value == value.to_integral_value()
            )
            choices[key].append(int(value) if whole else value)
    grid = [
        dict(zip(choices, combo, strict=True)) for combo in product(*choices.values())
    ]
    return [(STRATEGIES[name](**values), values) for values in grid]


def _strategy(name: str, params: list[str]) -> tuple[Any, dict[str, Any]]:
    """The strategy `name` with its defaults overridden by NAME=VALUE pairs."""
    grid = _grid(name, params)
    if len(grid) > 1:
        raise _fail(
            "A backtest takes one value per parameter; a grid is for walk-forward"
        )
    return grid[0]


def _brokers(
    ticks: JForexTicks,
    first: date,
    last: date,
    spread: str,
    slippage: float,
    financing_rate: float,
    intraday: dict[date, tuple[Decimal, Decimal]] | None = None,
) -> tuple[CostModel, dict[str, SimulatedBroker]]:
    """Main costs, and stress costs with the spread and the financing x 1.5;
    `intraday` holds the measured spreads of intraday bars instead of the days.
    """
    try:
        fixed = SPREAD if spread == "measured" else Decimal(spread)
    except InvalidOperation:
        raise _fail(
            f"--spread: {spread!r} is neither 'measured' nor a number"
        ) from None
    try:
        costs = CostModel(
            spread=fixed,
            slippage=Decimal(str(slippage)),
            annual_financing=Decimal(str(financing_rate)),
        )
    except ValueError as error:
        raise _fail(error) from error
    spreads: dict[date, tuple[Decimal, Decimal]] = {}
    if spread == "measured":
        spreads = ticks.spreads(first, last) if intraday is None else intraday
    stress = CostModel(
        spread=fixed * STRESS,
        slippage=costs.slippage,
        annual_financing=costs.annual_financing * STRESS,
    )
    stressed = {day: (o * STRESS, c * STRESS) for day, (o, c) in spreads.items()}
    return costs, {
        "main": SimulatedBroker(costs, spreads),
        "stress": SimulatedBroker(stress, stressed),
    }


def _describe(strategy: Any) -> str:
    if isinstance(strategy, BuyAndHold) and not strategy.quantity:
        return "flat: no eligible candidate"
    return ", ".join(f"{f.name}={getattr(strategy, f.name)}" for f in fields(strategy))


def _summary(result: dict[str, Any], capital: Decimal) -> dict[str, Any]:
    journal = result["journal"]
    closes = session_closes(journal)
    days = (journal[-1]["date"] - journal[0]["date"]).days + 1
    keys = ("return_pct", "max_drawdown_pct", "max_drawdown_bars_pct")
    keys += ("round_trips", "costs_usd")
    measured = performance(journal, capital)
    return {
        **{key: measured[key] for key in keys if key in measured},
        "financing_usd": financing(journal),
        **exposure(journal),
        **risk_adjusted(journal, capital, round(len(closes) * 365.25 / days)),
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


def _flag(value: bool | None) -> Text:
    return Text("yes", "green") if value else Text("no", "red")


def _value(value: Any, unit: str) -> RenderableType:
    return _flag(value) if isinstance(value, bool) else _number(value, unit)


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
                str(line.get("time", line["date"])),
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


@app.command("walk-forward", no_args_is_help=True)
def walk_forward_command(
    strategy: StrategyArgument,
    first_year: Annotated[
        int, typer.Option("--from-year", metavar="YEAR", help="First test year.")
    ],
    last_year: Annotated[
        int, typer.Option("--to-year", metavar="YEAR", help="Last test year.")
    ],
    train_years: Annotated[
        int, typer.Option(min=1, help="Rolling training years before each fold.")
    ] = 1,
    param: ParamOption = None,
    spread: SpreadOption = "measured",
    slippage: SlippageOption = 0.10,
    financing_rate: FinancingOption = FINANCING,
    capital: CapitalOption = float(CAPITAL),
    horizon: HorizonOption = "d1",
    flat_overnight: FlatOvernightOption = False,
    store: StoreOption = None,
    as_json: JsonOption = False,
) -> None:
    """Walk-forward of a strategy over yearly folds, against the S1 to S8 thresholds.

    With several values for a parameter, each fold selects the best training Sharpe
    of the grid. Stress costs multiply the spread and the financing by 1.5.
    """
    grid = _grid(strategy, param or [])
    if last_year < first_year:
        raise _fail("--to-year comes before --from-year")
    folds = yearly_folds(first_year, last_year, train_years)
    store = _store(store)
    pinned = load_lock(lock_of(store))
    first, last = folds[0].train_start, folds[-1].test_end
    if not pinned or first < min(pinned) or last > max(pinned):
        raise _fail(
            f"The folds and their training need {first} to {last}, beyond the store; "
            "see `ttf data status`"
        )
    ticks = JForexTicks(store, lock_of(store))
    money = Decimal(str(capital))
    source: BarSource = ticks
    intraday = None
    if horizon == "h4":
        with console.status("Building the four-hour bars…"):
            four_hour = FourHourBars.load(ticks, first, last)
        source, intraday = four_hour, four_hour.spreads
    costs, brokers = _brokers(
        ticks, first, last, spread, slippage, financing_rate, intraday
    )
    risk = RiskManager(flat_overnight=flat_overnight)
    fitted = len(grid) > 1
    warmup = max(values.get("window", 0) for _, values in grid)
    if fitted:
        select = grid_selector([c for c, _ in grid], brokers["main"], warmup, risk=risk)
    else:
        select = lambda _, chosen=grid[0][0]: chosen  # noqa: E731
    trainer = brokers["main"] if fitted else None
    try:
        runs = {}
        for name, broker in brokers.items():
            with console.status(f"Replaying the folds at {name} costs…"):
                runs[name] = campaign(
                    source, folds, select, broker, trainer, warmup, money, risk
                )
    except (InvalidOperation, ValueError) as error:
        raise _fail(error) from error
    measured = {name: criteria(rows) for name, rows in runs.items()}
    met = checks(measured["main"], measured["stress"], len(folds))
    outcome = verdict(measured["main"], measured["stress"], len(folds))

    if as_json:
        report = {
            "strategy": strategy,
            "grid": [values for _, values in grid],
            "folds": [vars(fold) for fold in folds],
            "costs": {"spread": spread, **vars(costs), "stress_factor": STRESS},
            "horizon": horizon,
            "flat_overnight": flat_overnight,
            "capital": money,
            "scenarios": {
                name: {
                    "folds": [
                        {**row, "selected": _describe(row["selected"])} for row in rows
                    ],
                    "criteria": measured[name],
                }
                for name, rows in runs.items()
            },
            "met": met,
            "verdict": outcome,
        }
        print(json.dumps(report, default=str, indent=2))
        return

    values = {key: dict.fromkeys(v[key] for _, v in grid) for key in grid[0][1]}
    grid_text = ", ".join(f"{k}={'|'.join(map(str, v))}" for k, v in values.items())
    plural = "s" if train_years > 1 else ""
    rows = [
        ("strategy", Text.assemble((strategy, NAME), "  ", (grid_text, VALUE))),
        (
            "folds",
            f"{first_year} to {last_year}, each trained on the {train_years} "
            f"year{plural} before it, on {horizon} bars"
            + (", flat overnight" if flat_overnight else ""),
        ),
        (
            "costs",
            f"spread {spread}, slippage {slippage} USD, financing {financing_rate:.1%}"
            f"; stress x {STRESS}",
        ),
        ("capital", f"{money:,.0f} USD a fold"),
    ]
    console.print(_panel(_fields(rows), "Walk-forward"))
    columns = ["Year", *(["Selected"] if fitted else []), "Return", "One ounce"]
    columns += ["Equal exposure", "Gap", "Round trips"]
    table = _table(*columns, right=tuple(columns[-5:]))
    for row in runs["main"]:
        table.add_row(
            str(row["year"]),
            *([_describe(row["selected"])] if fitted else []),
            _signed(row["strategy"]["return_pct"], "%"),
            _number(row["one_ounce"]["return_pct"], "%"),
            _number(row["equal_exposure"]["return_pct"], "%"),
            _signed(row["gap_points"], "pt"),
            _number(row["strategy"]["round_trips"]),
        )
    console.print(_panel(table, "Folds at main costs"))
    bars = thresholds(len(folds))
    table = _table(
        "", "Criterion", "Main", "Stress", "Threshold", "Met", right=("Main", "Stress")
    )
    for code, label, key, unit in CRITERIA:
        if met[code] is None:
            continue
        cells = [
            _value(measured[name].get(key), unit) if key else Text("")
            for name in ("main", "stress")
        ]
        table.add_row(Text(code, NAME), label, *cells, bars[code], _flag(met[code]))
    console.print(_panel(table, "Criteria"))
    style = {"pass": "green", "fail": "red"}.get(outcome, "yellow")
    console.print(_panel(Text(outcome, style=f"bold {style}"), "Verdict", style))


@app.command("backtest", no_args_is_help=True)
def backtest(
    strategy: StrategyArgument,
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
    param: ParamOption = None,
    spread: SpreadOption = "measured",
    slippage: SlippageOption = 0.10,
    financing_rate: FinancingOption = FINANCING,
    capital: CapitalOption = float(CAPITAL),
    stop_loss: StopLossOption = None,
    take_profit: TakeProfitOption = None,
    max_drawdown: DrawdownOption = None,
    horizon: HorizonOption = "d1",
    max_daily_loss: DailyLossOption = None,
    flat_overnight: FlatOvernightOption = False,
    journal: Annotated[
        bool, typer.Option("--journal", help="Also show every decision.")
    ] = False,
    store: StoreOption = None,
    as_json: JsonOption = False,
) -> None:
    """Backtest a strategy on the local store, next to buy-and-hold of one ounce.

    BACKTEST mode only: simulated fills at the open, liquidation at the last close.
    The risk limits apply to the strategy, never to the reference.
    """
    chosen, values = _strategy(strategy, param or [])
    limits = {
        "stop_loss": stop_loss,
        "take_profit": take_profit,
        "max_drawdown": max_drawdown,
        "max_daily_loss": max_daily_loss,
    }
    limits = {k: Decimal(str(v)) for k, v in limits.items() if v is not None}
    first, last = start.date(), end.date()
    store = _store(store)
    pinned = load_lock(lock_of(store))
    if not pinned or first < min(pinned) or last > max(pinned):
        raise _fail("The period is not in the store; see `ttf data status`")
    ticks = JForexTicks(store, lock_of(store))
    try:
        with console.status("Replaying…"):
            history = max(min(pinned), first - timedelta(days=HISTORY_DAYS))
            intraday = None
            if horizon == "h4":
                bars, intraday = ticks.four_hour(history, last)
            else:
                bars = ticks.bars(history, last)
            begin = bisect_left([bar.day for bar in bars], first)
            if begin >= len(bars):
                raise ValueError("No session in the period")
            costs, brokers = _brokers(
                ticks, first, last, spread, slippage, financing_rate, intraday
            )
            money = Decimal(str(capital))
            context = getattr(chosen, "context", None)
            broker = brokers["main"]
            risk = RiskManager(
                stop_loss=limits.get("stop_loss"),
                take_profit=limits.get("take_profit"),
                max_drawdown=limits.get("max_drawdown"),
                max_daily_loss=limits.get("max_daily_loss"),
                flat_overnight=flat_overnight,
            )
            result = replay(bars, begin, chosen, broker, money, risk, context)
            reference = replay(bars, begin, BuyAndHold(1), broker, money)
    except (InvalidOperation, ValueError) as error:
        raise _fail(error) from error

    report = {
        "strategy": strategy,
        "parameters": values,
        "period": {
            "from": bars[begin].day,
            "to": bars[-1].day,
            "sessions": sum(bar.last_of_session for bar in bars[begin:]),
            **({"bars": len(bars) - begin} if horizon == "h4" else {}),
        },
        "costs": {
            "spread": spread,
            **{k: v for k, v in vars(costs).items() if k != "spread"},
        },
        "horizon": horizon,
        "capital": money,
        "risk_limits": limits | ({"flat_overnight": True} if flat_overnight else {}),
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
            f"{period['from']} to {period['to']}, {period['sessions']} sessions"
            + (f", {period['bars']} four-hour bars" if horizon == "h4" else ""),
        ),
        (
            "costs",
            f"spread {spread}, slippage {slippage} USD, financing {financing_rate:.1%}",
        ),
        ("capital", f"{money:,.0f} USD"),
    ]
    if limits or flat_overnight:
        text = ", ".join(f"{k.replace('_', ' ')} {v:.1%}" for k, v in limits.items())
        text += (", " if limits else "") + ("flat overnight" if flat_overnight else "")
        rows.append(("risk", text.removesuffix(", ")))
    console.print(_panel(_fields(rows), "Backtest"))
    metrics = _table("", "Strategy", "One ounce", right=("Strategy", "One ounce"))
    for key, (label, unit) in METRICS.items():
        if key not in report["strategy_metrics"]:  # the drawdown of intraday bars
            continue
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


@app.command("report", no_args_is_help=True)
def report_command(
    source: Annotated[
        Path,
        typer.Argument(
            metavar="JSON", help="Output of `ttf backtest --json`, or - for stdin."
        ),
    ],
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="HTML file.", show_default="<JSON>.html"),
    ] = None,
) -> None:
    """Static HTML report of a backtest: settings, metrics against one ounce and,
    with `--journal`, the price, value and drawdown curves and the decisions.

    The page is self-contained and opens offline.
    """
    if str(source) == "-" and output is None:
        raise _fail("--output is required when the JSON comes from stdin")
    try:
        # Bytes: json detects UTF-8, or the UTF-16 that PowerShell redirects write.
        raw = sys.stdin.buffer.read() if str(source) == "-" else source.read_bytes()
        report = json.loads(raw)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise _fail(f"{source}: {error}") from error
    if not is_backtest(report):
        raise _fail(f"{source} is not an output of `ttf backtest --json`")
    target = output or source.with_suffix(".html")
    try:
        page = backtest_report(report, METRICS)
    except (KeyError, TypeError, ValueError, ArithmeticError) as error:
        raise _fail(f"{source}: malformed backtest output ({error!r})") from error
    try:
        target.write_text(page, "utf-8", newline="\n")
    except OSError as error:
        raise _fail(error) from error
    rows = [("report", str(target))]
    if "journal" not in report:
        rows.append(("journal", Text("none: add --journal for the curves", VALUE)))
    console.print(_panel(_fields(rows), "Report"))


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["app"]
