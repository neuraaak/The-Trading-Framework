# ///////////////////////////////////////////////////////////////
# TEST_REPLAYS
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Archived experiments must replay identically and keep a current manifest."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import json
import sys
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
    archive = runner.ARCHIVES / runner.EXPERIMENTS[name]["archive"]
    assert runner.replay(name) == archive.read_text(encoding="utf-8")


@pytest.mark.parametrize("name", NAMES)
def test_manifest_is_current(name):
    """Script, arguments, data and archive as recorded; the context may differ."""
    path = runner.HERE / "manifests" / f"{name}.json"
    recorded = json.loads(path.read_text(encoding="utf-8"))
    current = runner.manifest(name)
    recorded.pop("recorded_with")
    current.pop("recorded_with")
    assert recorded == current
