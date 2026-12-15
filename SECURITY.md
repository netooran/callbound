# Security policy

## Supported versions

callbound has no stable release. The tree version is pre-alpha. The stdio server exposes `ping`, `list_audit_log`, `tag_transaction`, `add_category_rule`, `mark_transfer`, `approve_proposal`, and `decline_proposal`.

| Version | Supported |
| --- | --- |
| 0.1.0.dev0 (current skeleton on `main`) | Development only. Fixes land on `main`. |
| Older commits | No release has been tagged. The MIT tree through `ae96867a59e5e581d8d4608d619f146dadb1da1f` is historical. |

## Reporting a vulnerability

Use GitHub private vulnerability reporting:

<https://github.com/netooran/callbound/security/advisories/new>

Do not open a public issue, and do not put exploit details in a pull request, until a maintainer has acknowledged the report. Do not send vulnerability details to the conduct address in [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

That page accepts reports only after private vulnerability reporting is enabled on the repository. If GitHub will not take the report, do not post the details in public. Wait, and say so in a public issue without the details, or email [sarathexperiments@gmail.com](mailto:sarathexperiments@gmail.com) to ask for the channel only. Do not include the vulnerability itself in that email unless the maintainer has told you the private reporting page is unavailable.

## Scope

These count as security issues, including for code that is not in the skeleton yet. The model is described in [docs/privacy-and-security-model.md](docs/privacy-and-security-model.md).

- The HTTP listener, once it exists, accepts a request without the authentication the docs require, or accepts a token meant for a different resource.
- A tool returns statement data to a caller who was not given that access.
- An importer reads a path other than the file it was given, or sends file bytes off the machine.
- An approval bypass: ledger state changes inside a write call, before `approve_proposal` for that snapshot. A caller invoking `approve_proposal` on a host that shows no confirmation prompt is the documented behaviour, not this bug.
- An approval for one canonical call being accepted for a different call.
- An idempotency bug: one client key applying two different calls, or a retry applying a write a second time.
- A committed fixture, log, or error path that contains a real statement or a live credential.

The current server keeps a local sample ledger. `ping` and `list_audit_log` do not change it. A write stays pending until `approve_proposal`. `ping` does not return financial data.

## Out of scope

- The model provider received rows you asked an agent to read. That disclosure is described in the privacy doc. A bug that sends rows somewhere you did not ask is in scope.
- stdio has no network authentication. A local process that can start the server can call its tools. That is the transport boundary while the server is local. It is in scope if a future HTTP listener treats "no token" as "local stdio".
- Denial of service against a process the reporter already runs on their own machine.
- A missing feature from the roadmap, with no security impact.

## Response

There is no published response time. No security release has been tagged.
