# monarch-cli2

Unofficial command line interface for Monarch Money.

This project is not affiliated with, endorsed by, or supported by Monarch Money.

`monarch-cli2` wraps the public command surface from
[`monarch-api2`](https://github.com/erikrubstein/monarch-api2) into a Typer/Rich
CLI organized by Monarch feature area:

```bash
monarch {group} {command} [flags...]
```

## Features

- Authentication helpers for login, status, export, and logout
- Human-friendly Rich tables for day-to-day use
- `--json` output for scripts and automation
- `--raw` JSON output when you need the underlying response data
- Flat group/command structure matching the main Monarch feature areas
- Commands for accounts, transactions, receipts, cashflow, reports, merchants,
  tags, household, categories, recurring items, investments, goals, and budgets

## Installation

The CLI pins `monarch-api2` to the `v0.3.0` GitHub tag.

```bash
pipx install git+https://github.com/erikrubstein/monarch-cli2.git
```

After installation, the `monarch` command should be available on your `PATH`:

```bash
monarch --help
```

## Usage

Start by signing in:

```bash
monarch auth login
monarch auth status
```

By default, the CLI saves a session file under your user config directory. You
can pass `--session-path` to use a different session file.

The CLI exposes 149 commands. Some common reads:

```bash
monarch accounts list
monarch accounts get ACCOUNT_ID
monarch accounts list-groups
monarch accounts group-history 2026-01-01
monarch transactions list --limit 25
monarch transactions get TRANSACTION_ID
monarch transactions history TRANSACTION_ID
monarch receipts list
monarch receipts list --source email
monarch receipts get RECEIPT_ID
monarch cashflow summary 2026-01-01 2026-05-28
monarch cashflow trends 2026-01-01 2026-05-28
monarch reports data --start-date 2026-01-01 --end-date 2026-05-28
monarch merchants list --search grocery
monarch tags list
monarch household current-user
monarch categories list
monarch recurring list --needs-review true
monarch recurring transactions STREAM_ID
monarch recurring occurrences 2026-05-01 2026-05-31
monarch investments portfolio
monarch goals list
monarch goals debt-paydown --method avalanche --additional-monthly-payment 50
monarch budget get 2026-05
```

Use layered help to explore the command surface:

```bash
monarch --help
monarch auth --help
monarch accounts --help
monarch transactions --help
monarch receipts --help
monarch cashflow --help
monarch reports --help
monarch merchants --help
monarch tags --help
monarch household --help
monarch categories --help
monarch recurring --help
monarch recurring-legacy --help
monarch investments --help
monarch goals --help
monarch budget --help
monarch auth login --help
```

## Changes in 0.3.0

**Recurring:** `monarch recurring` now uses Recurring 2.0. For the original
merchant-based commands, change the group to `monarch recurring-legacy`.
The groups use different IDs. Neither migrates a household. On a transaction,
`recurring_id` identifies the 2.0 stream; `merchant.recurring_id` is legacy.

- Use `recurring transactions` for actual payments and `recurring occurrences`
  for payments and forecasts. To skip or unskip a payment, pass the stream
  ID and its `scheduled_date`, which can differ from the posted date.
- `recurring create` takes a merchant ID, signed `--amount` (negative for
  expenses), `--next-date`, and either `--frequency` or a custom schedule
  such as `--cadence-unit week --cadence-interval 3`. After a schedule
  update, use the returned ID. Use `recurring confirm` for detected streams.

**Transactions and reports:** `transactions list`, `reports data`, and
`reports create-saved` share inclusion and exclusion filters for accounts,
categories, category groups, merchants, goals, and owners. Tag matching
supports `any`, `all`, `not_any`, and `not_all`. Use `--include-jointly-owned`
and `--imported-from-csv` with `true` or `false`. The older
`--imported-from-mint` is a CSV alias.

```bash
monarch transactions list --exclude-account-id ACCOUNT_ID --imported-from-csv false
monarch reports data --tag-id TAG_ID --tag-match not_any --pending false
```

**Accounts:** `accounts update` accepts `--notes` (an empty string clears it),
APR and interest rates as percentages, minimum and planned payments, and
separate paydown projection and budget switches. Custom groups have their
own create, rename, delete, reorder and history commands. Use
`accounts move-to-group ACCOUNT_ID` with `--group-id GROUP_ID` or `--ungroup`.
Deleting a group keeps its accounts.

**Debt paydown:** `debt` is no longer a savings goal type. Use
`goals debt-paydown` to preview a planned, avalanche, or snowball scenario.
`goals save-debt-paydown` recalculates from current data and writes to the
budget after confirmation. It includes every projected account unless you
pass one or more `--account-id` values, which exclude the other projected
accounts. It does not send payments.

Use `budget set-paydown-amount MONTH ACCOUNT_ID AMOUNT` to change a single
monthly contribution. On the liability side of a payment, use
`--linked-to-paydown-budget true|false` on transaction creation or update,
independently of savings goals. If linking fails after creation, check the
returned transaction ID before retrying.

## Output

Human-friendly output is the default:

```bash
monarch transactions list --limit 10
```

Use `--json` for machine-readable output:

```bash
monarch transactions list --limit 10 --json
```

Use `--json --raw` when you also want raw response data retained in the JSON:

```bash
monarch transactions get TRANSACTION_ID --json --raw
```

Use `--fields` on a command to show a comma-separated set of output fields.
Use `--append-fields` to keep the default output and add extra fields. Dotted
paths can select nested values:

```bash
monarch transactions list --fields id,date,amount,notes
monarch transactions list --append-fields notes
monarch transactions list --json --fields id,merchant.name,category.name
```

## Development

Run the test suite:

```bash
.venv/bin/python -m pytest
```

Run an individual command while developing:

```bash
.venv/bin/monarch transactions list --limit 5
```

The CLI source lives in `src/monarch_cli`. Group-specific commands live in
`src/monarch_cli/groups`.

## Security

This is an unofficial tool that stores an authenticated Monarch session on your
machine. Treat that session file like a password.

- Do not commit session files, tokens, downloaded receipts, or personal finance
  exports.
- Prefer `--json` carefully in scripts, since output may include sensitive
  account, transaction, budget, or household data.
- Report security-sensitive issues privately instead of opening a public issue
  with credentials or personal financial data.

## License

MIT License. See [LICENSE](LICENSE).
