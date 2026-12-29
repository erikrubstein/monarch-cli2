import inspect
from dataclasses import fields

import monarch_api as api
from typer.main import get_command

from monarch_cli.app import app


def test_public_workflows_have_commands() -> None:
    groups = get_command(app).commands
    for module in (api, api.recurring_legacy):
        for name, function in inspect.getmembers(module, inspect.isfunction):
            group = function.__module__.split(".")[-1].replace("_", "-")
            # Session management is a CLI workflow, not one command per helper.
            if name not in module.__all__ or group in ("common", "auth"):
                continue
            assert any(
                name in inspect.unwrap(cmd.callback).__code__.co_names
                for cmd in groups[group].commands.values()
            ), f"No {group} command calls {name}"


def test_shared_filter_options_cover_api() -> None:
    groups = get_command(app).commands
    expected = {field.name for field in fields(api.TransactionFilter)}
    for group, command in (
        ("transactions", "list"),
        ("reports", "data"),
        ("reports", "create-saved"),
    ):
        params = groups[group].commands[command].params
        assert expected <= {param.name for param in params}
