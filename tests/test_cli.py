# ///////////////////////////////////////////////////////////////
# TEST_CLI - Command line: data import, status and integrity, strategies, backtest
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Command line: data import, status and integrity, strategies and backtest."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import json
import math
from datetime import date, timedelta

# Third-party
import polars as pl
import pytest
from typer.testing import CliRunner

# Local
from trading_framework.cli import app
from trading_framework.infrastructure.data.jforex import HEADER

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

FIRST, LAST = date(2024, 1, 1), date(2024, 3, 31)
runner = CliRunner()


# ///////////////////////////////////////////////////////////////
# HELPERS
# ///////////////////////////////////////////////////////////////


def tick(day, clock, bid):
    return f"{day:%Y.%m.%d} {clock};{bid + 0.3:.3f};{bid:.3f};0.00012;0.00012"


def export(folder, first=FIRST, last=LAST):
    """Two ticks a day on a wave around 2,000 USD, framed by one tick on each side."""
    days = [first + timedelta(days=n) for n in range((last - first).days + 1)]
    lines = [tick(first - timedelta(days=1), "23:59:59.000", 2000)]
    for i, day in enumerate(days):
        lines.append(tick(day, "00:00:00.500", 2000 + 20 * math.sin(i / 5)))
        lines.append(tick(day, "23:59:00.000", 2000 + 20 * math.sin((i + 0.5) / 5)))
    lines.append(tick(last + timedelta(days=1), "00:00:00.000", 2000))
    folder.mkdir(exist_ok=True)
    (folder / "export.csv").write_text(
        "\n".join([HEADER, *lines, ""]), encoding="ascii"
    )


@pytest.fixture(autouse=True)
def wide(monkeypatch):
    """Rich wraps at 80 columns outside a terminal; keep each line whole."""
    monkeypatch.setenv("COLUMNS", "200")


@pytest.fixture
def home(monkeypatch, tmp_path):
    """A data home with the exported quarter imported."""
    monkeypatch.setenv("TTF_DATA_HOME", str(tmp_path))
    export(tmp_path / "jforex")
    result = runner.invoke(app, ["data", "import", "jforex"])
    assert result.exit_code == 0, result.output
    return tmp_path


# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


def test_import_fills_the_tick_scope_of_the_data_home(home):
    assert (home / "XAUUSD" / "ticks.lock").exists()
    assert not (home / "jforex" / "export.csv").exists()
    assert (home / "XAUUSD" / "daily" / "2024.parquet").exists()


def test_rejected_export_exits_with_an_error(tmp_path):
    (tmp_path / "export.csv").write_text(
        f"{HEADER}\n2024.01.02 00:00:01.000;100,004;100,001;0,00012;0,00012\n",
        encoding="ascii",
    )
    store = tmp_path / "store"
    arguments = [
        "data",
        "import",
        "jforex",
        "--exports",
        str(tmp_path),
        "--store",
        str(store),
    ]
    result = runner.invoke(app, arguments)
    assert result.exit_code == 1
    assert "malformed" in result.output


@pytest.mark.usefixtures("home")
def test_status_reports_the_period_and_its_gaps():
    result = runner.invoke(app, ["data", "status"])
    assert result.exit_code == 0, result.output
    assert "2024-01-01 to 2024-03-31" in result.output
    assert "missing days  0" in result.output
    status = json.loads(runner.invoke(app, ["data", "status", "--json"]).output)
    assert status["days"] == status["sessions"] == 91


def test_verify_finds_a_damaged_day(home):
    assert runner.invoke(app, ["data", "verify"]).exit_code == 0
    path = home / "XAUUSD" / "ticks" / "2024" / "02" / "10.parquet"
    pl.read_parquet(path).head(1).write_parquet(path)
    result = runner.invoke(app, ["data", "verify"])
    assert result.exit_code == 1
    assert "2024-02-10  1 ticks, 2 pinned" in result.output


def test_backtest_without_arguments_shows_its_help():
    result = runner.invoke(app, ["backtest"])
    assert result.exit_code in {0, 2}  # click's no_args_is_help exit code varies
    assert "Backtest a strategy on the local store" in result.output
    assert "Missing argument" not in result.output


def test_strategies_lists_the_parameters():
    result = runner.invoke(app, ["strategies"])
    assert result.exit_code == 0
    assert "mean-reversion  window=20, entry=2" in result.output


@pytest.mark.usefixtures("home")
def test_backtest_reports_the_strategy_and_one_ounce():
    arguments = ["backtest", "moving-average", "-p", "window=5"]
    period = ["--from", "2024-02-01", "--to", "2024-03-31"]
    report = json.loads(runner.invoke(app, [*arguments, *period, "--json"]).output)
    assert report["parameters"] == {"window": 5}
    assert report["period"] == {
        "from": "2024-02-01",
        "to": "2024-03-31",
        "sessions": 60,
    }
    assert report["strategy_metrics"]["round_trips"] > 0
    assert report["one_ounce_metrics"]["round_trips"] == 1
    text = runner.invoke(app, [*arguments, *period, "--journal"]).output
    assert "2024-03-31  liquidation" in text or "  sell " in text
    assert "moving_average_5" in text


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        (["backtest", "nope"], "Unknown strategy"),
        (["backtest", "mean-reversion", "-p", "win=3"], "no parameter 'win'"),
        (
            ["backtest", "buy-and-hold", "--spread", "abc"],
            "neither 'measured' nor a number",
        ),
    ],
)
@pytest.mark.usefixtures("home")
def test_backtest_rejects_bad_input(arguments, message):
    result = runner.invoke(
        app, [*arguments, "--from", "2024-02-01", "--to", "2024-03-31"]
    )
    assert result.exit_code == 1
    assert message in result.output


@pytest.mark.usefixtures("home")
def test_backtest_outside_the_store_is_an_error():
    period = ["--from", "2023-06-01", "--to", "2024-03-31"]
    result = runner.invoke(app, ["backtest", "buy-and-hold", *period])
    assert result.exit_code == 1
    assert "ttf data status" in result.output
