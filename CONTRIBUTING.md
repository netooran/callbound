# Contributing

callbound is early. The server exposes `ping`, `list_audit_log`, three gated writes, `approve_proposal`, and `decline_proposal`. Pull requests that add an importer, a read tool, or a doc correction are welcome. Pull requests that add a write without the approval rules below are not.

## Setup

Python 3.12 or newer, and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/netooran/callbound.git
cd callbound
uv sync
```

## Tests and lint

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

`uv run ruff format .` rewrites formatting. GitHub Actions runs the lint, the format check, and the tests on Ubuntu. The workflow is `.github/workflows/ci.yml`. Third-party actions there are pinned to commit SHAs. If you change a workflow, pin any new action the same way and set `persist-credentials: false` on `actions/checkout`.

## Branches and commits

- Do not commit on `main`. Open a pull request from a branch.
- Use [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `docs:`, `test:`, `ci:`, `chore:`.
- Keep each commit to one logical change.
- Do not commit `.env` files, database files, secrets, or real statements.
- Do not rewrite commits after they have been pushed. Add a new commit instead.

New Python files should start with:

```python
# Copyright (c) 2026 Your Name
# SPDX-License-Identifier: AGPL-3.0-or-later
```

The public license is AGPL-3.0-or-later. See the [README](README.md).

## Developer Certificate of Origin

Add a `Signed-off-by` trailer to each commit. `git commit -s` does this. The trailer means you certify the [Developer Certificate of Origin](https://developercertificate.org/), version 1.1. The text below is a verbatim copy of that certificate.

```text
Developer Certificate of Origin
Version 1.1

Copyright (C) 2004, 2006 The Linux Foundation and its contributors.

Everyone is permitted to copy and distribute verbatim copies of this
license document, but changing it is not allowed.

Developer's Certificate of Origin 1.1

By making a contribution to this project, I certify that:

(a) The contribution was created in whole or in part by me and I
    have the right to submit it under the open source license
    indicated in the file; or

(b) The contribution is based upon previous work that, to the best
    of my knowledge, is covered under an appropriate open source
    license and I have the right under that license to submit that
    work with modifications, whether created in whole or in part
    by me, under the same open source license (unless I am
    permitted to submit under a different license), as indicated
    in the file; or

(c) The contribution was provided directly to me by some other
    person who certified (a), (b) or (c) and I have not modified
    it.

(d) I understand and agree that this project and the contribution
    are public and that a record of the contribution (including all
    personal information I submit with it, including my sign-off) is
    maintained indefinitely and may be redistributed consistent with
    this project or the open source license(s) involved.
```

The DCO is requested. It is not a separate GitHub check. The CLA below is the check that can block a merge.

## Contributor license agreement

External contributions need a signature on [CLA.md](CLA.md). The agreement is a license grant so the maintainer can also license the contribution under other terms. You keep the copyright. The copy in the public repository is under AGPL-3.0-or-later.

On the pull request, comment with this body and nothing else:

```text
I have read the CLA Document and I hereby sign the CLA
```

The check accepts that comment only when the whole body is that sentence. Whitespace at the ends, including newlines, is ignored, and letter case does not matter. Any other text does not run the action. A comment on a pull request starts the job, and the shell step decides. A comment on an issue that is not a pull request does not start the job. [CLA.md](CLA.md) states the same rule the workflow uses.

One signature covers later pull requests from the same GitHub login. `netooran`, `dependabot[bot]`, and `github-actions[bot]` are allowlisted, so the maintainer does not sign their own pull requests. Signatures are stored in `signatures/version1/cla.json` on the branch `cla-signatures`, not on `main`. The file is committed there as `{"signedContributors": []}`. Do not edit it by hand. Do not protect `cla-signatures`. The workflow runs from the default branch via `pull_request_target`, so it starts enforcing after the workflow file is on `main`. It does not check out pull-request code. [CLA.md](CLA.md) names the pinned action. After merge, confirm the check with a throwaway pull request from a GitHub account that is not allowlisted, because a pull request from `netooran` does not exercise signing.

## Importers

Read [docs/importers.md](docs/importers.md) before writing a parser.

- Fixtures are synthetic. Never commit a real statement, even with names removed.
- An importer does not open network connections and does not call a model.
- One pull request, one file format.
- Settlement importers keep the payout UTR and the net amount in minor units.

To ask for a bank or gateway without writing the parser, use the "Importer or bank" issue form.

## Proposing a write

`tag_transaction`, `add_category_rule`, and `mark_transfer` are the registered writes. `approve_proposal` and `decline_proposal` decide a stored snapshot and do not invent a new write. Writes are a safety feature ([ROADMAP.md](ROADMAP.md), issues #9–#18), not the description of the product. A proposal for another write should be a feature issue before the code, and it should spell out:

- the exact call, including every argument
- the preview shown before anything is stored
- a client-supplied idempotency key
- the write stays pending until `approve_proposal` for that exact snapshot (a form with an explicit confirm checkbox when the client can show one, and a pending proposal that is not applied inside the write call)
- the honest limit: on a client that shows no confirmation prompt, the agent can call `approve_proposal` itself
- tests for an approved apply, a declined call that does not apply, a retry of the same key that does not apply again, and the same key used for a different call (refused)

Do not add a write that mutates state before `approve_proposal` for that snapshot. Do not rewrite imported source rows or statement hashes when applying a category or a transfer mark.

## Pull request checklist

- [ ] `uv run ruff check .` and `uv run ruff format --check .` pass
- [ ] `uv run pytest` passes
- [ ] Docs are updated when setup, schema, or behavior changes
- [ ] The diff has no secrets, real statements, or generated databases
- [ ] New Python files carry `SPDX-License-Identifier: AGPL-3.0-or-later`
- [ ] Commits have a `Signed-off-by` trailer
- [ ] You have signed [CLA.md](CLA.md), or your login is allowlisted
- [ ] A new write tool, if the pull request adds one, does not apply until `approve_proposal` for that exact snapshot, and is marked destructive
