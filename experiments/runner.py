# ///////////////////////////////////////////////////////////////
# EXPERIMENTS/RUNNER
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Replay the archived experiments, then rewrite each archive and its manifest."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import hashlib
import json
import platform
import subprocess
import sys
import tomllib
from datetime import date
from pathlib import Path
from typing import Any

# Local
from trading_framework import __version__
from trading_framework.infrastructure.data.home import data_home
from trading_framework.infrastructure.data.jforex import load_lock, lock_of
from trading_framework.infrastructure.data.sources import SOURCES

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / ".tmp" / "dukascopy"
TICKS = data_home() / "XAUUSD"
ARCHIVES = ROOT / "docs" / "workstreams"
EXPERIMENTS: dict[str, dict[str, Any]] = tomllib.loads(
    (HERE / "experiments.toml").read_text(encoding="utf-8")
)


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pinned_ticks(lock: Path, start: date, end: date) -> dict[str, Any]:
    """The tick days an experiment reads, pinned by their lines in the store lock."""
    lines = [
        f"{day} {count} {fingerprint}\n"
        for day, (count, fingerprint) in sorted(load_lock(lock).items())
        if start <= day <= end
    ]
    return {
        "from": start.isoformat(),
        "to": end.isoformat(),
        "days": len(lines),
        "lock_sha256": hashlib.sha256("".join(lines).encode()).hexdigest(),
    }


def replay(name: str) -> str:
    """Output of the experiment's script, with LF line endings."""
    experiment = EXPERIMENTS[name]
    arguments = [
        argument.format(
            data=DATA, archives=ARCHIVES, ticks=TICKS, seed=experiment.get("seed")
        )
        for argument in experiment["arguments"]
    ]
    return subprocess.run(
        [sys.executable, HERE / experiment["script"], *arguments],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout


def manifest(name: str) -> dict[str, Any]:
    """What reproduces the experiment (docs/product/validation.md), and the context it ran in.

    The script pins the strategy, its parameters, the periods and the costs; the
    seed stays empty for a deterministic experiment.
    """
    experiment = EXPERIMENTS[name]
    return {
        "experiment": name,
        "workstream": f"docs/workstreams/{experiment['workstream']}",
        "script": {
            "path": f"experiments/{experiment['script']}",
            "sha256": sha256(HERE / experiment["script"]),
        },
        "arguments": experiment["arguments"],
        "data": {
            SOURCES[source]["file"]: SOURCES[source]["sha256"]
            for source in experiment["sources"]
        },
        **(
            {"ticks": pinned_ticks(lock_of(TICKS), *experiment["ticks"])}
            if "ticks" in experiment
            else {}
        ),
        "seed": experiment.get("seed"),
        "archive": {
            "path": f"docs/workstreams/{experiment['archive']}",
            "sha256": sha256(ARCHIVES / experiment["archive"]),
        },
        "recorded_with": {
            "framework_version": __version__,
            "python": platform.python_version(),
            "uv_lock_sha256": sha256(ROOT / "uv.lock"),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", help="experiments to replay (all)")
    # In file order: an experiment may read the archive of an earlier one.
    names = parser.parse_args().names or list(EXPERIMENTS)
    if unknown := set(names) - set(EXPERIMENTS):
        parser.error(f"unknown experiments: {', '.join(sorted(unknown))}")
    for name in names:
        archive = ARCHIVES / EXPERIMENTS[name]["archive"]
        archive.write_text(replay(name), encoding="utf-8", newline="\n")
        path = HERE / "manifests" / f"{name}.json"
        text = json.dumps(manifest(name), indent=2) + "\n"
        path.write_text(text, encoding="utf-8", newline="\n")
        print(f"{name}: {archive.relative_to(ROOT).as_posix()}")


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
