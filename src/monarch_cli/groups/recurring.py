from __future__ import annotations

from enum import Enum
from typing import Annotated

import typer
from monarch_api import (
    RecurringFilter,
    RecurringFrequency,
    RecurringOccurrence,
    RecurringStatus,
    RecurringStream,
    RecurringSummary,
    RecurringSummaryBucket,
    RecurringType,
    confirm_recurring_stream,
    create_recurring_stream,
    get_recurring_stream,
    get_recurring_summary,
    list_recurring_occurrences,
    list_recurring_streams,
    list_recurring_transactions,
    remove_recurring_stream,
    skip_recurring_occurrence,
    unskip_recurring_occurrence,
    update_recurring_stream,
)

from monarch_cli.errors import handle_cli_errors, raise_cli_error
from monarch_cli.groups.transactions import print_transaction_rows
from monarch_cli.options import (
    AppendFieldsOption,
    JsonOption,
    OutputFieldsOption,
    RawOption,
    SessionPathOption,
    TrueFalseFilter,
    optional_bool,
)
from monarch_cli.output import (
    format_bool,
    format_money,
    print_key_values,
    print_success,
    print_table,
    print_warning,
    render_json,
)
from monarch_cli.session import require_session

app = typer.Typer(
    help="Manage Recurring 2.0 streams and payments.",
    no_args_is_help=True,
)


class ActiveState(str, Enum):
    ENABLED = "enabled"
    DISABLED = "disabled"


class CadenceUnit(str, Enum):
    WEEK = "week"
    MONTH = "month"


AccountIdsOption = Annotated[
    list[str] | None,
    typer.Option("--account-id", help="Only include this account. Repeatable."),
]
CategoryIdsOption = Annotated[
    list[str] | None,
    typer.Option("--category-id", help="Only include this category. Repeatable."),
]
MerchantIdsOption = Annotated[
    list[str] | None,
    typer.Option("--merchant-id", help="Only include this merchant. Repeatable."),
]
RecurringIdsOption = Annotated[
    list[str] | None,
    typer.Option("--recurring-id", help="Only include this recurring stream. Repeatable."),
]
FrequencyOption = Annotated[
    list[RecurringFrequency] | None,
    typer.Option("--frequency", help="Only include this frequency. Repeatable."),
]
TypeOption = Annotated[
    list[RecurringType] | None,
    typer.Option("--type", help="Only include this type. Repeatable."),
]


StatusOption = Annotated[
    list[RecurringStatus] | None, typer.Option("--status", help="Stream status. Repeatable.")
]
OwnerOption = Annotated[
    list[str] | None, typer.Option("--owner-user-id", help="Owner id. Repeatable.")
]
JointOption = Annotated[TrueFalseFilter | None, typer.Option("--include-jointly-owned")]
InactiveOption = Annotated[bool, typer.Option("--include-inactive")]
TransfersOption = Annotated[bool, typer.Option("--exclude-transfers")]
ScheduleOption = Annotated[
    RecurringFrequency | None,
    typer.Option("--frequency", help="Preset frequency, or supply a custom cadence."),
]
CadenceOption = Annotated[
    CadenceUnit | None, typer.Option("--cadence-unit", help="Unit for a custom schedule.")
]
IntervalOption = Annotated[
    int | None, typer.Option("--cadence-interval", min=1, help="Number of weeks or months.")
]


