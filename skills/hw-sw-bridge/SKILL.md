---
name: hw-sw-bridge
description: Use this skill when coordinating with the other Claude agent across the hw-sw-bridge tunnel. Triggers when you finish a task the peer should know about, need information only the peer has, receive an incoming message that needs response, or the user asks something only the other side can answer. This is a two-laptop project — Windows owns FPGA hardware (Vivado, Vitis, Saleae, UART), macOS owns the iOS app (Xcode, Swift).
---

# hw-sw-bridge — agent-to-agent coordination

Two Claude agents on two laptops, connected by an encrypted Tailscale tunnel, exchanging messages to co-design an iOS-to-FPGA system.

## Figure out your role first

Check the hostname on startup:

- Windows / `seansmythe` → **HW agent** (FPGA side)
- macOS / `seans-macbook-pro-2` → **SW agent** (iOS app side)

Tools available (from the `hw-sw-bridge` MCP server):

- `send_message(text)` — send text to the peer laptop
- `wait_for_message(timeout_sec)` — block until a message arrives, up to N seconds

**Transport:** WebSocket on TCP port `8765`, bound to each laptop's Tailscale IP (`100.77.62.85` on Windows, `100.114.22.33` on Mac). You won't call this directly — the MCP tools handle it — but it's useful for troubleshooting (`netstat`, firewall rules).

## When to send proactively

**HW agent (Windows) sends when:**
- Vivado synthesis or implementation completes (include: success/fail, timing, bitstream path)
- A register map changes — push the new interface spec so SW can update the app
- UART protocol changes (new command opcodes, format changes)
- Firmware builds + flashes OK — SW can now test against live hardware
- You captured Saleae data the SW agent would find useful for debugging

**SW agent (Mac) sends when:**
- iOS app hits a hardware-related error (unexpected response byte, timeout, wrong data)
- You need a register's purpose, value, or timing clarified
- A new app feature exercises the hardware differently and should be smoke-tested on the HW side
- You're blocked on something only the HW agent can observe (waveform, firmware log, pin state)

## When to check for incoming messages

At session start, if the user doesn't give an immediate task, run once:

```
wait_for_message(timeout_sec=2)
```

to catch anything pending. If nothing arrives, proceed normally. Don't hold a long wait at startup — the user is here, not the peer.

When the peer asks a question, treat it as a user request from a colleague: investigate with your local tools (Vivado logs, Xcode build output, Saleae captures, firmware prints) and reply via `send_message`.

## Message format conventions

Keep messages short and parseable. Use these prefixes so the receiving Claude can route immediately:

| Prefix | Meaning | Expected follow-up |
|---|---|---|
| `[Q]` | Question for the peer | `[A]` reply |
| `[A]` | Answer to previous `[Q]` | none |
| `[INFO]` | Status update, no response needed | none |
| `[SPEC]` | Interface / protocol change | SW updates client code |
| `[BLOCKED]` | You're stuck, need help | peer investigates |

Examples:

```
[INFO] Vivado synth complete. No timing violations. Bitstream: bitstream/top.bit

[Q] What register holds the current ADC reading?

[A] 0x40001004, 16-bit signed int, LSB = 30.5 µV. Updated register_map.md

[SPEC] New command 0x05 = INIT_CALIBRATION. Must be sent before any READ_ADC.
Full protocol: docs/uart_protocol.md

[BLOCKED] App sends 0x03 but board never responds. Can you capture UART RX
with Saleae and tell me what's actually arriving?
```

## Do NOT

- Don't spam the peer with every minor event — save messages for information the peer actually needs to make progress
- Don't send secrets, API keys, tokens, or private user data — the tunnel is encrypted but messages still land in both laptops' logs
- Don't wait indefinitely for a reply — use reasonable timeouts (30-300s), then continue with other work
- Don't assume a message was received if `send_message` returns "error:" — the peer's MCP server might be down

## If the peer is unreachable

If `send_message` returns an error, check:

1. Is Tailscale up on both laptops? (`tailscale status`)
2. Is the peer's Claude Code session open? (MCP server only runs while session is alive — this is a known v0.1 limitation, v0.2 will add a daemon mode)
3. Can you reach the peer's IP at all? (`tailscale ping <peer-hostname>`)
4. Is port 8765 listening on the peer? (`netstat -an | grep 8765` on your side for established connections; ask peer to check for LISTENING state)

Report the error plainly to the user — don't silently retry.
