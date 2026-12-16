# Architecture

The running code is small. This document separates that from the layout the rest of the roadmap is written against. If a path below is marked planned, it is not in the repository.

## What is in the tree

```text
src/callbound/
  __init__.py     package version, read from project metadata
  __main__.py     python -m callbound
  clock.py        UTC timestamps; tests pin CALLBOUND_NOW
  gate.py         confirm checkbox, or a pending proposal when the client cannot ask
  writes.py       tag_transaction, add_category_rule, mark_transfer
  reads.py        ungated list_audit_log
  server.py       stdio MCP server: ping, the three writes, approve, decline, audit log
  store/          SQLite sample ledger, overlays, audit log, idempotency keys
tests/            ping, the gate, the three write tools, and the five gate cases
```

`server.py` builds an `MCPServer` and calls `mcp.run(transport="stdio")`. It registers `ping`, `tag_transaction`, `add_category_rule`, `mark_transfer`, `approve_proposal`, `decline_proposal`, and `list_audit_log`. `ping` and `list_audit_log` are ungated. The three writes stage a change and leave it pending until `approve_proposal`. On a client with no confirmation prompt, the caller can approve its own write. `decline_proposal` drops a snapshot.

The dependency is `mcp` 2.3.0 (MIT). SQLite comes from the standard library. There is no HTTP server and no model client in the project dependencies.

## Planned layout

`store/` is in the tree for the sample ledger and the audit log. Ingest and query tools are not. These packages are the intended homes for later work. Do not add them as empty shells until the code that belongs there is real.

```text
src/callbound/
  importers/      one module per file layout, pure parsing
  agent/          bring-your-own-key agent (callbound.agent)
```

| Module | Role | Version |
| --- | --- | --- |
| `callbound.server` | MCP tools. stdio today. Streamable HTTP and OAuth 2.1 in v0.3. | now / v0.3 |
| `callbound.store` | Sample transactions, a category overlay, and the audit log. Statement ingest and reads are still later. Approved writes use this ledger. | now, ingest later |
| `callbound.importers` | Turn statement bytes into rows. No network, no model calls, no direct SQL. | v0.2 |
| `callbound.agent` | A client of the store. The operator supplies a model API key. Same repository. | v0.4 |

The agent module and the MCP server both talk to the store. Importers do not call a model, and the agent does not parse PDFs. That split is what keeps a model key out of the import path and keeps statement parsing testable without a network.

```mermaid
flowchart LR
  files[Statement files]
  importers[importers]
  store[store]
  mcp[MCP server]
  local[Local stdio clients]
  hosted[Hosted assistants]
  byok[BYOK agent module]
  provider[Model provider you chose]

  files --> importers --> store
  store --> mcp
  mcp --> local
  mcp --> hosted
  store --> byok
  local --> provider
  hosted --> provider
  byok --> provider
```

The arrows into "Model provider" are the honesty constraint. A tool result that an agent reads is sent to that provider as part of the conversation. callbound decides what the tool returns. The provider is whoever you connected. Details: [privacy and security](privacy-and-security-model.md).

## Transports

**stdio, today.** A local client starts the process and speaks JSON-RPC on stdin and stdout. The MCP authorization spec says an stdio implementation should not use the OAuth flow, and should take credentials from the environment. The server has no credentials. Anyone who can start the process can call its tools, including `approve_proposal`. On a client with no confirmation prompt, that caller can approve a write. That is the transport boundary.

**Streamable HTTP, planned for v0.3.** One POST endpoint, as in MCP revision 2026-07-28 of [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http). That revision removed the GET stream and protocol-level sessions. The spec also says a local listener should bind to `127.0.0.1`, and that the server must reject a bad `Origin` header. callbound should follow the revision that is current when the transport is implemented, and should not implement the older HTTP+SSE transport as the one it documents.

**OAuth 2.1, planned for the HTTP listener.** The [MCP authorization spec](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) (revision 2026-07-28) makes a protected MCP server an OAuth 2.1 resource server. The mechanism is based on OAuth 2.1 IETF draft `draft-ietf-oauth-v2-1-13`, plus protected-resource metadata (RFC 9728), resource indicators (RFC 8707), and bearer tokens (RFC 6750). Authorization is optional in MCP. It is in scope for callbound's published HTTP listener because hosted assistants connect from their own clouds, and an open HTTP port would otherwise expose the store. stdio stays outside that flow.

Hosted Claude, ChatGPT, and Grok reach a remote server over public HTTPS. A process on a home network is not that. [Agents](agents.md).

## Writes

Read tools, once they exist, are ungated. A write does not apply inside the write call (issues #9–#18). When the client declares form elicitation, the server returns a form with one confirm checkbox and the exact call. Checking it and retrying that same call applies the write. Decline and cancel store nothing. A client that cannot show the form gets a pending id, and nothing is written until `approve_proposal`. That tool is marked destructive so a host app can prompt before it runs. On a client that shows no confirmation, the caller can approve its own write. An approval is a digest of the tool name and the canonical arguments; a different tool, amount, record, or category does not match. The applied change, its idempotency row, and its `apply` audit row commit in one SQLite transaction. A retry of the same key records `replay` and does not write again. It is not a second product.

Imported source rows and the statement content hash stay as imported. A category or a transfer mark is an overlay.

## BYOK agent

Documented in [byok-agent.md](byok-agent.md). It lives in this repository as `callbound.agent`. It is not a hosted assistant, and it is not implemented. It uses the operator's key to call a model endpoint, and it uses the store for the numbers. It must not grow a private copy of the ledger.

## What is deliberately absent

- No account-linking by bank password.
- No container image yet. Self-hosting today is the stdio process. [Self-hosting](self-hosting.md).
- No telemetry client in the skeleton. Do not add one as a side effect of an importer or of the agent.