@app.command("list")
@handle_cli_errors
def list_command(
    session_path: SessionPathOption = None,
    account_ids: AccountIdsOption = None,
    category_ids: CategoryIdsOption = None,
    merchant_ids: MerchantIdsOption = None,
    recurring_ids: RecurringIdsOption = None,
    frequencies: FrequencyOption = None,
    recurring_types: TypeOption = None,
    statuses: StatusOption = None,
    owner_user_ids: OwnerOption = None,
    include_jointly_owned: JointOption = None,
    needs_review: Annotated[TrueFalseFilter | None, typer.Option("--needs-review")] = None,
    include_inactive: InactiveOption = False,
    exclude_transfers: TransfersOption = False,
    json_output: JsonOption = False,
    raw_output: RawOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """List recurring streams."""
    session = require_session(session_path)
    streams = list_recurring_streams(
        session,
        filters=_recurring_filter(
            account_ids=account_ids,
            category_ids=category_ids,
            merchant_ids=merchant_ids,
            recurring_ids=recurring_ids,
            frequencies=frequencies,
            recurring_types=recurring_types,
            statuses=statuses,
            owner_user_ids=owner_user_ids,
            include_jointly_owned=include_jointly_owned,
            needs_review=needs_review,
        ),
        include_inactive=include_inactive,
        include_transfers=not exclude_transfers,
    )
    if json_output:
        render_json(streams, include_raw=raw_output)
        return
    print_table(
        "Recurring Streams",
        _STREAM_COLUMNS,
        (_stream_row(stream) for stream in streams),
        source_rows=streams,
    )


@app.command("get")
@handle_cli_errors
def get_command(
    recurring_id: Annotated[str, typer.Argument(help="Recurring stream id.")],
    session_path: SessionPathOption = None,
    json_output: JsonOption = False,
    raw_output: RawOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Show one recurring stream."""
    session = require_session(session_path)
    stream = get_recurring_stream(
        session,
        recurring_id,
    )
    if stream is None:
        raise_cli_error(f"No recurring stream found for id {recurring_id}.")
    if json_output:
        render_json(stream, include_raw=raw_output)
        return
    print_key_values("Recurring Stream", _stream_details(stream))


@app.command("occurrences")
@handle_cli_errors
def occurrences_command(
    start_date: Annotated[str, typer.Argument(help="Start date, such as 2026-01-01.")],
    end_date: Annotated[str, typer.Argument(help="End date, such as 2026-05-28.")],
    session_path: SessionPathOption = None,
    account_ids: AccountIdsOption = None,
    category_ids: CategoryIdsOption = None,
    merchant_ids: MerchantIdsOption = None,
    recurring_ids: RecurringIdsOption = None,
    frequencies: FrequencyOption = None,
    recurring_types: TypeOption = None,
    statuses: StatusOption = None,
    owner_user_ids: OwnerOption = None,
    include_jointly_owned: JointOption = None,
    needs_review: Annotated[TrueFalseFilter | None, typer.Option("--needs-review")] = None,
    include_inactive: InactiveOption = False,
    exclude_transfers: TransfersOption = False,
    json_output: JsonOption = False,
    raw_output: RawOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """List recurring occurrences."""
    session = require_session(session_path)
    occurrences = list_recurring_occurrences(
        session,
        start_date,
        end_date,
        filters=_recurring_filter(
            account_ids=account_ids,
            category_ids=category_ids,
            merchant_ids=merchant_ids,
            recurring_ids=recurring_ids,
            frequencies=frequencies,
            recurring_types=recurring_types,
            statuses=statuses,
            owner_user_ids=owner_user_ids,
            include_jointly_owned=include_jointly_owned,
            needs_review=needs_review,
        ),
        include_inactive=include_inactive,
        include_transfers=not exclude_transfers,
    )
    if json_output:
        render_json(occurrences, include_raw=raw_output)
        return
    print_table(
        "Recurring Occurrences",
        _OCCURRENCE_COLUMNS,
        (_occurrence_row(item) for item in occurrences),
        source_rows=occurrences,
    )


@app.command("summary")
@handle_cli_errors
def summary_command(
    start_date: Annotated[str, typer.Argument(help="Start date, such as 2026-01-01.")],
    end_date: Annotated[str, typer.Argument(help="End date, such as 2026-05-28.")],
    session_path: SessionPathOption = None,
    account_ids: AccountIdsOption = None,
    category_ids: CategoryIdsOption = None,
    merchant_ids: MerchantIdsOption = None,
    frequencies: FrequencyOption = None,
    recurring_types: TypeOption = None,
    statuses: StatusOption = None,
    owner_user_ids: OwnerOption = None,
    include_jointly_owned: JointOption = None,
    include_inactive: InactiveOption = False,
    exclude_transfers: TransfersOption = False,
    json_output: JsonOption = False,
    raw_output: RawOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Summarize recurring streams."""
    session = require_session(session_path)
    summary = get_recurring_summary(
        session,
        start_date,
        end_date,
        filters=_recurring_filter(
            account_ids=account_ids,
            category_ids=category_ids,
            merchant_ids=merchant_ids,
            frequencies=frequencies,
            recurring_types=recurring_types,
            statuses=statuses,
            owner_user_ids=owner_user_ids,
            include_jointly_owned=include_jointly_owned,
        ),
        include_inactive=include_inactive,
        include_transfers=not exclude_transfers,
    )
    if json_output:
        render_json(summary, include_raw=raw_output)
        return
    print_table("Recurring Summary", _SUMMARY_COLUMNS, _summary_rows(summary))


@app.command("create")
@handle_cli_errors
def create_command(
    merchant_id: Annotated[str, typer.Argument(help="Merchant id.")],
    amount: Annotated[
        float, typer.Option("--amount", help="Signed amount (negative for an expense).")
    ],
    next_date: Annotated[str, typer.Option("--next-date", help="Next payment date (YYYY-MM-DD).")],
    frequency: ScheduleOption = None,
    cadence_unit: CadenceOption = None,
    cadence_interval: IntervalOption = None,
    name: Annotated[str | None, typer.Option("--name")] = None,
    transaction_ids: Annotated[
        list[str] | None, typer.Option("--transaction-id", help="Link a transaction. Repeatable.")
    ] = None,
    session_path: SessionPathOption = None,
    inactive: Annotated[
        bool,
        typer.Option("--inactive", help="Create the recurring stream as inactive."),
    ] = False,
    json_output: JsonOption = False,
    raw_output: RawOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Create a recurring stream for a merchant."""
    session = require_session(session_path)
    stream = create_recurring_stream(
        session,
        merchant_id,
        frequency=frequency,
        transaction_ids=transaction_ids or None,
        amount=amount,
        next_date=next_date,
        name=name,
        cadence_unit=cadence_unit.value if cadence_unit else None,
        cadence_interval=cadence_interval,
        is_active=not inactive,
    )
    if json_output:
        render_json(stream, include_raw=raw_output)
        return
    print_key_values("Recurring Stream Created", _stream_details(stream))


@app.command("update")
@handle_cli_errors
def update_command(
    recurring_id: Annotated[str, typer.Argument(help="Recurring stream id.")],
    session_path: SessionPathOption = None,
    frequency: ScheduleOption = None,
    cadence_unit: CadenceOption = None,
    cadence_interval: IntervalOption = None,
    name: Annotated[str | None, typer.Option("--name")] = None,
    amount: Annotated[
        float | None, typer.Option("--amount", help="Signed recurring amount.")
    ] = None,
    next_date: Annotated[str | None, typer.Option("--next-date", help="Next payment date.")] = None,
    active: Annotated[
        ActiveState | None,
        typer.Option("--active", help="Set whether this recurring stream is active."),
    ] = None,
    json_output: JsonOption = False,
    raw_output: RawOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Edit a stream. Changing frequency can return a new stream id."""
    session = require_session(session_path)
    stream = update_recurring_stream(
        session,
        recurring_id,
        frequency=frequency.value if frequency is not None else None,
        amount=amount,
        next_date=next_date,
        name=name,
        cadence_unit=cadence_unit.value if cadence_unit else None,
        cadence_interval=cadence_interval,
        is_active=_active_value(active),
    )
    if json_output:
        render_json(stream, include_raw=raw_output)
        return
    print_key_values("Recurring Stream Updated", _stream_details(stream))


@app.command("transactions")
@handle_cli_errors
def transactions_command(
    recurring_id: Annotated[str, typer.Argument(help="Recurring 2.0 stream id.")],
    session_path: SessionPathOption = None,
    json_output: JsonOption = False,
    raw_output: RawOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """List transactions linked to this stream, excluding forecasts."""
    items = list_recurring_transactions(require_session(session_path), recurring_id)
    if json_output:
        render_json(items, include_raw=raw_output)
        return
    print_transaction_rows("Linked Transactions", items)


@app.command("confirm")
@handle_cli_errors
def confirm_command(
    recurring_id: Annotated[str, typer.Argument(help="Recurring 2.0 stream id.")],
    session_path: SessionPathOption = None,
    json_output: JsonOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Confirm a newly detected stream."""
    result = confirm_recurring_stream(require_session(session_path), recurring_id)
    if json_output:
        render_json({"recurring_id": recurring_id, "confirmed": result})
    elif result:
        print_success("Stream confirmed.")
    else:
        print_warning("Stream was not confirmed.")


@app.command("skip")
@handle_cli_errors
def skip_command(
    recurring_id: Annotated[str, typer.Argument(help="Recurring 2.0 stream id.")],
    scheduled_date: Annotated[str, typer.Argument(help="Scheduled date, not the posted date.")],
    session_path: SessionPathOption = None,
    json_output: JsonOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Skip one scheduled occurrence."""
    result = skip_recurring_occurrence(require_session(session_path), recurring_id, scheduled_date)
    if json_output:
        render_json(
            {"recurring_id": recurring_id, "scheduled_date": scheduled_date, "skipped": result}
        )
    elif result:
        print_success("Occurrence skipped.")
    else:
        print_warning("Occurrence was not skipped.")


@app.command("unskip")
@handle_cli_errors
def unskip_command(
    recurring_id: Annotated[str, typer.Argument(help="Recurring 2.0 stream id.")],
    scheduled_date: Annotated[str, typer.Argument(help="Scheduled date, not the posted date.")],
    session_path: SessionPathOption = None,
    json_output: JsonOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Undo a skip on a scheduled occurrence."""
    result = unskip_recurring_occurrence(
        require_session(session_path), recurring_id, scheduled_date
    )
    if json_output:
        render_json(
            {"recurring_id": recurring_id, "scheduled_date": scheduled_date, "unskipped": result}
        )
    elif result:
        print_success("Occurrence unskipped.")
    else:
        print_warning("Occurrence was not unskipped.")


@app.command("remove")
@handle_cli_errors
def remove_command(
    recurring_id: Annotated[str, typer.Argument(help="Recurring stream id.")],
    session_path: SessionPathOption = None,
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Skip the confirmation prompt.")] = False,
    json_output: JsonOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Dismiss this pattern without disabling detection for the merchant."""
    session = require_session(session_path)
    if not yes and not typer.confirm(f"Remove recurring stream {recurring_id}?"):
        print_warning("Recurring stream left unchanged.")
        return
    removed = remove_recurring_stream(session, recurring_id)
    if json_output:
        render_json({"recurring_id": recurring_id, "removed": removed})
        return
    if removed:
        print_success("Recurring stream removed.")
    else:
        print_warning("Recurring stream was not removed.")


_STREAM_COLUMNS = [
    ("id", "meta"),
    ("name", ""),
    ("amount", ""),
    ("next_date", "muted"),
    ("next_amount", ""),
    ("frequency", "muted"),
    ("type", "muted"),
    ("status", "muted"),
    ("account", "muted"),
    ("category", "muted"),
]
_OCCURRENCE_COLUMNS = [
    ("recurring_id", "meta"),
    ("date", "muted"),
    ("name", ""),
    ("amount", ""),
    ("scheduled_date", "muted"),
    ("status", ""),
    ("account", "muted"),
    ("category", "muted"),
    ("transaction_id", "meta"),
]
_SUMMARY_COLUMNS = [
    ("type", "muted"),
    ("completed", ""),
    ("remaining", ""),
    ("total", ""),
    ("count", "muted"),
    ("pending_amounts", "muted"),
]


def _recurring_filter(
    *,
    account_ids: list[str] | None,
    category_ids: list[str] | None,
    merchant_ids: list[str] | None,
    frequencies: list[RecurringFrequency] | None,
    recurring_types: list[RecurringType] | None,
    statuses: list[RecurringStatus] | None,
    owner_user_ids: list[str] | None,
    include_jointly_owned: TrueFalseFilter | None,
    recurring_ids: list[str] | None = None,
    needs_review: TrueFalseFilter | None = None,
) -> RecurringFilter | None:
    filters = RecurringFilter(
        account_ids=account_ids or None,
        category_ids=category_ids or None,
        merchant_ids=merchant_ids or None,
        frequencies=list(frequencies) if frequencies else None,
        recurring_types=list(recurring_types) if recurring_types else None,
        statuses=list(statuses) if statuses else None,
        owner_user_ids=owner_user_ids or None,
        include_jointly_owned=optional_bool(include_jointly_owned),
        recurring_ids=recurring_ids or None,
        needs_review=optional_bool(needs_review),
    )
    return None if filters == RecurringFilter() else filters


def _stream_row(stream: RecurringStream) -> dict[str, object]:
    return {
        "id": stream.id,
        "name": stream.name,
        "amount": format_money(stream.amount),
        "next_date": stream.next_date,
        "next_amount": format_money(stream.next_amount),
        "frequency": stream.frequency,
        "type": _enum_value(stream.recurring_type),
        "status": _enum_value(stream.status),
        "account": stream.account.display_name if stream.account else "",
        "category": stream.category.name if stream.category else "",
    }


def _stream_details(stream: RecurringStream) -> dict[str, object]:
    return {
        "id": stream.id,
        "name": stream.name,
        "amount": format_money(stream.amount),
        "next_date": stream.next_date,
        "next_amount": format_money(stream.next_amount),
        "cadence_unit": stream.cadence_unit,
        "cadence_interval": stream.cadence_interval,
        "owner": stream.owner.display_name if stream.owner else "",
        "needs_review": format_bool(stream.needs_review),
        "new": format_bool(stream.is_new),
        "overdue_since": stream.overdue_since,
        "ended_at": stream.ended_at,
        "frequency": stream.frequency,
        "type": _enum_value(stream.recurring_type),
        "status": _enum_value(stream.status),
        "active": format_bool(stream.is_active),
        "approximate": format_bool(stream.is_approximate),
        "merchant": stream.merchant.name if stream.merchant else "",
        "merchant_id": stream.merchant.id if stream.merchant else "",
        "account": stream.account.display_name if stream.account else "",
        "account_id": stream.account.id if stream.account else "",
        "category": stream.category.name if stream.category else "",
        "category_id": stream.category.id if stream.category else "",
    }


def _occurrence_row(item: RecurringOccurrence) -> dict[str, object]:
    return {
        "recurring_id": item.recurring_id,
        "date": item.date,
        "name": item.name,
        "amount": format_money(item.amount),
        "scheduled_date": item.scheduled_date,
        "status": _enum_value(item.status),
        "account": item.account.display_name if item.account else "",
        "category": item.category.name if item.category else "",
        "transaction_id": item.transaction_id,
    }


def _summary_rows(summary: RecurringSummary) -> list[dict[str, object]]:
    return [
        _summary_row("expense", summary.expense),
        _summary_row("income", summary.income),
        _summary_row("credit_card", summary.credit_card),
        _summary_row("transfer", summary.transfer),
    ]


def _summary_row(name: str, bucket: RecurringSummaryBucket) -> dict[str, object]:
    return {
        "type": name,
        "completed": format_money(bucket.completed),
        "remaining": format_money(bucket.remaining),
        "total": format_money(bucket.total),
        "count": bucket.count,
        "pending_amounts": bucket.pending_amount_count,
    }


def _active_value(value: ActiveState | None) -> bool | None:
    if value is None:
        return None
    return value == ActiveState.ENABLED


def _enum_value(value: Enum | str | None) -> str:
    if isinstance(value, Enum):
        return str(value.value)
    return "" if value is None else str(value)
