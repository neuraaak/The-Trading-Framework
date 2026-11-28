"""Archived workstreams must replay identically."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / ".tmp" / "dukascopy"
CSV_2024 = DATA / "XAUUSD_2024_daily_ohlcv.csv"
CSV_2025 = DATA / "XAUUSD_2025_daily_ohlcv.csv"

REPLAYS = [
    ("first_backtest.py", [CSV_2024], "first-backtest-result.json"),
    (
        "first_backtest.py",
        [CSV_2024, "--evaluation", "2024-03-11", "--end", "2024-12-31"],
        "continuous-backtest-2024.json",
    ),
    ("backtest_2025.py", [CSV_2024, CSV_2025], "continuous-backtest-2025.json"),
    ("shifts_2025.py", [CSV_2024, CSV_2025], "shifts-2025.csv"),
    ("shifts_2020_2023.py", [DATA], "shifts-2020-2023.csv"),
    ("cost_sensitivity.py", [CSV_2024, CSV_2025], "cost-sensitivity.csv"),
    (
        "walk_forward.py",
        [DATA, ROOT / "docs" / "workstreams" / "continuous-backtest-2025.json"],
        "walk-forward.json",
    ),
]


@pytest.mark.integration
@pytest.mark.skipif(
    not (CSV_2025.exists() and (ROOT / "scripts").is_dir()),
    reason="local data or workstream scripts missing (.tmp/, scripts/)",
)
@pytest.mark.parametrize(("script", "arguments", "archive"), REPLAYS)
def test_identical_replay(script, arguments, archive):
    output = subprocess.run(
        [sys.executable, ROOT / "scripts" / script, *map(str, arguments)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout
    expected = (ROOT / "docs" / "workstreams" / archive).read_text(encoding="utf-8")
    if archive.endswith(".json"):
        assert json.loads(output) == json.loads(expected)
    else:
        assert output.splitlines() == expected.splitlines()
