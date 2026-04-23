"""MCP server for hw-sw-bridge. Exposes send_message and wait_for_message tools."""

from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from mcp.server.fastmcp import FastMCP

from hw_sw_bridge.peer import send, serve_inbox

INBOX: asyncio.Queue[dict] = asyncio.Queue()
PEER_HOST: str = os.environ.get("HW_SW_PEER", "")
PORT: int = int(os.environ.get("HW_SW_PORT", "8765"))


@asynccontextmanager
async def lifespan(_: FastMCP) -> AsyncIterator[dict]:
    task = asyncio.create_task(serve_inbox(INBOX, PORT))
    try:
        yield {}
    finally:
        task.cancel()


mcp = FastMCP("hw-sw-bridge", lifespan=lifespan)


@mcp.tool()
async def send_message(text: str) -> str:
    """Send a text message to the peer laptop over Tailscale."""
    if not PEER_HOST:
        return "error: HW_SW_PEER env var not set"
    return await send(PEER_HOST, PORT, text)


@mcp.tool()
async def wait_for_message(timeout_sec: float = 60) -> str:
    """Block until a message arrives from the peer laptop, or timeout."""
    try:
        msg = await asyncio.wait_for(INBOX.get(), timeout=timeout_sec)
        return f"[{msg['timestamp']}] {msg['from']}: {msg['text']}"
    except asyncio.TimeoutError:
        return f"(no message within {timeout_sec}s)"


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
