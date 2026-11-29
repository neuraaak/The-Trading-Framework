# ///////////////////////////////////////////////////////////////
# DATA/COLLECT
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Download the declared sources and check their fingerprint before keeping them."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import argparse
import hashlib
import sys
import urllib.request
from pathlib import Path
from typing import Any

# Local
from trading_framework.infrastructure.data.sources import SOURCES

# ///////////////////////////////////////////////////////////////
# EXCEPTIONS
# ///////////////////////////////////////////////////////////////


class FingerprintMismatch(ValueError):
    """The content does not match the version pinned in sources.toml."""


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def verify(content: bytes, source: dict[str, Any]) -> None:
    fingerprint = hashlib.sha256(content).hexdigest()
    if fingerprint != source["sha256"]:
        raise FingerprintMismatch(
            f"{source['file']}: fingerprint {fingerprint}, expected {source['sha256']}"
        )


def download(source: dict[str, Any], folder: Path) -> Path:
    """Ensure the pinned version is present; a diverging local file is an error."""
    target = folder / source["file"]
    if target.exists():
        verify(target.read_bytes(), source)
        return target
    if not source["url"].startswith("https://"):
        raise ValueError(f"Non-HTTPS URL for {source['file']}")
    # HTTPS scheme checked above: neither file: nor a custom scheme.
    headers = {"User-Agent": "the-trading-framework"}
    request = urllib.request.Request(source["url"], headers=headers)  # noqa: S310
    with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310
        content = response.read()
    verify(content, source)
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    partial.write_bytes(content)
    partial.replace(target)
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="for example .tmp/dukascopy")
    parser.add_argument("sources", nargs="*", help="all by default")
    args = parser.parse_args()
    if unknown := set(args.sources) - SOURCES.keys():
        parser.error(f"unknown sources: {', '.join(sorted(unknown))}")
    errors = 0
    for name in args.sources or SOURCES:
        try:
            print(f"{name}: {download(SOURCES[name], args.folder)}")
        except (OSError, ValueError) as error:
            errors += 1
            print(f"{name}: {error}", file=sys.stderr)
    sys.exit(1 if errors else 0)


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["FingerprintMismatch", "download", "verify"]


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////

if __name__ == "__main__":
    main()
