from __future__ import annotations

import json
from unittest.mock import Mock

import pytest
from monarch_api import (
    RecurringFilter,
    RecurringFrequency,
    RecurringStream,
    RecurringSummary,
    RecurringSummaryBucket,
    RecurringType,
)
from typer.testing import CliRunner

from monarch_cli.app import app
from monarch_cli.groups import recurring
from monarch_cli.groups.recurring import ActiveState, _active_value

runner = CliRunner()


def test_recurring_list_passes_filters(monkeypatch, tmp_path) -> None:
    session_path = _write_session(tmp_path)
    captured: dict[str, object] = {}

    def fake_list_recurring_streams(
        session, *, filters=None, include_inactive=False, include_transfers=True
    ):
        captured["filters"] = filters
        captured["include_inactive"] = include_inactive
        captured["include_transfers"] = include_transfers
        return [RecurringStream(id="recurring-123", name="Gym", amount=50.0)]

    monkeypatch.setattr(
        "monarch_cli.groups.recurring.list_recurring_streams",
        fake_list_recurring_streams,
    )

    result = runner.invoke(
        app,
        [
            "recurring",
            "list",
            "--session-path",
            str(session_path),
            "--account-id",
            "account-123",
            "--frequency",
            "monthly",
            "--type",
            "expense",
            "--needs-review",
            "false",
            "--include-inactive",
            "--exclude-transfers",
        ],
    )

    assert result.exit_code == 0
    assert "Gym" in result.output
    assert captured["filters"] == RecurringFilter(
        account_ids=["account-123"],
        frequencies=[RecurringFrequency.MONTHLY],
        recurring_types=[RecurringType.EXPENSE],
        needs_review=False,
    )
    assert captured["include_inactive"] is True
    assert captured["include_transfers"] is False


def test_recurring_summary_renders_buckets(monkeypatch, tmp_path) -> None:
    session_path = _write_session(tmp_path)

    def fake_get_recurring_summary(
        session,
        start_date,
        end_date,
        *,
        filters=None,
        include_inactive=False,
        include_transfers=True,
    ):
        return RecurringSummary(
            expense=RecurringSummaryBucket(completed=10, remaining=20, total=30, count=2),
            income=RecurringSummaryBucket(completed=100, remaining=0, total=100, count=1),
            credit_card=RecurringSummaryBucket(),
            transfer=RecurringSummaryBucket(),
        )

    monkeypatch.setattr(
        "monarch_cli.groups.recurring.get_recurring_summary",
        fake_get_recurring_summary,
    )

    result = runner.invoke(
        app,
        ["recurring", "summary", "2026-01-01", "2026-01-31", "--session-path", str(session_path)],
    )

    assert result.exit_code == 0
    assert "expense" in result.output
    assert "transfer" in result.output
    assert "$30.00" in result.output


def test_recurring_remove_respects_confirmation(monkeypatch, tmp_path) -> None:
    session_path = _write_session(tmp_path)
    called = False

    def fake_remove_recurring_stream(session, recurring_id):
        nonlocal called
        called = True
        return True

    monkeypatch.setattr(
        "monarch_cli.groups.recurring.remove_recurring_stream",
        fake_remove_recurring_stream,
    )

    result = runner.invoke(
        app,
        ["recurring", "remove", "recurring-123", "--session-path", str(session_path)],
        input="n\n",
    )

    assert result.exit_code == 0
    assert "left unchanged" in result.output
    assert called is False


def test_active_value_maps_state() -> None:
    assert _active_value(ActiveState.ENABLED) is True
    assert _active_value(ActiveState.DISABLED) is False
    assert _active_value(None) is None


def _write_session(tmp_path):
    session_path = tmp_path / "session.json"
    session_path.write_text(
        """
        {
          "token": "token-123",
          "token_expiration": null,
          "user_id": "user-123",
          "email": "person@example.com"
        }
        """,
        encoding="utf-8",
    )
    return session_path


def test_create_custom_schedule_and_edit_stream(monkeypatch, tmp_path) -> None:
    path = str(_write_session(tmp_path))
    stream = RecurringStream(id="new-id", name="Gym", is_active=True, is_new=True)
    create = Mock(return_value=stream)
    edit = Mock(return_value=stream)
    monkeypatch.setattr(recurring, "create_recurring_stream", create)
    monkeypatch.setattr(recurring, "update_recurring_stream", edit)
    result = runner.invoke(
        app,
        [
            "recurring",
            "create",
            "merchant",
            "--amount",
            "-42",
            "--next-date",
            "2026-01-02",
            "--cadence-unit",
            "week",
            "--cadence-interval",
            "3",
            "--transaction-id",
            "first",
            "--transaction-id",
            "second",
            "--session-path",
            path,
            "--json",
        ],
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["needs_review"] is True
    assert create.call_args.kwargs == {
        "amount": -42,
        "next_date": "2026-01-02",
        "frequency": None,
        "cadence_unit": "week",
        "cadence_interval": 3,
        "name": None,
        "transaction_ids": ["first", "second"],
        "is_active": True,
    }
    result = runner.invoke(
        app,
        [
            "recurring",
            "update",
            "old-id",
            "--frequency",
            "biweekly",
            "--active",
            "disabled",
            "--session-path",
            path,
            "--json",
        ],
    )
    assert json.loads(result.output)["id"] == "new-id"
    assert edit.call_args.kwargs["is_active"] is False
    assert edit.call_args.kwargs["frequency"] == "biweekly"


@pytest.mark.parametrize(
    "action, function, args",
    [
        ("skip", "skip_recurring_occurrence", ["stream", "2026-01-02"]),
        ("unskip", "unskip_recurring_occurrence", ["stream", "2026-01-02"]),
        ("confirm", "confirm_recurring_stream", ["stream"]),
    ],
)
def test_stream_actions(monkeypatch, tmp_path, action, function, args) -> None:
    change = Mock(return_value=True)
    monkeypatch.setattr(recurring, function, change)
    result = runner.invoke(
        app,
        [
            "recurring",
            action,
            *args,
            "--session-path",
            str(_write_session(tmp_path)),
        ],
    )
    assert result.exit_code == 0, result.output
    assert change.call_args.args[1:] == tuple(args)
