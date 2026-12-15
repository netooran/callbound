# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later

import pytest

from callbound.clock import format_utc, now_iso, parse_instant


def test_fixed_clock_is_utc_text(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CALLBOUND_NOW", "2026-01-15T00:00:00Z")
    assert now_iso() == "2026-01-15T00:00:00Z"


def test_offset_and_naive_instants_become_utc() -> None:
    assert format_utc(parse_instant("2026-01-15T05:30:00+05:30")) == "2026-01-15T00:00:00Z"
    assert format_utc(parse_instant("2026-01-15T00:00:00")) == "2026-01-15T00:00:00Z"
    assert format_utc(parse_instant("2026-01-15T00:00:00+00:00")) == "2026-01-15T00:00:00Z"
