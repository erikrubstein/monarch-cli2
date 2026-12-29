from __future__ import annotations

from typing import Annotated

import typer

from monarch_cli import __version__
from monarch_cli.groups import (
    accounts,
    auth,
    budget,
    cashflow,
    categories,
    goals,
    household,
    investments,
    merchants,
    receipts,
    recurring,
    recurring_legacy,
    reports,
    tags,
    transactions,
)
from monarch_cli.theme import configure_typer_help_styles, console

configure_typer_help_styles()

app = typer.Typer(
    help="Command line interface for Monarch Money.",
    no_args_is_help=True,
    rich_markup_mode="rich",
)
app.add_typer(auth.app, name="auth")
app.add_typer(accounts.app, name="accounts")
app.add_typer(transactions.app, name="transactions")
app.add_typer(receipts.app, name="receipts")
app.add_typer(cashflow.app, name="cashflow")
app.add_typer(reports.app, name="reports")
app.add_typer(merchants.app, name="merchants")
app.add_typer(tags.app, name="tags")
app.add_typer(household.app, name="household")
app.add_typer(categories.app, name="categories")
app.add_typer(recurring.app, name="recurring")
app.add_typer(recurring_legacy.app, name="recurring-legacy")
app.add_typer(investments.app, name="investments")
app.add_typer(goals.app, name="goals")
app.add_typer(budget.app, name="budget")


def version_callback(value: bool) -> None:
    if value:
        console.print(f"[accent]monarch[/accent] {__version__}")
        raise typer.Exit()


@app.callback()
def callback(
    version: Annotated[
        bool | None,
        typer.Option(
            "--version",
            callback=version_callback,
            help="Show the CLI version.",
            is_eager=True,
        ),
    ] = None,
) -> None:
    """Command line interface for Monarch Money."""


def main() -> None:
    app()
