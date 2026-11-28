# ///////////////////////////////////////////////////////////////
# DEV/UPDATE_VERSION
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Sync src/trading_framework/_version.py from pyproject.toml [project].version."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import re
import sys
import tomllib
from pathlib import Path

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

ROOT = Path(__file__).resolve().parents[2]


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def main() -> None:
    try:
        with (ROOT / "pyproject.toml").open("rb") as f:
            version = tomllib.load(f)["project"]["version"]
        path = ROOT / "src" / "trading_framework" / "_version.py"
        content = path.read_text(encoding="utf-8")
    except (FileNotFoundError, KeyError) as error:
        sys.exit(f"Version sync failed: {error}")
    updated = re.sub(
        r'(__version__\s*=\s*)["\'][^"\']+["\']', rf'\g<1>"{version}"', content
    )
    if updated != content:
        path.write_text(updated, encoding="utf-8", newline="\n")
        print(f"_version.py updated to {version}")


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
