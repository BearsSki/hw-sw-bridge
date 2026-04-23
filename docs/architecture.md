# Architecture

## Layers

```
Claude Code (client)
      │ stdio (MCP protocol)
      ▼
MCP server (this repo)
      │
      │ exposes tools:  send_message, wait_for_message
      │
      ▼
WebSocket peer  ──── WebSocket over Tailscale ────►  WebSocket peer
      │                                                    │
      └─ bound to Tailscale IP :8765                       └─ bound to peer Tailscale IP :8765
```

## Why these choices

- **Tailscale** — WireGuard under the hood. Handles encryption, device identity, NAT traversal. No ports to forward, no certs to manage.
- **WebSocket** — bidirectional, async-friendly, survives idle connections with ping/pong, trivial to implement in Python.
- **MCP** — native tool integration into Claude Code. Tools show up in the tool list automatically.
- **Peer-to-peer** — no broker, no third machine. Each laptop runs both a server (listening for incoming) and a client (for outgoing).

## Message format

```json
{
  "id": "uuid4",
  "from": "seansmythe",
  "to": "seans-macbook-pro-2",
  "timestamp": "2026-04-23T15:30:00Z",
  "text": "message body"
}
```

## Not in v1

- File transfer
- Multiple peers (more than 2)
- Message history persistence
- Interface-spec sharing protocol
