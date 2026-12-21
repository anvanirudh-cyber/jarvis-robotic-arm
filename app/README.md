# JARVIS

A private personal AI assistant designed to run locally on my Mac.

## Goals

- 🔒 Privacy-first
- 💻 Local AI inference
- 📱 On-device iPhone voice (WhisperKit + Piper)
- 🧠 Personal life assistant
- 💾 Long-term memory
- 🧩 Easy to extend
- 🛠️ Tool-based architecture

## Current Capabilities

JARVIS currently supports:

- Local LLM inference using MLX and Qwen3 4B
- Conversational context
- Tool-based reasoning and execution
- Calculator
  - Basic arithmetic
  - Parentheses
  - Powers
  - Follow-up calculations
  - Division-by-zero handling
- Current time
- Current weather
- Weather forecasts
- Weather follow-up questions
- Graceful AI/API failures
- Structured logging
- Rotating log files
- Automated unit and integration tests

## Piper voice model setup

When the Mac app starts, it provisions the Alan Piper voice files before starting the API. The files go into ignored `app/models/piper/`, and the API serves them to the iPhone from `/piper-models`. If a download fails, JARVIS still starts without Piper voice support; check `~/Library/Application Support/JARVIS/Logs/api.log` and retry provisioning with:

```sh
zsh app/scripts/provision_piper_model.sh
```

The script skips files already present and downloads missing files to temporary paths before installing them. Model files remain local ignored assets. If provisioning cannot complete, the API still imports and runs, but the `/piper-models` route is not available.

## Example

```text
You: 124*48
JARVIS: 5952

You: +200
JARVIS: 6152

You: /8
JARVIS: 769

You: weather in Issaquah
JARVIS: 72°F, clear sky, 5 mph winds.

You: tomorrow?
JARVIS: 76°F / 61°F, overcast, 11% chance of precipitation.

You: what is the time
JARVIS: 4:04 PM
```

## Mac app: build, install, and launch

Build and install JARVIS.app from the `app/` folder. This requires Xcode and the existing Python environment:

```sh
cd /path/to/Jarvis/app
zsh macos/build_app.sh --install
```

Open **Applications → JARVIS** in Finder. JARVIS runs as a menu-bar-only app, adds its icon to the menu bar, and starts its services once during app startup. Click the icon to see AI, API, and Tailscale status, or use **Stop** to stop services. **Settings…** opens the settings window. Press **Command-Q** to stop managed services and quit.

To restart only the managed API without opening the menu bar, run `app/scripts/jarvisctl restart-api` from the project folder. The command uses JARVIS’s per-user local control socket; Tailscale Serve and MLX stay running.

VS Code and Terminal can be closed after launch. Keep the JARVIS project folder and its `.venv` in place; the app starts local services from that folder. It connects Tailscale, starts the MLX Qwen3 4B inference service and router, starts the API, then enables Tailscale Serve. JARVIS does not start automatically when you log in; open it from Finder after restarting the Mac.

The API must stay bound to `127.0.0.1`. Tailscale Serve provides the HTTPS tailnet route and forwards the signed-in Tailscale identity. The API checks that identity; do not expose the API directly to the network or remove the identity check.

## Local Apple Mail and Notes search

Apple Mail and Apple Notes are JARVIS's default email and notes integrations. JARVIS searches them locally with read-only Apple Events and selects the search tools from natural-language requests. The first search prompts for Automation access. Allow JARVIS under **System Settings → Privacy & Security → Automation**, then enable Mail or Notes as needed. The Mac app includes an Apple Events usage description. These searches do not require Full Disk Access.

For example, ask JARVIS to find a message by sender or subject, or search Notes for a phrase. Results are limited to 10 items, with each returned body limited to 2,400 characters. Locked Notes are skipped. Results are processed by the local MLX model. Tool calls are currently handled by `/chat`; the streamed voice route does not yet dispatch tools.

## WhatsApp search


The separate `whatsapp_database_search` tool searches local WhatsApp Desktop history with read-only SQLite access. Filter by contact, keyword, or inclusive `YYYY-MM-DD` dates. It scans at most 2,000 candidate messages per request and returns at most 10 results, with each message limited to 1,200 characters. macOS file access must allow JARVIS to read WhatsApp's shared container. The tool does not send messages or read attachments.

## Connect and verify the iPhone

Keep Tailscale connected on both devices. On first setup, open JARVIS Settings on the iPhone, enter the Mac’s HTTPS Tailscale Serve hostname (for example, `https://mac-name.your-tailnet.ts.net`), and tap **Connect**. The address is saved for later launches. The iPhone checks `/auth-check`; no API key is stored on either device. The iPhone retries temporary connection failures with a backoff and shows the connection state beneath **JARVIS**.

Verify that the Mac app reports **Local API is ready** and **Private Tailscale route is active**. The iPhone should show **Connected through Tailscale**. You can also open the Serve address followed by `/health` in Safari; it should return `{"status":"ok","service":"JARVIS"}`. Piper voice files are served by the API and voice processing stays on the iPhone.

## Tool routing and benchmark

JARVIS uses text mode as its only supported tool routing mode. The router selects one exact route label, then the tool request builder validates and extracts any route-specific arguments.

With the local MLX router running, run the labeled 45-prompt text-mode benchmark from `app/`:

```sh
.venv/bin/python benchmarks/tool_router_benchmark.py
```

The benchmark reports route accuracy, argument accuracy, fallback causes, and latency.
