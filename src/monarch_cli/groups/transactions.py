from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Annotated, Any

import typer
from monarch_api import (
    Transaction,
    TransactionAttachment,
    TransactionReviewStatus,
    TransactionSort,
    TransactionSplit,
    TransactionSplitDraft,
    create_transaction,
    delete_transaction,
    delete_transaction_attachment,
    download_transaction_attachment,
    get_transaction,
    get_transaction_attachment,
    get_transaction_history,
    get_transaction_splits,
    list_transaction_attachments,
    list_transactions,
    unsplit_transaction,
    update_transaction,
    update_transaction_splits,
    upload_transaction_attachment,
)

from monarch_cli import transaction_filters as filters
from monarch_cli.errors import handle_cli_errors, raise_cli_error
from monarch_cli.input import load_json_argument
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
    format_bytes,
    format_money,
    print_key_values,
    print_success,
    print_table,
    print_warning,
    render_json,
)
from monarch_cli.session import require_session

app = typer.Typer(
    help="Search, inspect, edit, split, and attach files to transactions.",
    no_args_is_help=True,
)


class ReportVisibility(str, Enum):
    VISIBLE = "visible"
    HIDDEN = "hidden"


UpdateTagIdsOption = Annotated[
    list[str] | None,
    typer.Option("--tag-id", help="Assign this tag. Repeatable."),
]
LinkedPaydownOption = Annotated[
    TrueFalseFilter | None,
    typer.Option(
        "--linked-to-paydown-budget", help="Count a liability payment toward its paydown budget."
    ),
]


