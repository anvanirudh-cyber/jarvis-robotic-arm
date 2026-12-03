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

- Local LLM inference using Ollama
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

The Mac API serves the Alan Piper voice files to the iPhone from `/piper-models`. After cloning, download both files into `app/models/piper/`:

```sh
mkdir -p app/models/piper
curl -L -o app/models/piper/en_GB-alan-medium.onnx \
  https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/alan/medium/en_GB-alan-medium.onnx
curl -L -o app/models/piper/en_GB-alan-medium.onnx.json \
  https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/alan/medium/en_GB-alan-medium.onnx.json
```

The model files are local ignored assets. Without them, the API still imports and runs, but the `/piper-models` route is not available.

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

Open **Applications → JARVIS** in Finder. JARVIS adds a sparkle icon to the menu bar and starts its services once during app startup. Click the icon to see AI, API, and Tailscale status, or use **Start** and **Stop**. **Settings…** opens the existing settings in a separate window; **Open JARVIS** brings up the main window. Closing the popover or main window leaves services running. Press **Command-Q** to stop managed services and quit.

VS Code and Terminal can be closed after launch. Keep the JARVIS project folder and its `.venv` in place; the app starts local services from that folder. It connects Tailscale, starts the configured local AI backend, starts the API, then enables Tailscale Serve. MLX is the default; the existing `jarvisLLMBackend` setting can select Ollama. JARVIS does not start automatically when you log in; open it from Finder after restarting the Mac.

The API must stay bound to `127.0.0.1`. Tailscale Serve provides the HTTPS tailnet route and forwards the signed-in Tailscale identity. The API checks that identity; do not expose the API directly to the network or remove the identity check.

## Connect and verify the iPhone

Keep Tailscale connected on both devices. On first setup, open JARVIS Settings on the iPhone, enter the Mac’s HTTPS Tailscale Serve hostname (for example, `https://mac-name.your-tailnet.ts.net`), and tap **Connect**. The address is saved for later launches. The iPhone checks `/auth-check`; no API key is stored on either device. The iPhone retries temporary connection failures with a backoff and shows the connection state beneath **JARVIS**.

Verify that the Mac app reports **Local API is ready** and **Private Tailscale route is active**. The iPhone should show **Connected through Tailscale**. You can also open the Serve address followed by `/health` in Safari; it should return `{"status":"ok","service":"JARVIS"}`. Piper voice files are served by the API and voice processing stays on the iPhone.


## Gmail read-only integration

JARVIS uses Google's read-only OAuth scope. It cannot send, edit, or delete mail. The OAuth refresh token is stored in macOS Keychain; message content is processed by the local Ollama model.

1. In Google Cloud Console, create a project, enable Gmail API, configure OAuth consent, and add your account as a test user.
2. Create an OAuth client of type Desktop app and download its JSON.
3. Save it as ~/Library/Application Support/JARVIS/gmail-oauth-client.json.
4. In the project environment, run pip install -r requirements.txt.
5. Start JARVIS and POST to /integrations/gmail/connect with the Tailscale-User-Login header. Complete Google sign-in in the browser on the Mac.

gmail.readonly is a restricted scope; public distribution may require Google verification/security review. Search with Gmail syntax such as from:person@example.com or in:anywhere to include all folders. JARVIS reads up to 10 full text bodies at a time; it does not download attachments.
