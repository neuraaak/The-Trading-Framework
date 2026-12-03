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


def export(folder, first=FIRST, last=LAST, times=("00:00:00.500", "23:59:00.000")):
    """Ticks at `times` each day on a wave around 2,000 USD, framed by one tick on
    each side.
    """
    days = [first + timedelta(days=n) for n in range((last - first).days + 1)]
    lines = [tick(first - timedelta(days=1), "23:59:59.000", 2000)]
    for i, day in enumerate(days):
        for k, at in enumerate(times):
            wave = 2000 + 20 * math.sin((i + k / len(times)) / 5)
            lines.append(tick(day, at, wave))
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


@pytest.mark.usefixtures("home")
def test_backtest_applies_the_risk_limits_to_the_strategy_only():
    arguments = [
        "backtest",
        "buy-and-hold",
        "--from",
        "2024-02-01",
        "--to",
        "2024-03-31",
    ]
    limits = ["--stop-loss", "0.0001", "--take-profit", "0.0001"]
    report = json.loads(
        runner.invoke(app, [*arguments, *limits, "--json", "--journal"]).output
    )
    assert report["risk_limits"] == {"stop_loss": "0.0001", "take_profit": "0.0001"}
    reasons = {line.get("risk") for line in report["journal"]} - {None}
    assert reasons <= {"stop-loss", "take-profit"}
    assert reasons  # a 0.01 % limit is crossed within two months
    assert report["one_ounce_metrics"]["round_trips"] == 1
    text = runner.invoke(app, [*arguments, *limits, "--journal"]).output
    assert "risk" in text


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


@pytest.fixture(scope="module")
def two_years(tmp_path_factory):
    """`--store` of a store holding 2023 and 2024: one training year, one test year.

    Built once for the module: importing two years of days takes a while.
    """
    folder = tmp_path_factory.mktemp("two-years")
    export(folder / "jforex", date(2023, 1, 1), date(2024, 12, 31))
    store = folder / "XAUUSD"
    imported = ["data", "import", "jforex", "--exports", str(folder / "jforex")]
    assert runner.invoke(app, [*imported, "--store", str(store)]).exit_code == 0
    return ["--store", str(store)]


def test_walk_forward_of_a_fixed_strategy(two_years):
    arguments = ["walk-forward", "moving-average", "-p", "window=5"]
    years = ["--from-year", "2024", "--to-year", "2024", *two_years]
    report = json.loads(runner.invoke(app, [*arguments, *years, "--json"]).output)
    assert [fold["year"] for fold in report["scenarios"]["main"]["folds"]] == [2024]
    assert report["met"]["S8"] is None  # nothing fitted
    assert report["verdict"] in {"pass", "fail", "inconclusive"}
    text = runner.invoke(app, [*arguments, *years]).output
    assert "Folds at main costs" in text
    assert "Verdict" in text


def test_walk_forward_of_a_grid_selects_and_measures_s8(two_years):
    arguments = ["walk-forward", "moving-average", "-p", "window=3,5"]
    years = ["--from-year", "2024", "--to-year", "2024", *two_years]
    report = json.loads(runner.invoke(app, [*arguments, *years, "--json"]).output)
    assert report["grid"] == [{"window": 3}, {"window": 5}]
    [fold] = report["scenarios"]["main"]["folds"]
    assert fold["selected"] in {"window=3", "window=5", "flat: no eligible candidate"}
    assert "S8_test_over_training" in report["scenarios"]["main"]["criteria"]
    assert "Selected" in runner.invoke(app, [*arguments, *years]).output


@pytest.mark.parametrize(
    ("years", "message"),
    [
        (["--from-year", "2024", "--to-year", "2023"], "comes before"),
        (["--from-year", "2023", "--to-year", "2024"], "beyond the store"),
    ],
)
def test_walk_forward_rejects_folds_outside_the_store(two_years, years, message):
    result = runner.invoke(app, ["walk-forward", "buy-and-hold", *years, *two_years])
    assert result.exit_code == 1
    assert message in result.output


@pytest.mark.usefixtures("home")
def test_backtest_rejects_a_grid():
    period = ["--from", "2024-02-01", "--to", "2024-03-31"]
    result = runner.invoke(
        app, ["backtest", "moving-average", "-p", "window=3,5", *period]
    )
    assert result.exit_code == 1
    assert "grid is for walk-forward" in result.output


