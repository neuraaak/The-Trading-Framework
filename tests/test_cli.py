# ///////////////////////////////////////////////////////////////
# TEST_CLI - Command line: `ttf ticks import` wires the JForex import to the data home
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Command line: `ttf ticks import` wires the JForex import to the data home."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Third-party
from typer.testing import CliRunner

# Local
from trading_framework.cli import app
from trading_framework.infrastructure.data.jforex import HEADER

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

# Day 2 is framed by a tick on day 1 and one on day 3: only day 2 is complete.
LINES = [
    "2024.01.01 23:59:59.000;100.002;100.000;0.00012;0.00012",
    "2024.01.02 00:00:00.100;100.004;100.001;0.00012;0.00036",
    "2024.01.03 00:00:00.000;99.000;98.990;0.00012;0.00012",
]

runner = CliRunner()


# ///////////////////////////////////////////////////////////////
# HELPERS
# ///////////////////////////////////////////////////////////////


def export(folder, lines):
    folder.mkdir(exist_ok=True)
    (folder / "export.csv").write_text(
        "\n".join([HEADER, *lines, ""]), encoding="ascii"
    )


# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


def test_imports_into_the_data_home(monkeypatch, tmp_path):
    monkeypatch.setenv("TTF_DATA_HOME", str(tmp_path))
    export(tmp_path / "jforex", LINES)
    result = runner.invoke(app, ["ticks", "import"])
    assert result.exit_code == 0, result.output
    assert "imported: 1 days\n  2024-01-02" in result.output
    assert (tmp_path / "XAUUSD" / "ticks.lock").exists()


def test_rejected_export_exits_with_an_error(tmp_path):
    export(tmp_path, ["2024.01.02 00:00:01.000;100,004;100,001;0,00012;0,00012"])
    store = tmp_path / "store"
    result = runner.invoke(
        app, ["ticks", "import", "--exports", str(tmp_path), "--store", str(store)]
    )
    assert result.exit_code == 1
    assert "malformed" in result.output
