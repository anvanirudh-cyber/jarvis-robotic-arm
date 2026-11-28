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

## Mac service app

Build the standalone Mac app with:

```sh
zsh macos/build_app.sh
```

Add `--install` to place it in Applications:

```sh
zsh macos/build_app.sh --install
```

The install option removes its temporary build copy afterward, leaving only `/Applications/JARVIS.app` visible as the Mac app.

Open JARVIS from Applications: it wakes the Tailscale client, reconnects this Mac if it is already signed in, then starts the local Ollama model, JARVIS API, and Tailscale Serve route for port 8000. If Tailscale needs a first-time sign-in or permission, JARVIS shows that status. The API remains bound to `127.0.0.1`; Tailscale Serve keeps remote access within the tailnet. Closing JARVIS stops the services it started but leaves Tailscale available to other Mac apps. The iPhone app remains the voice and conversation interface.

On first setup, enter the Mac’s HTTPS Tailscale Serve address in the iPhone app and tap Connect. The API checks the authenticated Tailscale identity forwarded by Serve; no API key is stored on the iPhone or Mac. The Mac app restricts API access to the Tailscale account signed in on that Mac. Keep the API bound to `127.0.0.1` so clients cannot forge Serve’s identity headers over the network. The existing Alan voice model route remains available so Piper can run locally on the iPhone.


## Gmail read-only integration

JARVIS uses Google's read-only OAuth scope. It cannot send, edit, or delete mail. The OAuth refresh token is stored in macOS Keychain; message content is processed by the local Ollama model.

1. In Google Cloud Console, create a project, enable Gmail API, configure OAuth consent, and add your account as a test user.
2. Create an OAuth client of type Desktop app and download its JSON.
3. Save it as ~/Library/Application Support/JARVIS/gmail-oauth-client.json.
4. In the project environment, run pip install -r requirements.txt.
5. Start JARVIS and POST to /integrations/gmail/connect with the Tailscale-User-Login header. Complete Google sign-in in the browser on the Mac.

gmail.readonly is a restricted scope; public distribution may require Google verification/security review. Search with Gmail syntax such as from:person@example.com or in:anywhere to include all folders. JARVIS reads up to 10 full text bodies at a time; it does not download attachments.
