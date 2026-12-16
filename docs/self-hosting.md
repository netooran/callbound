# Self-hosting

callbound is self-hosted. You run the process. The records, once the store exists, stay on a disk you administer. There is no callbound service to create an account on.

## What you can run today

The quickstart in the [README](../README.md) is the whole deployment:

```bash
git clone https://github.com/netooran/callbound.git
cd callbound
uv sync
uv run callbound
```

That process speaks MCP on stdin and stdout. It answers `ping` and `list_audit_log`, and it can stage `tag_transaction`, `add_category_rule`, and `mark_transfer`, then approve or decline that snapshot. It binds no port and stores no statements. `ping` does not create a database file. The first ledger call creates `${CALLBOUND_DATA_DIR:-./.callbound}/callbound.sqlite`. Set `CALLBOUND_DATA_DIR` to an absolute path. `.callbound` is relative to the folder the process starts in, so a host that launches from another folder opens a different empty ledger. `CALLBOUND_LEDGER` picks a different file. `CALLBOUND_LEDGER=:memory:` keeps the ledger in memory for that connection only. On a client that shows no confirmation prompt, the caller can approve its own pending snapshot. Python 3.12 or newer and [uv](https://docs.astral.sh/uv/) are the runtime requirements. Tests:

```bash
uv run pytest
```

A container image, a compose file, and a systemd unit are not in the repository. Packaging is v0.4 on the [roadmap](../ROADMAP.md).

## What self-hosting is meant to become

v0.1 adds a local SQLite file seeded from fictional samples. v0.2 adds importers for files you supply. v0.4 is the packaging pass: a data directory you choose, a way to back it up, and a way to upgrade the process without losing that directory.

The ledger file is created on the first ledger call. Statement bytes are not stored yet.

```text
${CALLBOUND_DATA_DIR:-./.callbound}/
  callbound.sqlite
  files/                 original statement bytes, if retention is confirmed
```

`.gitignore` ignores `.callbound/`, `*.db`, `*.sqlite`, and `*.sqlite3`. The data directory should stay out of git. Do not point it at a synced folder unless you mean for those statements to be copied to that sync provider.

Backups, once the file exists, are a copy of that directory taken while the process is stopped, or a SQLite backup of the database. `ping` does not create the file. A ledger call does.

Upgrades are `git pull` and `uv sync` until a release process exists. There are no git tags and no GitHub releases. The version string `0.1.0.dev0` is the tree version, not a release.

## Publishing the process

Local clients use stdio and do not need a port. [Agents](agents.md).

A hosted assistant connects from that vendor's cloud to a public HTTPS URL. Giving it access means you intend to publish the HTTP listener (planned, v0.3) through a tunnel or a reverse proxy you run. The listener should bind to localhost, and the proxy should be the thing on the public interface. OAuth 2.1, as the MCP spec defines it, is part of that published listener. Turning the proxy on without the auth work would expose the store. Do not do that. The auth work is not implemented, so there is nothing to publish today.

The proxy or tunnel operator can see the HTTP requests. That is a separate trust from the model provider who sees tool results. Both are outside the database file.

## AGPL and a modified server

The program is licensed under AGPL-3.0-or-later. [LICENSE](../LICENSE).

Section 13 covers remote network use of a **modified** version. If you modify callbound, and users interact with that modified version remotely over a network, section 13 requires that modified version to offer those users the corresponding source, from a network server, at no charge. Section 13 is the binding text. This paragraph only points at it.

Running the unmodified process for yourself, over stdio, on your own machine, is the setup this repository documents today.
