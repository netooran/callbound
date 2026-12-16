# Roadmap

This file is the roadmap. GitHub milestones should follow it. The README links here and does not keep its own list.

callbound is pre-alpha. The stdio server today exposes `ping`, `list_audit_log`, `tag_transaction`, `add_category_rule`, `mark_transfer`, `approve_proposal`, and `decline_proposal`. Versions below are the order of work, not dates, and not a promise that the current tree already does the later items.

Indian bank, card, and payment-gateway files are how the store gets built. Matching a settlement payout to the bank credit by UTR is the flagship demo, in v0.6. Approval-gated writes are a safety control on later mutations, tracked in v0.5, not the description of the product.

Issue numbers below are the open issues as of 12 December 2026. This file does not edit GitHub. The pull request that introduced it lists the milestone moves for the maintainer.

## v0.1 Foundations

A local store a person can query from the stdio server, filled from fictional sample files. No remote transport and no real-bank importer yet.

- The skeleton, CI, and the license change are already on `main` or in the docs pull request.
- Fictional Indian-style sample bank and card CSVs (#4).
- Ingest those samples into a local SQLite file using the schema in [docs/data-schema.md](docs/data-schema.md) (#5). Amounts as integer minor units.
- Ungated read tools: search (#6), filter (#7), totals (#8). Reads do not ask for approval.

#24 (pin GitHub Actions to commit SHAs) is done in the docs pull request. The maintainer can close it after that pull request merges. It does not need a new milestone.

## v0.2 Importers

Real file layouts, still synthetic fixtures only. See [docs/importers.md](docs/importers.md).

No open issue covers this version yet. The work is:

- An importer interface: bytes in, normalised rows and errors out, no network calls.
- A bank CSV importer and a bank PDF importer for Indian statement exports.
- A card-statement importer.
- Razorpay and Cashfree settlement importers. Each payout row keeps the bank reference (UTR) the gateway prints, plus gross, fee, tax, and net in minor units.
- Room in the schema to attach the payout to a bank credit. The matching demo itself is v0.6.

## v0.3 Agent access

Remote MCP so a hosted assistant can connect to a store you published on purpose.

- [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) as defined in MCP revision 2026-07-28 (one POST endpoint, no protocol-level session, no GET stream). Later revisions of the spec win when they land.
- Authorization as in the [MCP authorization spec](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) for that same revision: the server is an OAuth 2.1 resource server. OAuth 2.1 there is IETF draft `draft-ietf-oauth-v2-1-13`, not a finished RFC. Follow the MCP revision current at implementation time.
- Bind to localhost unless the operator turns on a published listener. Validate `Origin`. See [docs/agents.md](docs/agents.md) for why a home machine still needs a tunnel or reverse proxy on public HTTPS.
- stdio stays the local transport. The MCP spec says stdio should not use this OAuth flow.

No open issue covers this version yet.

## v0.4 Self-host and the BYOK agent

- Packaging for running the process yourself: data directory, backup, upgrade. Still no hosted service. [docs/self-hosting.md](docs/self-hosting.md).
- The bring-your-own-key agent as `callbound.agent` in this repository. [docs/byok-agent.md](docs/byok-agent.md). It is a client of the same store. The person running it supplies the model key.

No open issue covers this version yet.

## v0.5 Gated writes

Safety for mutations. Existing issues #9 through #18. A write shows the exact call and stays pending until `approve_proposal`. It does not apply inside the write call. On a client that shows no confirmation prompt, the agent can call `approve_proposal` itself. The same idempotency key does not apply twice, and an approval does not transfer to a different call.

| Issue | What it adds |
| --- | --- |
| #9 | `tag_transaction` |
| #10 | `add_category_rule` |
| #11 | `mark_transfer` |
| #12 | Confirm with a checkbox when the client supports form elicitation |
| #13 | Pending proposal when the client cannot ask |
| #14 | Bind the approval to the exact tool and arguments |
| #15 | Required idempotency keys |
| #16 | Audit log of propose, decide, apply, and replay |
| #17 | Ungated `list_audit_log` |
| #18 | Tests for the five write-gate cases |

Categories and transfer marks are overlays. They must not rewrite the imported source row or the statement hash. [docs/data-schema.md](docs/data-schema.md).

## v0.6 Demo, docs, and evals

The showcase is a settlement payout matched to a bank credit by UTR, on synthetic data, with no model API key required for the scripted path.

| Issue | What it asked for | How to read it now |
| --- | --- | --- |
| #19 | Scripted demo with no API key | Retarget the script to the reconciliation demo. Keep a write-gate scene if writes exist, as a safety check. |
| #20 | A short recording using fictional data | Record the reconciliation demo. |
| #21 | README that lists the tools that actually shipped | This docs pass rewrote the skeleton README. #21 stays open until the README lists real read and write tools. |
| #22 | Evals that a write stayed pending until `approve_proposal`, that those tools are destructive so the host can prompt, and that a retry did not apply twice | Keep. A host that shows no confirmation prompt lets the agent call `approve_proposal` itself; the eval must not treat that as a person having approved. Add tasks for "the UTR match is right" only after the match exists. |
| #23 | Try a real Claude app and write down what happened | Keep. Include a hosted connector only after v0.3 exists. Do not use a real statement. |

The issue bodies were written when the demo was the write gate. The maintainer should edit #19–#23 so a new reader sees reconciliation as the demo and the write gate as a safety property.

## Where the open issues sit

| Issue | Title | Milestone on 12 Dec 2026 | Move to |
| --- | --- | --- | --- |
| #4 | Fictional sample bank and card CSVs | v0.1 core read tools | v0.1 Foundations |
| #5 | Ingest samples into SQLite | v0.1 core read tools | v0.1 Foundations |
| #6 | Ungated search | v0.1 core read tools | v0.1 Foundations |
| #7 | Ungated query and filter | v0.1 core read tools | v0.1 Foundations |
| #8 | Ungated totals | v0.1 core read tools | v0.1 Foundations |
| #9–#18 | Gated writes, audit, tests | v0.2 gated writes | v0.5 Gated writes |
| #19 | Scripted demo | v0.3 demo + docs | v0.6 Demo, docs, and evals |
| #20 | Recorded demo | v0.3 demo + docs | v0.6 Demo, docs, and evals |
| #21 | README that matches shipped tools | v0.3 demo + docs | v0.6 Demo, docs, and evals |
| #22 | Evals harness | v0.4 evals | v0.6 Demo, docs, and evals |
| #23 | Try real Claude apps | v0.4 evals | v0.6 Demo, docs, and evals |
| #24 | Pin GitHub Actions | v0.1 core read tools | Close after the docs pull request merges |

v0.2 Importers, v0.3 Agent access, and v0.4 Self-host and the BYOK agent have no issues yet. File those from the bullets above. Do not reopen the old milestone names once the issues have moved.
