"""Shared Typer options and conversion for transaction-backed commands."""

from __future__ import annotations

from enum import Enum
from typing import Annotated, Any

import typer
from monarch_api import CategoryType, TagMatch, TransactionFilter, TransactionVisibility

from monarch_cli.options import TrueFalseFilter, optional_bool


class TransactionVisibilityChoice(str, Enum):
    ALL = "all"
    VISIBLE = "visible"
    HIDDEN = "hidden"


StartDateOption = Annotated[str | None, typer.Option("--start-date", help="Start date.")]
EndDateOption = Annotated[str | None, typer.Option("--end-date", help="End date.")]
SearchOption = Annotated[str | None, typer.Option("--search", help="Search text.")]
TransactionIdsOption = Annotated[
    list[str] | None,
    typer.Option("--transaction-id", help="Only include this transaction. Repeatable."),
]
AccountIdsOption = Annotated[
    list[str] | None, typer.Option("--account-id", help="Only include this account. Repeatable.")
]
CategoryIdsOption = Annotated[
    list[str] | None, typer.Option("--category-id", help="Only include this category. Repeatable.")
]
CategoryGroupIdsOption = Annotated[
    list[str] | None,
    typer.Option("--category-group-id", help="Only include this category group. Repeatable."),
]
MerchantIdsOption = Annotated[
    list[str] | None, typer.Option("--merchant-id", help="Only include this merchant. Repeatable.")
]
TagIdsOption = Annotated[
    list[str] | None, typer.Option("--tag-id", help="Only include this tag. Repeatable.")
]
GoalIdsOption = Annotated[
    list[str] | None, typer.Option("--goal-id", help="Only include this goal. Repeatable.")
]
OwnerUserIdsOption = Annotated[
    list[str] | None,
    typer.Option("--owner-user-id", help="Only include this owner user. Repeatable."),
]
ExcludeAccountIdsOption = Annotated[
    list[str] | None, typer.Option("--exclude-account-id", help="Exclude this account. Repeatable.")
]
ExcludeCategoryIdsOption = Annotated[
    list[str] | None,
    typer.Option("--exclude-category-id", help="Exclude this category. Repeatable."),
]
ExcludeCategoryGroupIdsOption = Annotated[
    list[str] | None,
    typer.Option("--exclude-category-group-id", help="Exclude this category group. Repeatable."),
]
ExcludeMerchantIdsOption = Annotated[
    list[str] | None,
    typer.Option("--exclude-merchant-id", help="Exclude this merchant. Repeatable."),
]
ExcludeGoalIdsOption = Annotated[
    list[str] | None, typer.Option("--exclude-goal-id", help="Exclude this goal. Repeatable.")
]
ExcludeOwnerUserIdsOption = Annotated[
    list[str] | None,
    typer.Option("--exclude-owner-user-id", help="Exclude this owner user. Repeatable."),
]
TagMatchOption = Annotated[
    TagMatch | None, typer.Option("--tag-match", help="How to match --tag-id values.")
]
IncludeJointlyOwnedOption = Annotated[
    TrueFalseFilter | None,
    typer.Option("--include-jointly-owned", help="Include jointly owned transactions."),
]
MinAbsoluteAmountOption = Annotated[
    float | None, typer.Option("--min-amount", help="Minimum absolute amount.")
]
MaxAbsoluteAmountOption = Annotated[
    float | None, typer.Option("--max-amount", help="Maximum absolute amount.")
]
CategoryTypeOption = Annotated[
    CategoryType | None, typer.Option("--category-type", help="Category type.")
]
CreditsOnlyOption = Annotated[bool, typer.Option("--credits-only", help="Only credits.")]
DebitsOnlyOption = Annotated[bool, typer.Option("--debits-only", help="Only debits.")]
IsPendingOption = Annotated[
    TrueFalseFilter | None, typer.Option("--pending", help="Filter by pending status.")
]
IsRecurringOption = Annotated[
    TrueFalseFilter | None, typer.Option("--recurring", help="Filter by recurring status.")
]
IsSplitOption = Annotated[
    TrueFalseFilter | None, typer.Option("--split", help="Filter by split status.")
]
IsUncategorizedOption = Annotated[
    TrueFalseFilter | None, typer.Option("--uncategorized", help="Filter by uncategorized status.")
]
IsUntaggedOption = Annotated[
    TrueFalseFilter | None, typer.Option("--untagged", help="Filter by untagged status.")
]
HasNotesOption = Annotated[
    TrueFalseFilter | None, typer.Option("--has-notes", help="Filter by presence of notes.")
]
HasAttachmentsOption = Annotated[
    TrueFalseFilter | None,
    typer.Option("--has-attachments", help="Filter by presence of attachments."),
]
HideFromReportsOption = Annotated[
    TrueFalseFilter | None,
    typer.Option("--hidden-from-reports", help="Filter by report visibility."),
]
NeedsReviewOption = Annotated[
    TrueFalseFilter | None, typer.Option("--needs-review", help="Filter by review status.")
]
NeedsReviewByUserIdOption = Annotated[
    str | None, typer.Option("--needs-review-by-user-id", help="Needs-review assignee user id.")
]
NeedsReviewUnassignedOption = Annotated[
    TrueFalseFilter | None,
    typer.Option("--needs-review-unassigned", help="Filter by unassigned review status."),
]
SyncedFromInstitutionOption = Annotated[
    TrueFalseFilter | None,
    typer.Option("--synced-from-institution", help="Filter by institution sync status."),
]
ImportedFromCsvOption = Annotated[
    TrueFalseFilter | None, typer.Option("--imported-from-csv", help="Filter by CSV import status.")
]
ImportedFromMintOption = Annotated[
    TrueFalseFilter | None,
    typer.Option("--imported-from-mint", help="Legacy alias of --imported-from-csv."),
]
TransactionVisibilityOption = Annotated[
    TransactionVisibilityChoice | None, typer.Option("--visibility", help="Transaction visibility.")
]


def build(**options: Any) -> TransactionFilter | None:
    values = {}
    for name, value in options.items():
        if value is None or value == []:
            continue
        if name in ("credits_only", "debits_only") and value is False:
            continue
        if isinstance(value, TrueFalseFilter):
            value = optional_bool(value)
        elif isinstance(value, TransactionVisibilityChoice):
            value = {
                TransactionVisibilityChoice.ALL: TransactionVisibility.ALL,
                TransactionVisibilityChoice.VISIBLE: TransactionVisibility.VISIBLE_ONLY,
                TransactionVisibilityChoice.HIDDEN: TransactionVisibility.HIDDEN_ONLY,
            }[value]
        values[name] = value
    return TransactionFilter(**values) if values else None
