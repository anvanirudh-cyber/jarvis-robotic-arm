# Milestones

- [x] Create project and first Python program
- [x] Create JARVIS class and introductory response
- [x] Add interactive conversation and conversational context
- [x] Add local AI inference with MLX as the only supported backend
- [x] Add selective, user-approved persistent memory with retrieval and lifecycle controls
- [x] Add on-device iPhone voice using WhisperKit speech recognition and Piper speech synthesis
- [x] Add calculator, time, weather, and forecast capabilities
- [x] Add read-only local Apple Mail and Apple Notes search
- [x] Add read-only local Apple Messages and WhatsApp search
- [x] Add Piper model provisioning for the Mac API and iPhone client
- [x] Add text-only routing with nine routes and deterministic argument extraction
- [x] Add synthetic text-mode router benchmark and fallback/latency reporting

## Priorities

### Immediate

- Evaluate routing on representative real-world requests beyond the synthetic benchmark; record misses and improve route or argument handling from evidence.
- Validate the complete Mac API, Tailscale identity, iPhone voice, and response playback flow on the intended devices.
- Validate Apple Mail, Notes, and Messages permissions and search results, plus WhatsApp SQLite access and full-history search, using local data.

### Near-term

- Verify service startup, model readiness, API restart, failure reporting, and recovery in live use; address reliability issues that are observed.
- Verify Mac menu-bar app activation, window focus, Command-Tab behavior, and artwork resizing at small, default, and full-screen sizes.
- Reconcile this roadmap with future priorities after the above validation; do not infer a new feature commitment from an unverified gap.

### Longer-term

- Continue JARVIS improvements in line with the project principles: local privacy, responsive operation, controlled memory, and replaceable components. Select specific work from validated user needs and operational evidence.

## Routing benchmark status

The router uses `mlx-community/Qwen3-0.6B-4bit`; the primary conversation model is `mlx-community/Qwen3-4B-Instruct-2507-4bit`. Text routing supports exactly: `none`, `weather`, `time`, `calculator`, `deep`, `apple_mail_search`, `apple_notes_search`, `apple_messages_search`, and `whatsapp_database_search`. Deterministic pre-routing handles explicit app and Deep requests; the model classifies remaining requests. `ToolRequestBuilder` extracts arguments deterministically, with route and argument validation and fallback behavior in place. `none` uses the normal primary-model conversation path; `deep` uses its reasoning path.

Latest reported synthetic benchmark: 45 prompts, 5 measured runs each (225 calls), 100% route accuracy (225/225), 100% exact route-and-argument match (225/225), 100% argument accuracy (100/100), 100% argument validity, 0 fallbacks, P50 0.04 ms, and P95 41.23 ms. These are synthetic benchmark results, not a guarantee of real-world accuracy. Run from `app/` with the local router running:

```sh
.venv/bin/python benchmarks/tool_router_benchmark.py
```

## Robotic-arm project

The repository also contains the personal robotic phone-arm project. Its baseline priorities remain economical modular construction, 3D-printed components with metal reinforcement, powered 180-degree base yaw and elbow pitch, and an adjustable spring counterbalance. Baseline dimensions and hardware are documented in the root `README.md`. Detailed CAD design and mass-property calculations remain pending. Treat assembled hardware as unvalidated until load, electrical, and motion tests are complete.