def test_backtest_on_four_hour_bars_holds_nothing_overnight(monkeypatch, tmp_path):
    # A daily pause from 22:00 to 23:00, so that each day ends a session.
    monkeypatch.setenv("TTF_DATA_HOME", str(tmp_path))
    export(tmp_path / "jforex", times=("00:00:00.500", "21:59:00.000", "23:00:00.000"))
    assert runner.invoke(app, ["data", "import", "jforex"]).exit_code == 0
    arguments = [
        "backtest",
        "buy-and-hold",
        "--from",
        "2024-02-01",
        "--to",
        "2024-03-31",
    ]
    options = ["--horizon", "h4", "--flat-overnight", "--json", "--journal"]
    report = json.loads(runner.invoke(app, [*arguments, *options]).output)
    assert report["horizon"] == "h4"
    assert report["risk_limits"] == {"flat_overnight": True}
    assert report["period"]["bars"] > report["period"]["sessions"]
    assert "max_drawdown_bars_pct" in report["strategy_metrics"]
    closes = [line for line in report["journal"] if line["session_close"]]
    assert all(float(line["position"]) == 0 for line in closes)
    assert float(report["strategy_metrics"]["financing_usd"]) == 0


@pytest.fixture(scope="module")
def two_years_with_pause(tmp_path_factory):
    """`--store` of 2023 and 2024 with a daily pause, so that each day ends a session."""
    folder = tmp_path_factory.mktemp("two-years-pause")
    times = ("00:00:00.500", "21:59:00.000", "23:00:00.000")
    export(folder / "jforex", date(2023, 1, 1), date(2024, 12, 31), times)
    store = folder / "XAUUSD"
    imported = ["data", "import", "jforex", "--exports", str(folder / "jforex")]
    assert runner.invoke(app, [*imported, "--store", str(store)]).exit_code == 0
    return ["--store", str(store)]


def test_walk_forward_on_four_hour_bars_flat_overnight(two_years_with_pause):
    arguments = ["walk-forward", "mean-reversion", "-p", "window=3,5", "-p", "entry=1"]
    years = ["--from-year", "2024", "--to-year", "2024", *two_years_with_pause]
    options = ["--horizon", "h4", "--flat-overnight", "--json"]
    result = runner.invoke(app, [*arguments, *years, *options])
    report = json.loads(result.output)
    assert report["horizon"] == "h4"
    assert report["flat_overnight"] is True
    [fold] = report["scenarios"]["main"]["folds"]
    assert float(fold["strategy"]["financing_usd"]) == 0  # nothing held overnight
    assert float(fold["one_ounce"]["financing_usd"]) > 0  # the reference holds on
    assert (
        "flat overnight"
        in runner.invoke(
            app, [*arguments, *years, "--horizon", "h4", "--flat-overnight"]
        ).output
    )


REPORTED = [
    "backtest",
    "mean-reversion",
    "-p",
    "window=5",
    "-p",
    "entry=0.5",
    "--stop-loss",
    "0.01",
    "--from",
    "2024-02-01",
    "--to",
    "2024-03-31",
    "--json",
]


@pytest.mark.usefixtures("home")
def test_report_command_writes_a_page_next_to_the_json(tmp_path):
    result = runner.invoke(app, [*REPORTED, "--journal"])
    assert result.exit_code == 0, result.output
    source = tmp_path / "run.json"
    source.write_text(result.output, encoding="utf-16")  # a PowerShell redirect
    result = runner.invoke(app, ["report", str(source)])
    assert result.exit_code == 0, result.output
    page = (tmp_path / "run.html").read_text(encoding="utf-8")
    assert page.startswith("<!doctype html>")
    assert page.count("<svg") == 3
    assert "stop-loss" in page


@pytest.mark.usefixtures("home")
def test_report_command_reads_stdin(tmp_path):
    report = runner.invoke(app, REPORTED).output
    target = tmp_path / "out.html"
    result = runner.invoke(app, ["report", "-", "-o", str(target)], input=report)
    assert result.exit_code == 0, result.output
    assert "add --journal" in result.output
    assert "<svg" not in target.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("content", "arguments", "message"),
    [
        ("{", [], "Expecting"),
        ('{"scenarios": {}}', [], "not an output of `ttf backtest --json`"),
        (None, ["-"], "--output is required"),
    ],
)
def test_report_command_rejects_bad_input(tmp_path, content, arguments, message):
    source = tmp_path / "bad.json"
    if content is not None:
        source.write_text(content, encoding="utf-8")
    result = runner.invoke(app, ["report", *(arguments or [str(source)])])
    assert result.exit_code == 1
    assert message in result.output
