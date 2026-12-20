# JARVIS – Project Context

## 1. Project Overview

JARVIS is a private, personal AI assistant being developed for Mac and iPhone.

- **Mac:** Hosts the backend, local language models, memory, tools, and API.
- **iPhone:** Provides the user interface, speech-to-text (STT), and text-to-speech (TTS).
- **Tailscale:** Connects the iPhone to the Mac.
- **Future capability:** Image understanding.
- Video understanding and Mac-side audio processing are not current requirements.
- This is a personal project, separate from work.

The repository also contains a robotic-arm project. Keep JARVIS development scoped to its application.

## 2. Development Preferences

The user is new to coding, and this is their first coding project.

When assisting:

- Explain the purpose and impact before proposing changes.
- Provide beginner-friendly, numbered instructions.
- Give exact, copy-paste terminal commands.
- Use Codex for code inspection, implementation, and testing.
- Provide complete Codex prompts for code changes, specifying objectives, constraints, expected behavior, tests, and required report-back.
- Do not directly modify code or provide replacement source files unless explicitly requested.
- Never change architecture, dependencies, models, or configuration without approval.
- Preserve existing functionality and tests.
- Be concise and structured.
- Never claim tests or builds succeeded without actually running them.
- Do not address the user as “Sir”.

## 3. Hardware and Development Environment

- MacBook Pro M4 Pro.
- 24 GB unified memory.
- 512 GB SSD.
- macOS.
- Python 3.14.7 virtual environment at `app/.venv`.
- MLX-LM 0.32.2 installed.

Use the project virtual environment for all Python commands:

```bash
cd ~/Development/Jarvis/app
source .venv/bin/activate
which python
python --version
```

## 4. Application Architecture

**Mac backend:**
- FastAPI.
- Local LLM inference.
- Memory management.
- Tool integration.
- Chat API.

**iPhone application:**
- User interface.
- Speech-to-text.
- Text-to-speech.
- Receives streamed responses and handles speech playback.

**Connectivity:** Tailscale.

## 5. LLM Models and Evaluation

MLX with Qwen3 4B is the sole local inference backend.

Models under evaluation:

| Purpose | Model |
|---|---|
| Primary | Qwen3 4B (4-bit MLX) |
| Router | Qwen3 0.6B (4-bit MLX) |

Qwen3 4B serves the primary assistant; Qwen3 0.6B serves routing and memory decisions.

## 6. Current Priorities

1. Evaluate Qwen3 4B response quality using technical troubleshooting, reasoning, instruction following, and general assistant prompts.
2. Validate actual image input using the selected MLX model.

Use at least three repetitions per benchmark where practical. Use longer generation limits (approximately 1,200–1,800 tokens) for quality evaluations.

## 7. Working Guidelines for Future Conversations

- Treat this document as a project handoff, not proof of current repository state.
- Inspect the current repository before proposing implementation changes.
- Do not assume historical configurations or implementation details are still current.
- Ask for clarification when important decisions cannot be resolved through inspection.
- Do not guess or silently change established decisions.
- Provide one small, actionable step at a time.
- Use Codex implementation prompts for code changes unless the user explicitly requests otherwise.

**Immediate next action:** Continue validating the MLX Qwen3 4B configuration and response quality.
