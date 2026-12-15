# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Clock for ledger timestamps.

Tests set CALLBOUND_NOW to a fixed ISO-8601 instant. The value is always
stored in UTC, so a timezone on the machine cannot change the text.
"""

import os
from datetime import UTC, datetime

_ENV = "CALLBOUND_NOW"


def now() -> datetime:
    """Return the current instant in UTC, or CALLBOUND_NOW when it is set."""
    raw = os.environ.get(_ENV)
    if raw:
        return parse_instant(raw)
    return datetime.now(UTC)


def now_iso() -> str:
    """UTC timestamp with a Z suffix and no fractional seconds."""
    return format_utc(now())


def parse_instant(raw: str) -> datetime:
    """Parse an ISO-8601 instant and convert it to UTC.

    A trailing Z is UTC. A value with no timezone is UTC, not the machine's
    local zone.
    """
    text = raw.strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def format_utc(moment: datetime) -> str:
    """Format a datetime as UTC `YYYY-MM-DDTHH:MM:SSZ`."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    moment = moment.astimezone(UTC)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")
