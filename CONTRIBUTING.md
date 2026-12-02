# Contributing

## Setup

Python 3.12 or newer, and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/netooran/callbound.git
cd callbound
uv sync
```

## Checks

```bash
uv run ruff check .
uv run ruff format --check .
uv run ruff format .
uv run pytest
```

GitHub Actions runs the lint, the format check, and the tests on Ubuntu.

## Branches and commits

- Do not commit on `main`. Open a pull request from a branch.
- Use [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `docs:`, `test:`, `ci:`, `chore:`.
- Keep each commit to one logical change.
- Do not commit `.env` files, database files, secrets, or real statements.
- Do not rewrite commits after they have been pushed. Add a new commit instead.

## Proposing a write tool

The skeleton has no write tools. A proposal for one should be a feature issue before the code, and it should spell out:

- the exact call, including every argument
- the preview shown before anything is stored
- a client-supplied idempotency key
- approval of that exact call (a form with an explicit confirm checkbox, and a pending proposal that is not auto-applied when the client cannot ask)
- tests for an approved apply, a declined call that does not apply, a retry of the same key that does not apply again, and the same key used for a different call (refused)

Do not add a write that mutates state before that approval.

## Pull request checklist

- [ ] `uv run ruff check .` and `uv run ruff format --check .` pass
- [ ] `uv run pytest` passes
- [ ] Docs are updated when setup or behavior changes
- [ ] The diff has no secrets, real statements, or generated databases
- [ ] A new write tool, if the pull request adds one, cannot apply without approval of that exact call
