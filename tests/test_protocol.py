"""Real stdio MCP handshake and subprocess protocol framing, without API traffic."""

import asyncio
import sys
from importlib.metadata import version

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def test_stdio_roundtrip_discovery_schema_and_resource() -> None:
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "flighty_mcp"], env={"FLIGHTY_ALLOW_WRITES": "false"}
    )
    async with (
        asyncio.timeout(20),
        stdio_client(params) as (read, write),
        ClientSession(read, write) as session,
    ):
        initialized = await session.initialize()
        assert initialized.server_info.name == "flighty"
        assert initialized.server_info.version == version("flighty-mcp")
        tools = await session.list_tools()
        assert len(tools.tools) == 28
        assert all(tool.annotations.read_only_hint for tool in tools.tools)
        assert "FLIGHTY_ALLOW_WRITES=false" in initialized.instructions
        assert "get_endpoint_catalog" in initialized.instructions
        assert "explicit user approval" in initialized.instructions
        catalog = (await session.call_tool("get_endpoint_catalog", {})).structured_content
        assert catalog["disabled_tools"]["delete_flight"] == [
            "FLIGHTY_ALLOW_WRITES=true",
            "FLIGHTY_ALLOW_DESTRUCTIVE_WRITES=true",
        ]
        # A stale client can still call by name. Return remediation even without a token.
        blocked = await session.call_tool("delete_flight", {})
        assert blocked.is_error
        message = blocked.content[0].text
        assert "FLIGHTY_ALLOW_WRITES=true" in message
        assert "FLIGHTY_ALLOW_DESTRUCTIVE_WRITES=true" in message
        assert "restart" in message and "refresh" in message
        assert "explicit" in message and "server owner" in message
        result = await session.call_tool("get_schema", {"name": "SyncRequestProto"})
        assert not result.is_error
        assert result.structured_content["name"] == "SyncRequestProto"
        resource = await session.read_resource("flighty://schema/SyncRequestProto")
        assert "SyncRequestProto" in resource.contents[0].text
