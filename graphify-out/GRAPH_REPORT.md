# Graph Report - jarvis  (2026-12-11)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 1351 nodes · 2915 edges · 87 communities (36 shown, 51 thin omitted)
- Extraction: 83% EXTRACTED · 17% INFERRED · 0% AMBIGUOUS · INFERRED: 487 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `abbb17be`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Memory Persistence
- Capability Registry
- Orb Animation
- Piper Types
- Piper Integration Tests
- Weather Follow-ups
- Piper Runtime
- API Data Models
- Sentence Extraction
- Brain Tests
- Tool Router
- SSML Parser
- Mac UI Shell
- Memory Approval Parser
- Tool Execution
- Memory Approval
- Memory Manager Tests
- iPhone Voice Model
- AI Engine
- iPhone UI
- Speech Speed Tests
- Basic Tools
- Python Memory Modules
- Piper Audio Player
- Mac Service Management
- Backend Startup Tests
- Swift Thread Safety
- Weather Tool
- Memory Judge
- Brain Latency Benchmark
- Memory Decisions
- iPhone Audio Interaction
- Speech Alignment
- Alignment Tests
- Ollama Adapter
- Chat and Orb State
- Speech Marker Tests
- AI Response Handling
- Conversation Tests
- Memory Retrieval
- Calculator Tests
- Runtime Configuration
- Piper Temp Files
- API Route Tests
- Speech Buffer Tests
- LLM Request Pipeline
- Process Logging
- Brand Asset Pipeline
- Calculator Capability
- iPhone Voice Setup
- Mac App Lifecycle
- iOS App Entry
- MLX Adapter
- Chat Message State
- JARVIS Architecture
- Legacy Assistant
- Robotic Arm Design
- Assistant Principles
- Mechanical Validation
- Piper Memory Tests
- Settings Icon
- Mac Build Script
- Model Backend
- Benchmark Package
- Config Package
- iOS App Icon
- iOS Wordmark
- Component Design Principles
- Brand Mark
- Python Dependencies
- AI Package
- Context Package
- Integration Package
- Memory Package
- Web App Icon
- Orb Mark

## God Nodes (most connected - your core abstractions)
1. `TestBrain` - 57 edges
2. `JARVISModel` - 52 edges
3. `JARVISServices` - 50 edges
4. `AIResponse` - 47 edges
5. `MemoryStore` - 36 edges
6. `Brain` - 36 edges
7. `Piper` - 36 edges
8. `PiperError` - 30 edges
9. `TestPiperDelegate` - 29 edges
10. `SSMLParser` - 27 edges

## Surprising Connections (you probably didn't know these)
- `MemoryLifecycleManager` --uses--> `MemoryApprovalParser`  [INFERRED]
  app/src/memory/memory_lifecycle.py → app/src/memory/memory_approval_parser.py
- `TestMemoryEndToEnd` --uses--> `MemoryHandler`  [INFERRED]
  app/tests/test_memory_end_to_end.py → app/src/memory/memory_handler.py
- `TestMemoryEndToEnd` --uses--> `MemoryManager`  [INFERRED]
  app/tests/test_memory_end_to_end.py → app/src/memory/memory_manager.py
- `TestMemoryEndToEnd` --uses--> `MemoryRetriever`  [INFERRED]
  app/tests/test_memory_end_to_end.py → app/src/memory/memory_retriever.py
- `Brain` --uses--> `CapabilityRegistry`  [INFERRED]
  app/src/brain.py → app/src/capabilities/capability_registry.py

## Import Cycles
- None detected.

## Communities (87 total, 51 thin omitted)

### Community 0 - "Memory Persistence"
Cohesion: 0.05
Nodes (7): MemoryLifecycleManager, MemoryStore, TestConcurrency, FakeMemoryJudge, TestMemoryEndToEnd, TestMemoryLifecycleManager, TestMemoryStore

### Community 1 - "Capability Registry"
Cohesion: 0.05
Nodes (19): auth_check(), chat(), chat_interface(), chat_stream(), gmail_connect(), gmail_connection_status(), health_check(), MessageRequest (+11 more)

### Community 2 - "Orb Animation"
Cohesion: 0.06
Nodes (8): CalculatorTool, TimeTool, ToolRegistry, WeatherTool, TestCalculatorTool, TestTimeTool, TestToolRegistry, TestWeatherTool

