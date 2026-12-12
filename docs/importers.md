# Contributing an importer

Importers turn a statement file into rows for the [draft schema](data-schema.md). None exist yet. The first ones the project wants are Indian bank PDF and CSV, card statements, and Razorpay and Cashfree settlement files. The settlement importer has to keep the payout's UTR so a later demo can match it to a bank credit.

This is a guide for that work, not a description of code you can call.

## Sample data

Fixtures are synthetic. Write them by hand.

- Invent rows. Use obviously fake labels such as `EXAMPLE BANK` and `ACCT-0000`.
- Keep amounts small and round enough that nobody could confuse the file with a production export.
- Dates can be recent. Names of people, if a column needs one, should be role labels (`ACCOUNT HOLDER`), not a real person's name.
- A real statement with the name blanked out is still a real statement. Do not commit it, paste it into an issue, or attach it to a pull request.
- Do not use a live gateway download, a password-protected PDF, or a file that still contains a full card number.
- Do not include a model API key, a gateway secret, or a session cookie in a fixture or in a test.

Put fixtures under `tests/fixtures/<importer-name>/` when the importer is added, next to a short note of which published file layout they imitate and which columns are intentionally simplified. Until the first importer lands, that directory does not exist.

If you want support for a bank and you do not have a safe fixture, open an importer request from the issue templates and describe the columns in words. Do not attach the real file.

## Shape of an importer

Proposed, for review with the first pull request:

```text
bytes + filename -> rows for the draft schema, plus a list of errors
```

- Pure function of the file contents. No network, no model call, no reading the caller's home directory.
- Declare `source_kind`, the institution string you recognised, and the source unit of money before converting to minor units.
- Convert dates to ISO-8601. Indian exports commonly use `DD/MM/YYYY`. The test should include a date that is ambiguous if read as `MM/DD/YYYY`, such as 13 January, so a swapped parser fails.
- Preserve `raw` and a `source_locator` for every row.
- For a settlement file, fill `settlement_payouts.utr` from the bank reference column. Cashfree's settlement recon report documents that column as `UTR No.` and says to match it to the bank statement (<https://www.cashfree.com/docs/partners/embedded/reports/settlement-recon-reports>). Do not hard-code a Razorpay column name until a fixture and a docs link you can open both name it. Razorpay's public schema URLs returned 404 when this guide was written (12 December 2026).
- Fail the row, or the file, with an error that names the locator. Do not silently drop a line that did not parse.
- Do not write SQL. The store's ingest path is what inserts. That path is also not built, so the first importer can land with parser tests only, and a follow-up can wire ingest.

PDF importers need a declared library and a tiny synthetic PDF committed as a fixture. Do not add a PDF dependency in a drive-by change to the CSV parser.

## Tests

- At least one fixture that parses to a known row, including a minor-unit amount you computed by hand.
- A fixture that is rejected, with a stable error.
- For settlements, one payout whose `utr` and `net_minor` are asserted exactly.
- No network in the test. `uv run pytest` already runs in CI without secrets.

## How to send it

1. Open a feature issue or an importer request if the format is new, so the column mapping can be checked before the code.
2. Read [CONTRIBUTING.md](../CONTRIBUTING.md), including the CLA and the DCO sign-off.
3. Keep the pull request to one format.
4. Update [docs/data-schema.md](data-schema.md) if the format forces a new column. Mark the addition as part of the draft until it is in code, then drop the "not implemented" note for that column only.
5. Do not claim the reconciliation demo is done because a UTR column parsed. The match against a bank line is v0.6.
