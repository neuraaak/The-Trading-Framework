# ///////////////////////////////////////////////////////////////
# CLI - Command line of The Trading Framework, for the tasks of its users
# Project: the-trading-framework
# ///////////////////////////////////////////////////////////////

"""Command line of The Trading Framework, for the tasks of its users."""

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library
import sys
from pathlib import Path
from typing import Annotated

# Third-party
import polars as pl
import typer

# Local
from trading_framework.infrastructure.data.home import data_home
from trading_framework.infrastructure.data.jforex import import_exports, lock_of

# ///////////////////////////////////////////////////////////////
# COMMAND GROUPS
# ///////////////////////////////////////////////////////////////

app = typer.Typer(no_args_is_help=True, add_completion=False, help=__doc__)
ticks = typer.Typer(no_args_is_help=True, help="XAU/USD tick data.")
app.add_typer(ticks, name="ticks")


# ///////////////////////////////////////////////////////////////
# COMMANDS
# ///////////////////////////////////////////////////////////////


@ticks.command("import")
def import_ticks(
    exports: Annotated[
        Path | None,
        typer.Option(
            help="Folder of the JForex CSV exports.", show_default="<data home>/jforex"
        ),
    ] = None,
    store: Annotated[
        Path | None,
        typer.Option(help="Parquet store.", show_default="<data home>/XAUUSD"),
    ] = None,
) -> None:
    """Import the JForex tick exports into the local store, pinned in its lock.

    The data home is ~/.the-trading-framework, or $TTF_DATA_HOME.
    """
    exports = exports or data_home() / "jforex"
    store = store or data_home() / "XAUUSD"
    try:
        report = import_exports(sorted(exports.glob("*.csv")), store, lock_of(store))
    except (OSError, ValueError, pl.exceptions.PolarsError) as error:
        print(error, file=sys.stderr)
        raise typer.Exit(1) from error
    for status, days in report.items():
        print(f"{status}: {len(days)} days", *(f"  {day}" for day in days), sep="\n")


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////

__all__ = ["app"]
