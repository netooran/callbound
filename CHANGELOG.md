# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- The project license is AGPL-3.0-or-later. Commits through `ae96867a59e5e581d8d4608d619f146dadb1da1f` (2 December 2026) stay available under the MIT License.
- The README describes the store-and-bridge purpose. The roadmap lives only in `ROADMAP.md`.
- The CLA check requires the sign sentence as the whole comment, allowlists `netooran` and the bot accounts, and stores signatures on `cla-signatures` rather than `main`. The action pin is the Node 24 fork of CLA Assistant Lite. Whitespace around the sign comment is ignored. The signature file is committed empty on `cla-signatures` because the action does not create a missing file when GitHub reports status 404 as a number. The job starts for pull request events and for any comment on a pull request. The shell step trims the comment and runs the action only when the remainder is the sign sentence or `recheck`.

### Added

- A local SQLite ledger with fictional sample transactions, a category overlay, and an `audit_events` table. The default file is `$CALLBOUND_DATA_DIR/callbound.sqlite` (`.callbound` when unset). `:memory:` is an explicit `CALLBOUND_LEDGER` opt-in. An approval applies only when the tool and the canonical arguments match, and an applied change commits in the same transaction as its audit row (issues #16 and #14).
- Required idempotency keys. The same key and the same arguments return the first result and record a replay. The same key with different arguments is refused (issue #15).
- A confirm checkbox when the client supports form elicitation, and a pending proposal otherwise. `approve_proposal` applies that stored snapshot. `decline_proposal` drops it. Decline and cancel do not change the ledger (issues #12 and #13).
- `tag_transaction`, `add_category_rule`, and `mark_transfer`. Each quotes the exact call, stays pending until `approve_proposal`, and does not apply a repeated idempotency key. On a client with no confirmation prompt, the agent can call `approve_proposal` itself (issues #9, #10, and #11).
- Ungated `list_audit_log`, and stdio tests for an ungated read, a write that stays pending until `approve_proposal`, an applied write, a retry, and an approval that cannot be reused. Write and approve tools are destructive (issues #17 and #18).
- Docs for the purpose, architecture, a draft schema, privacy, self-hosting, agent connection, the planned bring-your-own-key module, and importer rules.
- `CLA.md`, a CLA Assistant Lite workflow pinned to a commit SHA, `TRADEMARKS.md`, and `MAINTAINERS.md`.
- An issue form for an importer or bank request.
- SPDX license identifiers on the Python sources.

### Security

- GitHub Actions in CI are pinned to full commit SHAs, and `actions/checkout` sets `persist-credentials: false` (issue #24).

## [0.1.0.dev0] - 2026-12-02

### Added

- Repository skeleton: a stdio MCP server whose only tool is `ping`, managed with uv.
- Ruff, pytest, and a GitHub Actions workflow that runs both.
- Contributor guide, code of conduct, security policy, issue templates, and a pull request template.

This version is the version in the tree. It is not a Git tag and it is not a GitHub release.
