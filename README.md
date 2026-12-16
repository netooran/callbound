# callbound

[![CI](https://github.com/netooran/callbound/actions/workflows/ci.yml/badge.svg)](https://github.com/netooran/callbound/actions/workflows/ci.yml)
[![License: AGPL-3.0-or-later](https://img.shields.io/badge/license-AGPL--3.0--or--later-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/downloads/)

**Your financial data, stored once in a place you own, queryable by any AI agent.**

**Status: pre-alpha.** The process speaks MCP over stdio. `ping` is the health check. Three write tools stage a ledger change and leave it pending until `approve_proposal`. On a client that shows no confirmation prompt, the agent can call `approve_proposal` itself.

callbound is a bridge between an AI agent (Claude, Grok, ChatGPT, and others) and the financial records you already have. The intended use is: you upload bank statements, card statements, and payment-gateway settlement statements; callbound stores them in one schema; an agent queries that store instead of becoming the place where the records live.

Uploading a full history into one vendor's chat makes that vendor the system of record. callbound keeps the record in a store you run. Any agent that can speak [MCP](https://modelcontextprotocol.io) should be able to connect. A built-in agent, where you bring your own model API key, is planned as its own module in this repository. See [docs/byok-agent.md](docs/byok-agent.md).

The first importers are aimed at Indian statement files: bank PDF and CSV, card statements, and Razorpay and Cashfree settlement files, with a settlement payout matched to the bank credit by UTR. That reconciliation is the flagship demo. None of it is built yet.

When an agent reads a query result, that result goes to the model provider you chose. callbound is the store. It does not control the provider. [docs/privacy-and-security-model.md](docs/privacy-and-security-model.md) explains the hop.

## What works today

This repository is pre-alpha. The process starts, speaks MCP over stdio, and exposes `ping`, three gated writes, the tools that approve or decline a pending snapshot, and `list_audit_log`.

| Tool | What it does |
| --- | --- |
| `ping` | Returns `status`, `name`, and `version`. It does not read or write financial data. |
| `tag_transaction` | Stages a category on one sample transaction. It stays pending until `approve_proposal`. |
| `add_category_rule` | Stages a match-and-category rule. It stays pending until `approve_proposal`. |
| `mark_transfer` | Stages a link between sample transactions. It stays pending until `approve_proposal`. |
| `approve_proposal` | Applies one stored pending snapshot, and only that snapshot. A host may prompt because the tool is destructive. With no prompt, the agent can call it. |
| `decline_proposal` | Drops one pending snapshot. The ledger overlay is unchanged. The tool is still destructive so a host can prompt. |
| `list_audit_log` | Lists audit events. Ungated. It does not change the ledger. |

`uv run pytest` checks that the process starts and that `ping` returns the package version (`0.1.0.dev0`).

A local SQLite ledger holds fictional sample rows, category and transfer overlays, category rules, and an audit log. `ping` does not open it. The first ledger call writes `${CALLBOUND_DATA_DIR:-./.callbound}/callbound.sqlite`. Set `CALLBOUND_DATA_DIR` to an absolute path. `.callbound` is relative to the folder the process starts in, so a host that launches from another folder opens a different empty ledger. Set `CALLBOUND_LEDGER` to another path, or to `:memory:` to discard the ledger when the connection closes.

These are not in the tree yet: statement ingest, importers, search, filter, totals, a remote HTTP listener, OAuth, the built-in agent, and the reconciliation demo. [ROADMAP.md](ROADMAP.md) is the list of what comes next. This README does not keep a second copy.

## Who it is for

- You want one copy of your statements, on a machine you control, that more than one agent can query.
- You want to add an importer for a bank, card, or payment-gateway export, starting with Indian file layouts and settlement-to-bank matching.

callbound is self-hosted. Running it means running this process yourself. [docs/self-hosting.md](docs/self-hosting.md).

## Quickstart

Python 3.12 or newer, and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/netooran/callbound.git
cd callbound
uv sync
uv run pytest
uv run callbound
```

`uv run callbound` waits on stdin for an MCP client. It prints no prompt. Leave it running only while a client is attached.

### Claude Desktop, local stdio

Claude Desktop can start a local server as a child process. The MCP docs describe `claude_desktop_config.json` at:

- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`
- Linux: `~/.config/Claude/claude_desktop_config.json`

A desktop app often does not inherit your shell `PATH`. Use absolute paths.

```json
{
  "mcpServers": {
    "callbound": {
      "command": "/absolute/path/to/uv",
      "args": ["--directory", "/absolute/path/to/callbound", "run", "callbound"]
    }
  }
}
```

Quit Claude Desktop completely and reopen it. The tool to call is `ping`. This config matches the `mcpServers` / `command` / `args` shape in the [MCP local-server guide](https://modelcontextprotocol.io/docs/2026-07-28/develop/connect-local-servers) and the [Python SDK host guide](https://py.sdk.modelcontextprotocol.io/get-started/real-host/). It was not launched against a live Claude Desktop while writing these docs.

Hosted Claude, ChatGPT, and Grok cannot attach to this stdio process. They need a public HTTPS MCP endpoint, and callbound does not listen on HTTP yet. [docs/agents.md](docs/agents.md).

## Docs

| | |
| --- | --- |
| Why this exists | [docs/why-callbound.md](docs/why-callbound.md) |
| Architecture, including the planned modules | [docs/architecture.md](docs/architecture.md) |
| Draft data schema | [docs/data-schema.md](docs/data-schema.md) |
| Privacy and what a provider sees | [docs/privacy-and-security-model.md](docs/privacy-and-security-model.md) |
| Self-hosting | [docs/self-hosting.md](docs/self-hosting.md) |
| Connecting agents | [docs/agents.md](docs/agents.md) |
| Planned bring-your-own-key agent | [docs/byok-agent.md](docs/byok-agent.md) |
| Contributing an importer | [docs/importers.md](docs/importers.md) |
| Roadmap | [ROADMAP.md](ROADMAP.md) |

## Contributing

Setup, tests, the contributor license agreement, and the DCO sign-off: [CONTRIBUTING.md](CONTRIBUTING.md).

Maintainers: [MAINTAINERS.md](MAINTAINERS.md). Behavior in community spaces: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Security

Vulnerability reports go through GitHub private vulnerability reporting, not a public issue: [SECURITY.md](SECURITY.md).

## License

callbound is free software. You can redistribute it and modify it under the terms of the GNU Affero General Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version. The license text is [LICENSE](LICENSE). The SPDX identifier is `AGPL-3.0-or-later`.

Source files carry `SPDX-License-Identifier: AGPL-3.0-or-later`. Section 14 of the license is what makes "any later version" an option, and only because the program says so here and in those headers.

Commits through [`ae96867a59e5e581d8d4608d619f146dadb1da1f`](https://github.com/netooran/callbound/commit/ae96867a59e5e581d8d4608d619f146dadb1da1f) (2 December 2026) were released under the MIT License. Those commits stay available under MIT. Check that revision out if you need the MIT tree. A checkout after the license change is under AGPL-3.0-or-later.

Contributions are under the [contributor license agreement](CLA.md). The project name is covered by [TRADEMARKS.md](TRADEMARKS.md).

The Python dependency `mcp` 2.3.0 is MIT-licensed and remains under its own license.