### Community 4 - "Piper Integration Tests"
Cohesion: 0.08
Nodes (49): animate(), canvas, draw(), labels, setState(), startAnimation(), stopAnimation(), angleDelta() (+41 more)

### Community 5 - "Weather Follow-ups"
Cohesion: 0.06
Nodes (16): PiperCreateOptions, PiperError, .description, .errorCode, .errorDomain, .errorUserInfo, PiperErrorCode, configFileInvalid (+8 more)

### Community 6 - "Piper Runtime"
Cohesion: 0.06
Nodes (14): MockPiper, PiperIntegrationTests, TestPiperDelegate, .allMarkers, .receivedSamples, .sampleCount, .totalBytes, Bundle (+6 more)

### Community 7 - "API Data Models"
Cohesion: 0.08
Nodes (12): Piper, .piperVersion, .status, PiperDelegate, PiperStatus, canceled, completed, created (+4 more)

### Community 8 - "Sentence Extraction"
Cohesion: 0.08
Nodes (4): WeatherCapability, FollowUpResolver, TestFollowUpResolver, TestWeatherTemperatureFollowUp

### Community 9 - "Brain Tests"
Cohesion: 0.08
Nodes (6): .normalizedBaseURL, PiperSentencesExtractorTests, CharacterSet, PiperSentencesExtractor, Constants, NaturalLanguage

### Community 10 - "Tool Router"
Cohesion: 0.11
Nodes (5): CapabilityRegistry, ConversationContext, FakeCapability, TestCapabilityRegistry, TestConversationContext

### Community 11 - "SSML Parser"
Cohesion: 0.14
Nodes (5): SSMLParserTests, SSMLNode, SSMLParser, SSMLContext, FoundationXML

### Community 12 - "Mac UI Shell"
Cohesion: 0.12
Nodes (11): main(), prompt_tokens(), render_chat_prompt(), resolve_snapshot(), run_generation(), run_model(), summarize(), write_report() (+3 more)

### Community 14 - "Tool Execution"
Cohesion: 0.13
Nodes (8): AlignmentWordMarkerTests, PiperMemoryTests, NSLock, AVFoundation, Foundation, piper_objc, piper_utils, Testing

### Community 16 - "Memory Manager Tests"
Cohesion: 0.18
Nodes (3): ApprovalStatus, MemoryApproval, TestMemoryApproval

### Community 17 - "iPhone Voice Model"
Cohesion: 0.12
Nodes (4): JARVISModel, .cachedPiperVoiceFiles, .orbAccessibilityLabel, .piperVoiceDirectory

### Community 18 - "AI Engine"
Cohesion: 0.16
Nodes (3): PiperSpeedCurveTests, test80PercentNotTooFast(), testHighRatesSibilantPreserve()

### Community 19 - "iPhone UI"
Cohesion: 0.14
Nodes (10): ContentView, .body, JARVISPressFeedback, SettingsGearIcon, .body, SettingsView, View, WireframeOrb (+2 more)

### Community 20 - "Speech Speed Tests"
Cohesion: 0.14
Nodes (4): PiperPlayer, Params, PlayerError, noPlayer

### Community 21 - "Basic Tools"
Cohesion: 0.19
Nodes (6): AIEngine, configure_logging(), main(), build_brain(), FakeAdapter, TestAIEngine

### Community 23 - "Piper Audio Player"
Cohesion: 0.29
Nodes (3): ToolRouter, FakeClient, TestToolRouter

### Community 24 - "Mac Service Management"
Cohesion: 0.14
Nodes (3): GmailCapability, ToolExecutor, TestToolExecutor

### Community 25 - "Backend Startup Tests"
Cohesion: 0.15
Nodes (8): JARVISServices, .canStart, .canStop, .hasOwnedServices, .logsDirectory, .statusMessage, .tailscaleExecutable, .body

### Community 27 - "Weather Tool"
Cohesion: 0.13
Nodes (14): .body, JARVISWindowFocus, MenuBarServiceStatus, .body, ServiceDisplayState, failed, .label, ready (+6 more)

### Community 31 - "Memory Decisions"
Cohesion: 0.28
Nodes (3): Conversation, FakeAIEngine, TestJarvisIntegration

