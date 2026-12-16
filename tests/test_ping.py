# Copyright (c) 2026 Sarath VS
# SPDX-License-Identifier: AGPL-3.0-or-later

import sys
from pathlib import Path

import pytest
from mcp import Client
from mcp.client.stdio import StdioServerParameters

from callbound import __version__
from callbound.server import mcp

REPO_ROOT = Path(__file__).resolve().parents[1]

TOOL_NAMES = [
    "ping",
    "approve_proposal",
    "decline_proposal",
    "tag_transaction",
    "add_category_rule",
    "mark_transfer",
    "list_audit_log",
]


@pytest.mark.anyio
async def test_registered_tools_include_ping() -> None:
    async with Client(mcp, raise_exceptions=True) as client:
        listed = await client.list_tools()
        assert [tool.name for tool in listed.tools] == TOOL_NAMES
        tool = listed.tools[0]
        assert tool.title == "Ping"
        assert tool.annotations is not None
        assert tool.annotations.read_only_hint is True
        assert tool.annotations.idempotent_hint is True
        assert tool.annotations.destructive_hint is False
        assert tool.annotations.open_world_hint is False
        approve = listed.tools[1]
        decline = listed.tools[2]
        assert approve.title == "Approve proposal"
        assert decline.title == "Decline proposal"
        for decision in (approve, decline):
            assert decision.annotations is not None
            assert decision.annotations.read_only_hint is False
            assert decision.annotations.destructive_hint is True
            assert decision.annotations.idempotent_hint is True
            assert decision.annotations.open_world_hint is False
        for name in ("tag_transaction", "add_category_rule", "mark_transfer"):
            write = next(tool for tool in listed.tools if tool.name == name)
            assert write.annotations is not None
            assert write.annotations.read_only_hint is False
            assert write.annotations.destructive_hint is True
            assert write.annotations.idempotent_hint is True
            assert write.annotations.open_world_hint is False
        audit = next(tool for tool in listed.tools if tool.name == "list_audit_log")
        assert audit.annotations is not None
        assert audit.annotations.read_only_hint is True
        assert audit.annotations.destructive_hint is False
        assert audit.annotations.idempotent_hint is True

        result = await client.call_tool("ping", {})

    assert result.is_error is False
    assert result.structured_content == {
        "status": "ok",
        "name": "callbound",
        "version": __version__,
    }
    assert __version__ == "0.1.0.dev0"


@pytest.mark.anyio
async def test_ping_over_stdio() -> None:
    parameters = StdioServerParameters(
        command=sys.executable,
        args=["-m", "callbound"],
        cwd=REPO_ROOT,
    )
    async with Client(parameters) as client:
        listed = await client.list_tools()
        result = await client.call_tool("ping", {})

    assert [tool.name for tool in listed.tools] == TOOL_NAMES
    assert result.is_error is False
    assert result.structured_content == {
        "status": "ok",
        "name": "callbound",
        "version": "0.1.0.dev0",
    }
