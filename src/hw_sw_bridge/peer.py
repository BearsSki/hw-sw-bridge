"""WebSocket peer — sends and receives messages over Tailscale."""

from __future__ import annotations

import asyncio
import json
import socket
import uuid
from datetime import datetime, timezone

import websockets

HOSTNAME: str = socket.gethostname()


async def serve_inbox(queue: asyncio.Queue, port: int) -> None:
    async def handler(ws):
        async for raw in ws:
            try:
                await queue.put(json.loads(raw))
            except json.JSONDecodeError:
                pass

    async with websockets.serve(handler, "0.0.0.0", port):
        await asyncio.Future()


async def send(peer_host: str, port: int, text: str) -> str:
    msg = {
        "id": str(uuid.uuid4()),
        "from": HOSTNAME,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "text": text,
    }
    uri = f"ws://{peer_host}:{port}"
    try:
        async with websockets.connect(uri, open_timeout=5) as ws:
            await ws.send(json.dumps(msg))
        return f"sent {msg['id'][:8]} to {peer_host}"
    except Exception as e:
        return f"error sending to {peer_host}: {e}"