### Community 32 - "iPhone Audio Interaction"
Cohesion: 0.24
Nodes (3): JARVISError, .errorDescription, server

### Community 33 - "Speech Alignment"
Cohesion: 0.25
Nodes (3): PiperAlignmentParserTests, PhonemeGroup, .cumulativeOffsetAfter

### Community 34 - "Alignment Tests"
Cohesion: 0.14
Nodes (10): ChatRequest, ChatResponse, OrbMode, listening, ready, speaking, thinking, Combine (+2 more)

### Community 35 - "Ollama Adapter"
Cohesion: 0.26
Nodes (5): PiperSpeechMarker, PiperSpeechMarkerType, sentence, word, PiperAlignmentParser

### Community 37 - "Speech Marker Tests"
Cohesion: 0.21
Nodes (5): _body(), visit(), _decode(), GmailTool, _Text

### Community 39 - "Conversation Tests"
Cohesion: 0.23
Nodes (7): JARVISMacApp, .body, JARVISMenuBarPopover, JARVISPressFeedback, MLXConfiguration, SettingsPanel, View

### Community 42 - "Runtime Configuration"
Cohesion: 0.24
Nodes (4): FileManager, String, .temporaryFolderPath, .displayState

### Community 45 - "API Route Tests"
Cohesion: 0.28
Nodes (4): bitmap(), image(), writePNG(), AppKit

### Community 50 - "Calculator Capability"
Cohesion: 0.29
Nodes (3): JARVISApp, .body, SwiftUI

### Community 52 - "Mac App Lifecycle"
Cohesion: 0.40
Nodes (4): Native orb thinking renderer, On-device WhisperKit speech recognition and Piper speech synthesis, iPhone client uses Tailscale-authenticated API, Tailscale identity authentication

### Community 54 - "MLX Adapter"
Cohesion: 0.40
Nodes (5): Elbow gravity torque and spring assistance estimates, Adjustable extension spring counterbalance, Two-axis desk-mounted robotic phone arm, Robotic phone arm functional requirements, Robotic arm design baseline

### Community 56 - "JARVIS Architecture"
Cohesion: 0.50
Nodes (4): Preliminary robotic arm engineering calculations, Servo, shaft, and power sizing estimates, Fusion 360 mechanical validation plan, Motion, safety, and prototype validation requirements

## Knowledge Gaps
- **89 isolated node(s):** `FoundationXML`, `.cachedPiperVoiceFiles`, `.orbAccessibilityLabel`, `.piperVoiceDirectory`, `.body` (+84 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 319 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **51 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `String` connect `Runtime Configuration` to `iPhone Audio Interaction`, `Alignment Tests`, `Ollama Adapter`, `Weather Follow-ups`, `AI Response Handling`, `API Data Models`, `Piper Runtime`, `Brain Tests`, `SSML Parser`, `Memory Handler`, `Tool Execution`, `iPhone Voice Model`, `iPhone Voice Setup`, `Speech Speed Tests`, `Backend Startup Tests`, `Weather Tool`, `Brain Orchestration`?**
  _High betweenness centrality (0.068) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `TestBrain` (e.g. with `AIResponse` and `Brain`) actually correct?**
  _`TestBrain` has 2 INFERRED edges - model-reasoned connections that need verification._
- **What connects `FoundationXML`, `.cachedPiperVoiceFiles`, `.orbAccessibilityLabel` to the rest of the system?**
  _89 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Memory Persistence` be split into smaller, more focused modules?**
  _Cohesion score 0.051590483827853514 - nodes in this community are weakly interconnected._
- **Why does `Brain` connect `Brain Latency Benchmark` to `Piper Types`, `Sentence Extraction`, `Memory Retrieval`, `Tool Router`, `Speech Buffer Tests`, `LLM Request Pipeline`, `Basic Tools`, `Python Memory Modules`, `Piper Audio Player`, `Mac Service Management`, `Memory Decisions`?**
  _High betweenness centrality (0.063) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `JARVISModel` (e.g. with `.body` and `JARVISApp`) actually correct?**
  _`JARVISModel` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `Capability Registry` be split into smaller, more focused modules?**
  _Cohesion score 0.05081081081081081 - nodes in this community are weakly interconnected._