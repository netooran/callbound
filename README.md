# callbound

[![CI](https://github.com/netooran/callbound/actions/workflows/ci.yml/badge.svg)](https://github.com/netooran/callbound/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/downloads/)

callbound will be a local [MCP](https://modelcontextprotocol.io) server over stdio. It will read fictional bank and card statements, and it will apply a write only after the user approves that exact call. Writes are intended to be idempotent, with an audit log of proposals, decisions, and applies.

**Status: pre-alpha, under construction.** This repository is the skeleton. The process starts, speaks stdio, and exposes `ping`. It does not ingest statements, query a ledger, or write anything.

The Python dependency is `mcp` 2.3.0, which was the current release on PyPI on 2 December 2026.

## Quickstart

Python 3.12 or newer, and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/netooran/callbound.git
cd callbound
uv sync
uv run pytest
uv run callbound
```

`uv run callbound` waits on stdin for an MCP client. It does not print a prompt. `uv run pytest` is the check that the process starts and that `ping` returns the package version.

### Claude Desktop

Add this to the desktop app's MCP config. Replace the directory with the checkout. `uv` has to be on the PATH that the app uses.

```json
{
  "mcpServers": {
    "callbound": {
      "command": "uv",
      "args": ["--directory", "/absolute/path/to/callbound", "run", "callbound"]
    }
  }
}
```

### Claude Code

```json
{
  "mcpServers": {
    "callbound": {
      "type": "stdio",
      "command": "uv",
      "args": ["--directory", "/absolute/path/to/callbound", "run", "callbound"]
    }
  }
}
```

Whether those hosts launch this skeleton was not verified. The tool to call is `ping`.

## Tools

| Tool | Behavior |
| --- | --- |
| `ping` | Returns `status`, `name`, and `version`. Read-only. No ledger access. |

## Roadmap

Milestones are the roadmap: <https://github.com/netooran/callbound/milestones>

That list is empty until milestones are opened. Nothing beyond this skeleton is in the tree.

## Contributing and security

Setup, checks, commit style, and how to propose a write tool: [CONTRIBUTING.md](CONTRIBUTING.md).

Vulnerability reports use private GitHub reporting, not a public issue: [SECURITY.md](SECURITY.md).

Behavior in community spaces: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## License

[MIT](LICENSE)