@app.command("list")
@handle_cli_errors
def list_command(
    session_path: SessionPathOption = None,
    start_date: filters.StartDateOption = None,
    end_date: filters.EndDateOption = None,
    search: filters.SearchOption = None,
    transaction_ids: filters.TransactionIdsOption = None,
    account_ids: filters.AccountIdsOption = None,
    category_ids: filters.CategoryIdsOption = None,
    category_group_ids: filters.CategoryGroupIdsOption = None,
    merchant_ids: filters.MerchantIdsOption = None,
    tag_ids: filters.TagIdsOption = None,
    goal_ids: filters.GoalIdsOption = None,
    owner_user_ids: filters.OwnerUserIdsOption = None,
    exclude_account_ids: filters.ExcludeAccountIdsOption = None,
    exclude_category_ids: filters.ExcludeCategoryIdsOption = None,
    exclude_category_group_ids: filters.ExcludeCategoryGroupIdsOption = None,
    exclude_merchant_ids: filters.ExcludeMerchantIdsOption = None,
    exclude_goal_ids: filters.ExcludeGoalIdsOption = None,
    exclude_owner_user_ids: filters.ExcludeOwnerUserIdsOption = None,
    tag_match: filters.TagMatchOption = None,
    include_jointly_owned: filters.IncludeJointlyOwnedOption = None,
    min_absolute_amount: filters.MinAbsoluteAmountOption = None,
    max_absolute_amount: filters.MaxAbsoluteAmountOption = None,
    category_type: filters.CategoryTypeOption = None,
    credits_only: filters.CreditsOnlyOption = False,
    debits_only: filters.DebitsOnlyOption = False,
    is_pending: filters.IsPendingOption = None,
    is_recurring: filters.IsRecurringOption = None,
    is_split: filters.IsSplitOption = None,
    is_uncategorized: filters.IsUncategorizedOption = None,
    is_untagged: filters.IsUntaggedOption = None,
    has_notes: filters.HasNotesOption = None,
    has_attachments: filters.HasAttachmentsOption = None,
    hide_from_reports: filters.HideFromReportsOption = None,
    needs_review: filters.NeedsReviewOption = None,
    needs_review_by_user_id: filters.NeedsReviewByUserIdOption = None,
    needs_review_unassigned: filters.NeedsReviewUnassignedOption = None,
    synced_from_institution: filters.SyncedFromInstitutionOption = None,
    imported_from_csv: filters.ImportedFromCsvOption = None,
    imported_from_mint: filters.ImportedFromMintOption = None,
    transaction_visibility: filters.TransactionVisibilityOption = None,
    limit: Annotated[int, typer.Option("--limit", help="Number of transactions to return.")] = 100,
    offset: Annotated[int, typer.Option("--offset", help="Number of transactions to skip.")] = 0,
    sort: Annotated[
        TransactionSort,
        typer.Option("--sort", help="Sort order."),
    ] = TransactionSort.DATE_DESCENDING,
    json_output: JsonOption = False,
    raw_output: RawOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """List transactions."""
    session = require_session(session_path)
    page = list_transactions(
        session,
        filters=filters.build(
            start_date=start_date,
            end_date=end_date,
            search=search,
            transaction_ids=transaction_ids,
            account_ids=account_ids,
            category_ids=category_ids,
            category_group_ids=category_group_ids,
            merchant_ids=merchant_ids,
            tag_ids=tag_ids,
            goal_ids=goal_ids,
            owner_user_ids=owner_user_ids,
            exclude_account_ids=exclude_account_ids,
            exclude_category_ids=exclude_category_ids,
            exclude_category_group_ids=exclude_category_group_ids,
            exclude_merchant_ids=exclude_merchant_ids,
            exclude_goal_ids=exclude_goal_ids,
            exclude_owner_user_ids=exclude_owner_user_ids,
            tag_match=tag_match,
            include_jointly_owned=include_jointly_owned,
            min_absolute_amount=min_absolute_amount,
            max_absolute_amount=max_absolute_amount,
            category_type=category_type,
            credits_only=credits_only,
            debits_only=debits_only,
            is_pending=is_pending,
            is_recurring=is_recurring,
            is_split=is_split,
            is_uncategorized=is_uncategorized,
            is_untagged=is_untagged,
            has_notes=has_notes,
            has_attachments=has_attachments,
            hide_from_reports=hide_from_reports,
            needs_review=needs_review,
            needs_review_by_user_id=needs_review_by_user_id,
            needs_review_unassigned=needs_review_unassigned,
            synced_from_institution=synced_from_institution,
            imported_from_csv=imported_from_csv,
            imported_from_mint=imported_from_mint,
            transaction_visibility=transaction_visibility,
        ),
        limit=limit,
        offset=offset,
        sort=sort,
    )
    if json_output:
        render_json(page, include_raw=raw_output)
        return
    print_transaction_rows(f"Transactions ({page.total_count} total)", page.transactions)


@app.command("get")
@handle_cli_errors
def get_command(
    transaction_id: Annotated[str, typer.Argument(help="Transaction id.")],
    session_path: SessionPathOption = None,
    no_redirect_posted: Annotated[
        bool,
        typer.Option("--no-redirect-posted", help="Do not redirect pending items to posted."),
    ] = False,
    json_output: JsonOption = False,
    raw_output: RawOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Show one transaction."""
    session = require_session(session_path)
    transaction = get_transaction(
        session,
        transaction_id,
        redirect_posted=not no_redirect_posted,
    )
    if transaction is None:
        raise_cli_error(f"No transaction found for id {transaction_id}.")
    if json_output:
        render_json(transaction, include_raw=raw_output)
        return
    print_key_values("Transaction", _transaction_details(transaction))


@app.command("history")
@handle_cli_errors
def history_command(
    transaction_id: Annotated[str, typer.Argument(help="Transaction id.")],
    session_path: SessionPathOption = None,
    no_redirect_posted: Annotated[bool, typer.Option("--no-redirect-posted")] = False,
    json_output: JsonOption = False,
    raw_output: RawOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Show transaction changes, oldest first."""
    changes = get_transaction_history(
        require_session(session_path), transaction_id, redirect_posted=not no_redirect_posted
    )
    if json_output:
        render_json(changes, include_raw=raw_output)
        return
    print_table(
        "Transaction History",
        [
            ("timestamp", "muted"),
            ("actor", "muted"),
            ("event", ""),
            ("field", "muted"),
            ("before", ""),
            ("after", ""),
        ],
        (
            {
                "timestamp": change.timestamp,
                "actor": change.user.display_name if change.user else change.actor_type,
                "event": change.event,
                "field": change.field,
                "before": ", ".join(change.removed_tags) or change.old_value,
                "after": ", ".join(change.added_tags) or change.new_value,
            }
            for change in changes
        ),
        source_rows=changes,
    )


@app.command("create")
@handle_cli_errors
def create_command(
    account_id: Annotated[str, typer.Option("--account-id", help="Account id.")],
    amount: Annotated[float, typer.Option("--amount", help="Transaction amount.")],
    date: Annotated[str, typer.Option("--date", help="Transaction date.")],
    merchant_name: Annotated[str, typer.Option("--merchant-name", help="Merchant name.")],
    category_id: Annotated[str, typer.Option("--category-id", help="Category id.")],
    session_path: SessionPathOption = None,
    notes: Annotated[str | None, typer.Option("--notes", help="Transaction notes.")] = None,
    owner_user_id: Annotated[
        str | None,
        typer.Option("--owner-user-id", help="Owner user id."),
    ] = None,
    update_balance: Annotated[
        bool,
        typer.Option("--update-balance", help="Update the account balance."),
    ] = False,
    goal_id: Annotated[str | None, typer.Option("--goal-id", help="Goal id.")] = None,
    linked_to_paydown_budget: LinkedPaydownOption = None,
    json_output: JsonOption = False,
    raw_output: RawOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Create a manual transaction."""
    session = require_session(session_path)
    transaction = create_transaction(
        session,
        account_id=account_id,
        amount=amount,
        date=date,
        merchant_name=merchant_name,
        category_id=category_id,
        notes=notes,
        owner_user_id=owner_user_id,
        should_update_balance=True if update_balance else None,
        goal_id=goal_id,
        linked_to_paydown_budget=optional_bool(linked_to_paydown_budget),
    )
    if json_output:
        render_json(transaction, include_raw=raw_output)
        return
    print_key_values("Transaction Created", _transaction_details(transaction))


@app.command("update")
@handle_cli_errors
def update_command(
    transaction_id: Annotated[str, typer.Argument(help="Transaction id.")],
    session_path: SessionPathOption = None,
    date: Annotated[str | None, typer.Option("--date", help="Transaction date.")] = None,
    amount: Annotated[float | None, typer.Option("--amount", help="Transaction amount.")] = None,
    account_id: Annotated[str | None, typer.Option("--account-id", help="Account id.")] = None,
    merchant_name: Annotated[
        str | None,
        typer.Option("--merchant-name", help="Merchant name."),
    ] = None,
    category_id: Annotated[str | None, typer.Option("--category-id", help="Category id.")] = None,
    notes: Annotated[str | None, typer.Option("--notes", help="Transaction notes.")] = None,
    report_visibility: Annotated[
        ReportVisibility | None,
        typer.Option("--report-visibility", help="Whether this appears in reports."),
    ] = None,
    review_status: Annotated[
        TransactionReviewStatus | None,
        typer.Option("--review-status", help="Review status."),
    ] = None,
    needs_review_by_user_id: Annotated[
        str | None,
        typer.Option("--needs-review-by-user-id", help="Needs-review assignee user id."),
    ] = None,
    owner_user_id: Annotated[
        str | None,
        typer.Option("--owner-user-id", help="Owner user id."),
    ] = None,
    tag_ids: UpdateTagIdsOption = None,
    goal_id: Annotated[str | None, typer.Option("--goal-id", help="Goal id.")] = None,
    linked_to_paydown_budget: LinkedPaydownOption = None,
    clear_goal: Annotated[bool, typer.Option("--clear-goal", help="Remove goal link.")] = False,
    json_output: JsonOption = False,
    raw_output: RawOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Update a transaction."""
    session = require_session(session_path)
    transaction = update_transaction(
        session,
        transaction_id,
        date=date,
        amount=amount,
        account_id=account_id,
        merchant_name=merchant_name,
        category_id=category_id,
        notes=notes,
        hide_from_reports=_hide_from_reports_value(report_visibility),
        review_status=review_status,
        needs_review_by_user_id=needs_review_by_user_id,
        owner_user_id=owner_user_id,
        tag_ids=tag_ids,
        goal_id=goal_id,
        linked_to_paydown_budget=optional_bool(linked_to_paydown_budget),
        clear_goal=clear_goal,
    )
    if json_output:
        render_json(transaction, include_raw=raw_output)
        return
    print_key_values("Transaction Updated", _transaction_details(transaction))


@app.command("delete")
@handle_cli_errors
def delete_command(
    transaction_id: Annotated[str, typer.Argument(help="Transaction id.")],
    session_path: SessionPathOption = None,
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Skip the confirmation prompt."),
    ] = False,
    json_output: JsonOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Delete a transaction."""
    session = require_session(session_path)
    if not yes and not typer.confirm(f"Delete transaction {transaction_id}?"):
        print_warning("Transaction left unchanged.")
        return
    deleted = delete_transaction(session, transaction_id)
    if json_output:
        render_json({"transaction_id": transaction_id, "deleted": deleted})
        return
    if deleted:
        print_success("Transaction deleted.")
    else:
        print_warning("Transaction was not deleted.")


@app.command("get-splits")
@handle_cli_errors
def get_splits_command(
    transaction_id: Annotated[str, typer.Argument(help="Transaction id.")],
    session_path: SessionPathOption = None,
    json_output: JsonOption = False,
    raw_output: RawOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Show split details for a transaction."""
    session = require_session(session_path)
    details = get_transaction_splits(session, transaction_id)
    if details is None:
        raise_cli_error(f"No transaction found for id {transaction_id}.")
    if json_output:
        render_json(details, include_raw=raw_output)
        return
    print_table("Transaction Splits", _SPLIT_COLUMNS, (_split_row(split) for split in details.splits), source_rows=details.splits)


@app.command("update-splits")
@handle_cli_errors
def update_splits_command(
    transaction_id: Annotated[str, typer.Argument(help="Transaction id.")],
    session_path: SessionPathOption = None,
    splits_json: Annotated[
        str | None,
        typer.Option("--splits-json", help="JSON array of split rows."),
    ] = None,
    splits_file: Annotated[
        Path | None,
        typer.Option("--splits-file", help="Path to a JSON file of split rows."),
    ] = None,
    json_output: JsonOption = False,
    raw_output: RawOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Replace transaction splits."""
    session = require_session(session_path)
    split_data = load_json_argument(splits_json, splits_file)
    details = update_transaction_splits(
        session,
        transaction_id,
        _split_drafts(split_data),
    )
    if json_output:
        render_json(details, include_raw=raw_output)
        return
    print_table("Transaction Splits Updated", _SPLIT_COLUMNS, (_split_row(split) for split in details.splits), source_rows=details.splits)


@app.command("unsplit")
@handle_cli_errors
def unsplit_command(
    transaction_id: Annotated[str, typer.Argument(help="Transaction id.")],
    session_path: SessionPathOption = None,
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Skip the confirmation prompt."),
    ] = False,
    json_output: JsonOption = False,
    raw_output: RawOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Remove transaction splits."""
    session = require_session(session_path)
    if not yes and not typer.confirm(f"Remove splits from transaction {transaction_id}?"):
        print_warning("Transaction left unchanged.")
        return
    details = unsplit_transaction(session, transaction_id)
    if json_output:
        render_json(details, include_raw=raw_output)
        return
    print_table("Transaction Splits Removed", _SPLIT_COLUMNS, (_split_row(split) for split in details.splits), source_rows=details.splits)


@app.command("list-attachments")
@handle_cli_errors
def list_attachments_command(
    transaction_id: Annotated[str, typer.Argument(help="Transaction id.")],
    session_path: SessionPathOption = None,
    no_redirect_posted: Annotated[
        bool,
        typer.Option("--no-redirect-posted", help="Do not redirect pending items to posted."),
    ] = False,
    json_output: JsonOption = False,
    raw_output: RawOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """List attachments for a transaction."""
    session = require_session(session_path)
    attachments = list_transaction_attachments(
        session,
        transaction_id,
        redirect_posted=not no_redirect_posted,
    )
    if json_output:
        render_json(attachments, include_raw=raw_output)
        return
    print_table(
        "Transaction Attachments",
        _ATTACHMENT_COLUMNS,
        (_attachment_row(attachment) for attachment in attachments),
        source_rows=attachments,
    )


@app.command("get-attachment")
@handle_cli_errors
def get_attachment_command(
    attachment_id: Annotated[str, typer.Argument(help="Attachment id.")],
    session_path: SessionPathOption = None,
    json_output: JsonOption = False,
    raw_output: RawOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Show one transaction attachment."""
    session = require_session(session_path)
    attachment = get_transaction_attachment(session, attachment_id)
    if attachment is None:
        raise_cli_error(f"No attachment found for id {attachment_id}.")
    if json_output:
        render_json(attachment, include_raw=raw_output)
        return
    print_key_values("Transaction Attachment", _attachment_details(attachment))


@app.command("upload-attachment")
@handle_cli_errors
def upload_attachment_command(
    transaction_id: Annotated[str, typer.Argument(help="Transaction id.")],
    file_path: Annotated[Path, typer.Argument(help="File to upload.")],
    session_path: SessionPathOption = None,
    filename: Annotated[
        str | None,
        typer.Option("--filename", help="Filename to store in Monarch."),
    ] = None,
    content_type: Annotated[
        str | None,
        typer.Option("--content-type", help="File content type."),
    ] = None,
    json_output: JsonOption = False,
    raw_output: RawOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Upload a transaction attachment."""
    session = require_session(session_path)
    attachment = upload_transaction_attachment(
        session,
        transaction_id,
        file_path,
        filename=filename,
        content_type=content_type,
    )
    if json_output:
        render_json(attachment, include_raw=raw_output)
        return
    print_key_values("Transaction Attachment Uploaded", _attachment_details(attachment))


@app.command("download-attachment")
@handle_cli_errors
def download_attachment_command(
    attachment_id: Annotated[str, typer.Argument(help="Attachment id.")],
    path: Annotated[
        Path | None,
        typer.Option("--path", help="Destination file or directory."),
    ] = None,
    session_path: SessionPathOption = None,
    json_output: JsonOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Download a transaction attachment."""
    session = require_session(session_path)
    content = download_transaction_attachment(session, attachment_id, path=path)
    if json_output:
        render_json(
            {
                "attachment_id": attachment_id,
                "size_bytes": len(content),
                "path": path,
            }
        )
        return
    if path is None:
        print_key_values(
            "Transaction Attachment Downloaded",
            {"attachment_id": attachment_id, "size": format_bytes(len(content))},
        )
    else:
        print_key_values(
            "Transaction Attachment Downloaded",
            {
                "attachment_id": attachment_id,
                "size": format_bytes(len(content)),
                "path": path,
            },
        )


@app.command("delete-attachment")
@handle_cli_errors
def delete_attachment_command(
    attachment_id: Annotated[str, typer.Argument(help="Attachment id.")],
    session_path: SessionPathOption = None,
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Skip the confirmation prompt."),
    ] = False,
    json_output: JsonOption = False,
    output_fields: OutputFieldsOption = None,
    append_output_fields: AppendFieldsOption = None,
) -> None:
    """Delete a transaction attachment."""
    session = require_session(session_path)
    if not yes and not typer.confirm(f"Delete attachment {attachment_id}?"):
        print_warning("Attachment left unchanged.")
        return
    deleted = delete_transaction_attachment(session, attachment_id)
    if json_output:
        render_json({"attachment_id": attachment_id, "deleted": deleted})
        return
    if deleted:
        print_success("Attachment deleted.")
    else:
        print_warning("Attachment was not deleted.")


_TRANSACTION_COLUMNS = [
    ("id", "meta"),
    ("date", "muted"),
    ("merchant", ""),
    ("amount", ""),
    ("account", "muted"),
    ("category", "muted"),
    ("review", "muted"),
    ("pending", "muted"),
]
_SPLIT_COLUMNS = [
    ("id", "meta"),
    ("date", "muted"),
    ("merchant", ""),
    ("amount", ""),
    ("category", "muted"),
    ("review", "muted"),
]
_ATTACHMENT_COLUMNS = [
    ("id", "meta"),
    ("filename", ""),
    ("extension", "muted"),
    ("size", "muted"),
    ("public_id", "meta"),
]


def print_transaction_rows(title: str, transactions: list[Transaction]) -> None:
    print_table(
        title,
        _TRANSACTION_COLUMNS,
        (_transaction_row(t) for t in transactions),
        source_rows=transactions,
    )


def _transaction_row(transaction: Transaction) -> dict[str, object]:
    return {
        "id": transaction.id,
        "date": transaction.date,
        "merchant": transaction.merchant_name,
        "amount": format_money(transaction.amount),
        "account": transaction.account.display_name if transaction.account else None,
        "category": transaction.category.name if transaction.category else None,
        "review": _enum_value(transaction.review_status),
        "pending": format_bool(transaction.pending),
    }


def _transaction_details(transaction: Transaction) -> dict[str, object]:
    return {
        "id": transaction.id,
        "date": transaction.date,
        "amount": format_money(transaction.amount),
        "merchant": transaction.merchant_name,
        "account": transaction.account.display_name if transaction.account else None,
        "category": transaction.category.name if transaction.category else None,
        "tags": ", ".join(tag.name for tag in transaction.tags),
        "notes": transaction.notes,
        "review_status": _enum_value(transaction.review_status),
        "needs_review": format_bool(transaction.needs_review),
        "pending": format_bool(transaction.pending),
        "hide_from_reports": format_bool(transaction.hide_from_reports),
        "split": format_bool(transaction.is_split),
        "has_splits": format_bool(transaction.has_splits),
        "recurring": format_bool(transaction.is_recurring),
        "recurring_id": transaction.recurring_id,
        "legacy_recurring_id": transaction.merchant.recurring_id if transaction.merchant else None,
        "linked_to_paydown_budget": format_bool(transaction.linked_to_paydown_budget),
        "goal": transaction.goal.name if transaction.goal else None,
        "attachments": transaction.attachment_count,
        "owner": transaction.owner.display_name if transaction.owner else None,
        "updated_at": transaction.updated_at,
    }


def _split_row(split: TransactionSplit) -> dict[str, object]:
    return {
        "id": split.id,
        "date": split.date,
        "merchant": split.merchant_name,
        "amount": format_money(split.amount),
        "category": split.category.name if split.category else None,
        "review": _enum_value(split.review_status),
    }


def _attachment_row(attachment: TransactionAttachment) -> dict[str, object]:
    return {
        "id": attachment.id,
        "filename": attachment.filename,
        "extension": attachment.extension,
        "size": format_bytes(attachment.size_bytes),
        "public_id": attachment.public_id,
    }


def _attachment_details(attachment: TransactionAttachment) -> dict[str, object]:
    return {
        "id": attachment.id,
        "filename": attachment.filename,
        "extension": attachment.extension,
        "size": format_bytes(attachment.size_bytes),
        "public_id": attachment.public_id,
        "url": attachment.original_asset_url,
    }


def _hide_from_reports_value(value: ReportVisibility | None) -> bool | None:
    if value is None:
        return None
    return value == ReportVisibility.HIDDEN


def _split_drafts(data: Any) -> list[TransactionSplitDraft]:
    if not isinstance(data, list):
        raise ValueError("Split input must be a JSON array.")
    drafts = []
    for index, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Split row {index} must be a JSON object.")
        if "amount" not in item:
            raise ValueError(f"Split row {index} must include amount.")
        values = dict(item)
        review_status = values.get("review_status")
        if review_status is not None:
            values["review_status"] = TransactionReviewStatus(review_status)
        drafts.append(TransactionSplitDraft(**values))
    return drafts


def _enum_value(value: object) -> str | None:
    if value is None:
        return None
    return str(getattr(value, "value", value))
