"""Local folder of the market data, outside any repository."""

import os
from pathlib import Path

__all__ = ["data_home"]


def data_home() -> Path:
    """`$TTF_DATA_HOME` when set, otherwise `~/.the-trading-framework`."""
    if folder := os.environ.get("TTF_DATA_HOME"):
        return Path(folder)
    return Path.home() / ".the-trading-framework"
