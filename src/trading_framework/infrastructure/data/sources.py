"""Declared data sources, loaded from sources.toml."""

import tomllib
from importlib.resources import files
from typing import Any

__all__ = ["SOURCES", "source_for"]

SOURCES: dict[str, dict[str, Any]] = tomllib.loads(
    files(__package__).joinpath("sources.toml").read_text(encoding="utf-8")
)


def source_for(kind: str, year: int) -> dict[str, Any]:
    for source in SOURCES.values():
        if (source["format"], source["year"]) == (kind, year):
            return source
    raise ValueError(f"No {kind} source declared for {year}")
