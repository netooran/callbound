# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Refusals that leave the ledger unchanged."""


class LedgerError(Exception):
    """The operation was refused. Callers that began a transaction roll it back."""


class ApprovalMismatch(LedgerError):
    """An approval for one call was presented for a different call."""


class IdempotencyConflict(LedgerError):
    """An idempotency key was reused with arguments that do not match."""
