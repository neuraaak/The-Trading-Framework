# ///////////////////////////////////////////////////////////////
# TEST_REPLAYS
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Archived experiments must replay identically and keep a current manifest."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

# Third-party
import pytest

# Experiments (experiments/ is a folder of scripts, not a package)
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
import runner  # noqa: E402

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

NAMES = list(runner.EXPERIMENTS)


# ///////////////////////////////////////////////////////////////
# HELPERS
# ///////////////////////////////////////////////////////////////


def skip_without_ticks(name):
    if (
        "ticks" in runner.EXPERIMENTS[name]
        and not runner.lock_of(runner.TICKS).exists()
    ):
        pytest.skip("tick store missing, run `ttf data import jforex`")


# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


@pytest.mark.integration
@pytest.mark.parametrize("name", NAMES)
def test_identical_replay(name):
    sources = runner.EXPERIMENTS[name]["sources"]
    missing = [
        runner.SOURCES[s]["file"]
        for s in sources
        if not (runner.DATA / runner.SOURCES[s]["file"]).exists()
    ]
    if missing:
        pytest.skip(f"data missing, run `uv run poe data`: {', '.join(missing)}")
    skip_without_ticks(name)
    archive = runner.ARCHIVES / runner.EXPERIMENTS[name]["archive"]
    assert runner.replay(name) == archive.read_text(encoding="utf-8")


@pytest.mark.parametrize("name", NAMES)
def test_manifest_is_current(name):
    """Script, arguments, data and archive as recorded; the context may differ."""
    skip_without_ticks(name)
    path = runner.HERE / "manifests" / f"{name}.json"
    recorded = json.loads(path.read_text(encoding="utf-8"))
    current = runner.manifest(name)
    recorded.pop("recorded_with")
    current.pop("recorded_with")
    assert recorded == current


def test_pinned_ticks_cover_the_period_only(tmp_path):
    lock = tmp_path / "ticks.lock"
    lines = ["2020-01-01 0 aa\n", "2020-01-02 5 bb\n", "2020-01-03 7 cc\n"]
    lock.write_text("# header\n" + "".join(lines), encoding="utf-8")
    pinned = runner.pinned_ticks(lock, date(2020, 1, 2), date(2020, 1, 3))
    assert pinned == {
        "from": "2020-01-02",
        "to": "2020-01-03",
        "days": 2,
        "lock_sha256": hashlib.sha256("".join(lines[1:]).encode()).hexdigest(),
    }
