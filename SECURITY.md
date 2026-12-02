# Security policy

## Supported versions

callbound has no stable release. The tree version is a pre-alpha skeleton.

| Version | Supported |
| --- | --- |
| 0.1.0.dev0 (current skeleton on `main`) | Development only. Fixes land on `main`. |
| Older versions | None have been released. |

## Reporting a vulnerability

Use GitHub private vulnerability reporting:

<https://github.com/netooran/callbound/security/advisories/new>

Do not open a public issue, and do not put exploit details in a pull request, until a maintainer has acknowledged the report.

That page accepts reports only after private vulnerability reporting is enabled on the repository. If GitHub will not take the report, do not post the details in public.

## Scope

These count as security issues, including for code that is not in the skeleton yet:

- An approval bypass: ledger state changes without an accepted confirmation of that exact call.
- An approval for one canonical call being accepted for a different call.
- An idempotency bug: one client key applying two different calls, or a retry applying a write a second time.

The current server has no ledger and no write tools. `ping` does not change state.

Out of scope:

- stdio has no network authentication. A local process that can start the server can call its tools. That is the transport boundary, not a bypass.
- Denial of service against a process the reporter already runs on their own machine.

## Response

There is no published response time. No security release has been tagged.
