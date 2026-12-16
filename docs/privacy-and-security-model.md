# Privacy and security model

callbound stores financial records so an agent can query them. This page says where those records sit, who else sees a query result, and which controls exist today. Planned controls are labelled as plans.

## Roles

- **You**, running the process, hold the files and the database on a machine you choose.
- **callbound** is that process. It answers `ping` and `list_audit_log` without changing the ledger. A ledger call stores sample rows, and `approve_proposal` can store a category, a rule, or a transfer mark.
- **An MCP client** is the agent host: Claude Desktop over stdio, a hosted assistant, or the planned built-in agent.
- **The model provider** is whoever that client sends the conversation to. That is Anthropic, OpenAI, xAI, or another endpoint you selected. callbound does not choose them for you, except in the planned bring-your-own-key module, where the endpoint is the one you configured.

## What is true today

The skeleton's own code does not open a network connection and does not call a model. `ping` returns three fields: `status`, `name`, and `version`, and it does not open the ledger. The first ledger call creates `$CALLBOUND_DATA_DIR/callbound.sqlite` (`CALLBOUND_DATA_DIR` defaults to `.callbound`). Set `CALLBOUND_DATA_DIR` to an absolute path. `.callbound` is relative to the folder the process starts in, so a host that launches from another folder opens a different empty ledger. Set `CALLBOUND_LEDGER` to choose another file, or `CALLBOUND_LEDGER=:memory:` to keep the ledger only for that connection. There is still no statement parser.

stdio has no authentication. A person who can start the process can call `ping`. The MCP authorization spec tells stdio servers not to use the OAuth flow. That is acceptable here because the tool exposes no financial data. It will not be acceptable as the only control once the process holds statements and listens on a network port.

This repository has no telemetry client. Do not add one in passing.

## The hop callbound does not control

An agent that calls a tool receives the tool result and sends it to the model provider as part of the prompt. callbound can limit what the tool returns. It cannot stop the provider from receiving what the client forwarded, and it cannot see what the provider stores or trains on after that.

So:

- A local Claude Desktop that calls a future `search` tool will send the matching rows to Anthropic if that is the account behind Desktop.
- ChatGPT and Grok do the same with their providers.
- The planned built-in agent is the one case where this process itself opens the connection. It will send the conversation, including tool results, to the endpoint named in your configuration, using your key. [BYOK agent](byok-agent.md).

Uploading statements into callbound is not the same as uploading them into a vendor chat. The archive stays in the store you run. A query you actually run still discloses the rows the tool returned, to the provider behind that query.

Do not put a secret, a full card number, or a credential in a narration and then ask an agent to read it back if you are not willing for that provider to see it.

## Statement files

Statements are sensitive even when the schema stores only some columns. The draft schema proposes keeping the original bytes in the local data directory, gitignored, plus a SHA-256 of those bytes. That proposal is not built. See [data schema](data-schema.md).

Fixtures in git are synthetic. A redacted real statement is still a real statement and does not belong in the repository, in an issue, or in a pull request. [Importers](importers.md).

There is no encryption-at-rest implementation. This document does not promise one. The sample ledger is stored in the local data directory. The protection is the file permissions of the account that runs the process, unless a future version documents a real encryption design.

## Planned network controls

v0.3 adds a Streamable HTTP listener and OAuth 2.1 as the MCP authorization spec defines it (revision 2026-07-28, based on OAuth 2.1 draft `draft-ietf-oauth-v2-1-13`). The intended defaults:

- Bind to `127.0.0.1` unless publishing is explicitly turned on.
- Reject a missing or bad `Origin` header, as the Streamable HTTP spec requires, to blunt DNS rebinding.
- Require a bearer token on the published listener, issued for this resource (RFC 8707 audience binding, as the MCP spec requires).
- Keep stdio available for local clients, without treating "I could start the process" as a network login.

A home machine is not reachable by hosted assistants until you put a tunnel or reverse proxy in front of that listener. The tunnel operator then sees the HTTP traffic. [Agents](agents.md).

## Writes

Reads are planned to be ungated: search, filter, and totals should work as soon as the server is connected (issues #6–#8).

Writes that tag a category, add a rule, or mark a transfer do not apply inside the write call (issues #9–#18). A client that can show a form gets a confirm checkbox. A client that cannot gets a pending snapshot, and `approve_proposal` is the only step that applies it. `approve_proposal`, `decline_proposal`, `tag_transaction`, `add_category_rule`, and `mark_transfer` are marked destructive so a host app can prompt before they run. On a client that shows no confirmation, no form and no tool-approval prompt, the caller can invoke `approve_proposal` and change the ledger. The gate does not stop a confused or hostile agent. Decline and cancel leave the data unchanged. An approval for one set of arguments does not apply to a different call. A repeated idempotency key does not apply a second time. `tag_transaction`, `add_category_rule`, and `mark_transfer` are the registered writes.

The gate does not stop a read from reaching the model provider. A write call by itself does not mutate the ledger. `approve_proposal` does.

## Out of scope for a vulnerability report

- The provider received rows you asked an agent to read. That is the hop above.
- stdio has no login, on a machine you already control. A person who can start the process can call its tools. On a client with no confirmation prompt, that caller can approve a write. That is the local transport boundary.
- Denial of service against a process you started yourself.

## In scope, including for code that is not written yet

- A published listener without the authentication the docs say it has.
- A tool that returns statement data to a client that did not present the credential the HTTP listener requires.
- An approval bypass, or an approval reused for a different call.
- An importer that reads a path outside the file the user selected, or that exfiltrates file bytes.
- A log line, an error report, or a fixture that contains a real statement or a model API key.

Reporting: [SECURITY.md](../SECURITY.md).
