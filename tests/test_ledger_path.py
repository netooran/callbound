# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later

from pathlib import Path

import pytest

from callbound.store.db import get_connection, ledger_path, reset_connection
from callbound.store.schema import get_category


@pytest.fixture(autouse=True)
def _close_ledger() -> None:
    reset_connection()
    yield
    reset_connection()


def test_default_ledger_is_a_file_that_survives_reopen(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("CALLBOUND_LEDGER", raising=False)
    monkeypatch.setenv("CALLBOUND_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("CALLBOUND_NOW", "2026-01-15T00:00:00Z")

    assert ledger_path() == str(tmp_path / "callbound.sqlite")
    connection = get_connection()
    connection.execute(
        "INSERT INTO transaction_categories (transaction_id, category) VALUES (?, ?)",
        ("txn_sample_001", "kept"),
    )
    connection.commit()
    reset_connection()

    assert (tmp_path / "callbound.sqlite").is_file()
    assert get_category(get_connection(), "txn_sample_001") == "kept"


def test_memory_ledger_is_an_explicit_opt_in(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CALLBOUND_LEDGER", ":memory:")
    monkeypatch.setenv("CALLBOUND_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("CALLBOUND_NOW", "2026-01-15T00:00:00Z")

    assert ledger_path() == ":memory:"
    connection = get_connection()
    connection.execute(
        "INSERT INTO transaction_categories (transaction_id, category) VALUES (?, ?)",
        ("txn_sample_001", "gone"),
    )
    connection.commit()
    reset_connection()

    assert get_category(get_connection(), "txn_sample_001") is None
    assert list(tmp_path.iterdir()) == []
