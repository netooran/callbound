## Summary

## How to test

- [ ] `uv run ruff check .`
- [ ] `uv run ruff format --check .`
- [ ] `uv run pytest`

## Checklist

- [ ] No secrets, real statements, or generated databases in the diff
- [ ] Docs updated if setup, schema, or behavior changed
- [ ] New Python files carry `SPDX-License-Identifier: AGPL-3.0-or-later`
- [ ] Commits include a `Signed-off-by` trailer (DCO)
- [ ] CLA signed, or the author is on the allowlist (https://github.com/netooran/callbound/blob/main/CLA.md)
- [ ] Any new workflow action is pinned to a full commit SHA, with `persist-credentials: false` on checkout
- [ ] Any new write tool shows the exact call and does not apply it before approval
