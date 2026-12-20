# Graph Report - jarvis  (2026-12-11)

## Corpus Check
- 139 files · ~62,104 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: (none) 3, .plist 2, .pbxproj 1)

## Summary
- 1364 nodes · 2985 edges · 92 communities (37 shown, 55 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 490 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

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
- Piper Audio Player
- Mac Service Management
- Swift Thread Safety
- Weather Tool
- Memory Judge
- Brain Orchestration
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
- Piper Temp Files
- Memory Handler
- API Route Tests
- Speech Buffer Tests
- LLM Request Pipeline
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
- License Documents
- Swift Package
- Mac Build Script
- Model Backend
- Web App Shell
- iOS App Icon
- iOS Wordmark
- Brand Mark
- Mac Wordmark Reference
- Circuit Logo
- Menu Bar Icon
- Gmail Integration
- Python Dependencies
- Apple Touch Icon
- Health Status Page
- Web App Icon
- Orb Mark
- PNG Logo Variant
- Assistant Overview
- Robotic Arm Project

## God Nodes (most connected - your core abstractions)
1. `TestBrain` - 57 edges
2. `JARVISServices` - 56 edges
3. `JARVISModel` - 52 edges
4. `AIResponse` - 50 edges
5. `Brain` - 38 edges
6. `MemoryStore` - 38 edges
7. `Piper` - 36 edges
8. `PiperError` - 30 edges
9. `TestPiperDelegate` - 29 edges
10. `PiperSentencesExtractorTests` - 27 edges

## Surprising Connections (you probably didn't know these)
- `.body` --calls--> `ContentView`  [INFERRED]
  app/ios/JARVIS/JARVISApp.swift → app/ios/JARVIS/ContentView.swift
- `.body` --references--> `JARVISModel`  [INFERRED]
  app/ios/JARVIS/ContentView.swift → app/ios/JARVIS/JARVISModel.swift
- `JARVISApp` --calls--> `JARVISModel`  [INFERRED]
  app/ios/JARVIS/JARVISApp.swift → app/ios/JARVIS/JARVISModel.swift
- `.normalizedBaseURL` --calls--> `CharacterSet`  [INFERRED]
  app/ios/JARVIS/JARVISModel.swift → app/ios/Vendor/piper-objc/Sources/piper-utils/PiperSentencesExtractor.swift
- `MockPiper` --inherits--> `piper`  [EXTRACTED]
  app/ios/Vendor/piper-objc/Sources/piper-objc-tests/PiperIntegrationTests.swift → app/ios/Vendor/piper-objc/Sources/piper-objc/Piper.swift

## Import Cycles
- None detected.

## Communities (92 total, 55 thin omitted)

### Community 0 - "Memory Persistence"
Cohesion: 0.05
Nodes (7): MemoryLifecycleManager, MemoryStore, TestConcurrency, FakeMemoryJudge, TestMemoryEndToEnd, TestMemoryLifecycleManager, TestMemoryStore

### Community 1 - "Capability Registry"
Cohesion: 0.08
Nodes (7): CapabilityRegistry, GmailCapability, TimeCapability, ConversationContext, FakeCapability, TestCapabilityRegistry, TestConversationContext

### Community 2 - "Orb Animation"
Cohesion: 0.08
Nodes (49): animate(), canvas, draw(), labels, setState(), startAnimation(), stopAnimation(), angleDelta() (+41 more)

### Community 3 - "Piper Types"
Cohesion: 0.06
Nodes (16): PiperCreateOptions, PiperError, .description, .errorCode, .errorDomain, .errorUserInfo, PiperErrorCode, configFileInvalid (+8 more)

### Community 4 - "Piper Integration Tests"
Cohesion: 0.06
Nodes (14): MockPiper, PiperIntegrationTests, TestPiperDelegate, .allMarkers, .receivedSamples, .sampleCount, .totalBytes, Bundle (+6 more)

### Community 5 - "Weather Follow-ups"
Cohesion: 0.08
Nodes (4): WeatherCapability, FollowUpResolver, TestFollowUpResolver, TestWeatherTemperatureFollowUp

### Community 6 - "Piper Runtime"
Cohesion: 0.08
Nodes (12): Piper, .piperVersion, .status, PiperDelegate, PiperStatus, canceled, completed, created (+4 more)

### Community 7 - "API Data Models"
Cohesion: 0.07
Nodes (21): ToolRequestBuilder, auth_check(), chat(), chat_interface(), chat_stream(), gmail_connect(), gmail_connection_status(), health_check() (+13 more)

### Community 8 - "Sentence Extraction"
Cohesion: 0.08
Nodes (6): .normalizedBaseURL, PiperSentencesExtractorTests, CharacterSet, PiperSentencesExtractor, Constants, NaturalLanguage

### Community 10 - "Tool Router"
Cohesion: 0.13
Nodes (8): main(), percentile(), summarize(), ToolRouter, FakeClient, FakeMessage, FakeResponse, TestToolRouter

### Community 11 - "SSML Parser"
Cohesion: 0.14
Nodes (5): SSMLParserTests, SSMLNode, SSMLParser, SSMLContext, FoundationXML

### Community 12 - "Mac UI Shell"
Cohesion: 0.10
Nodes (20): JARVISMacApp, .body, JARVISMenuBarPopover, .body, JARVISWindowFocus, MenuBarServiceStatus, .body, MLXConfiguration (+12 more)

### Community 14 - "Tool Execution"
Cohesion: 0.15
Nodes (4): ToolExecutor, ToolRegistry, TestToolExecutor, TestToolRegistry

### Community 15 - "Memory Approval"
Cohesion: 0.18
Nodes (3): ApprovalStatus, MemoryApproval, TestMemoryApproval

### Community 17 - "iPhone Voice Model"
Cohesion: 0.12
Nodes (4): JARVISModel, .cachedPiperVoiceFiles, .orbAccessibilityLabel, .piperVoiceDirectory

### Community 18 - "AI Engine"
Cohesion: 0.17
Nodes (7): AIEngine, configure_logging(), main(), build_brain(), GmailTool, FakeAdapter, TestAIEngine

### Community 19 - "iPhone UI"
Cohesion: 0.14
Nodes (11): ContentView, .body, JARVISPressFeedback, SettingsGearIcon, .body, SettingsView, View, WireframeOrb (+3 more)

### Community 20 - "Speech Speed Tests"
Cohesion: 0.16
Nodes (3): PiperSpeedCurveTests, test80PercentNotTooFast(), testHighRatesSibilantPreserve()

### Community 21 - "Basic Tools"
Cohesion: 0.16
Nodes (3): CalculatorTool, TimeTool, TestTimeTool

### Community 23 - "Piper Audio Player"
Cohesion: 0.14
Nodes (4): PiperPlayer, Params, PlayerError, noPlayer

### Community 24 - "Mac Service Management"
Cohesion: 0.14
Nodes (9): JARVISServices, .canStart, .canStop, .hasOwnedServices, .llmBackend, .logsDirectory, .statusMessage, .tailscaleExecutable (+1 more)

### Community 26 - "Swift Thread Safety"
Cohesion: 0.24
Nodes (6): NSLock, AVFoundation, Foundation, piper_objc, piper_utils, Testing

### Community 30 - "Brain Latency Benchmark"
Cohesion: 0.22
Nodes (8): build_brain(), CountingOllamaAdapter, main(), percentile(), print_summary(), run_case(), summarize(), MemoryManager

### Community 31 - "Memory Decisions"
Cohesion: 0.23
Nodes (3): MemoryDecision, FakeResponse, TestMemoryDecision

### Community 32 - "iPhone Audio Interaction"
Cohesion: 0.24
Nodes (3): JARVISError, .errorDescription, server

### Community 33 - "Speech Alignment"
Cohesion: 0.24
Nodes (5): PiperSpeechMarker, PiperSpeechMarkerType, sentence, word, PiperAlignmentParser

### Community 34 - "Alignment Tests"
Cohesion: 0.25
Nodes (3): PiperAlignmentParserTests, PhonemeGroup, .cumulativeOffsetAfter

### Community 35 - "Ollama Adapter"
Cohesion: 0.25
Nodes (3): OllamaAdapter, main(), TestOllamaAdapterKeepAlive

### Community 36 - "Chat and Orb State"
Cohesion: 0.14
Nodes (10): ChatRequest, ChatResponse, OrbMode, listening, ready, speaking, thinking, Combine (+2 more)

### Community 37 - "Speech Marker Tests"
Cohesion: 0.21
Nodes (3): AlignmentWordMarkerTests, PiperKindleRegressionTests, PiperSpeechMarkerTests

### Community 39 - "Conversation Tests"
Cohesion: 0.31
Nodes (3): Conversation, FakeAIEngine, TestJarvisIntegration

### Community 43 - "Piper Temp Files"
Cohesion: 0.21
Nodes (4): FileManager, String, .temporaryFolderPath, .displayState

### Community 49 - "Brand Asset Pipeline"
Cohesion: 0.28
Nodes (4): bitmap(), image(), writePNG(), AppKit

### Community 53 - "iOS App Entry"
Cohesion: 0.29
Nodes (3): JARVISApp, .body, SwiftUI

### Community 56 - "JARVIS Architecture"
Cohesion: 0.40
Nodes (4): Native orb thinking renderer, On-device WhisperKit speech recognition and Piper speech synthesis, iPhone client uses Tailscale-authenticated API, Tailscale identity authentication

### Community 58 - "Robotic Arm Design"
Cohesion: 0.40
Nodes (5): Elbow gravity torque and spring assistance estimates, Adjustable extension spring counterbalance, Two-axis desk-mounted robotic phone arm, Robotic phone arm functional requirements, Robotic arm design baseline

### Community 60 - "Mechanical Validation"
Cohesion: 0.50
Nodes (4): Preliminary robotic arm engineering calculations, Servo, shaft, and power sizing estimates, Fusion 360 mechanical validation plan, Motion, safety, and prototype validation requirements

## Knowledge Gaps
- **90 isolated node(s):** `simd`, `.body`, `.body`, `Combine`, `Speech` (+85 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 321 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **55 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `String` connect `Piper Temp Files` to `iPhone Audio Interaction`, `Speech Alignment`, `Piper Types`, `Chat and Orb State`, `Speech Marker Tests`, `Piper Runtime`, `Piper Integration Tests`, `Sentence Extraction`, `SSML Parser`, `Mac UI Shell`, `Process Logging`, `iPhone Voice Model`, `Piper Audio Player`, `Chat Message State`, `Mac Service Management`, `Backend Startup Tests`?**
  _High betweenness centrality (0.101) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `TestBrain` (e.g. with `AIResponse` and `Brain`) actually correct?**
  _`TestBrain` has 2 INFERRED edges - model-reasoned connections that need verification._
- **What connects `simd`, `.body`, `.body` to the rest of the system?**
  _90 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Memory Persistence` be split into smaller, more focused modules?**
  _Cohesion score 0.052125100240577385 - nodes in this community are weakly interconnected._
- **Why does `Brain` connect `Brain Orchestration` to `Capability Registry`, `Weather Follow-ups`, `AI Response Handling`, `API Data Models`, `Conversation Tests`, `Brain Tests`, `Tool Router`, `Memory Handler`, `Tool Execution`, `LLM Request Pipeline`, `Calculator Capability`, `AI Engine`, `Basic Tools`, `Brain Latency Benchmark`?**
  _High betweenness centrality (0.044) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `JARVISModel` (e.g. with `.body` and `JARVISApp`) actually correct?**
  _`JARVISModel` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `Capability Registry` be split into smaller, more focused modules?**
  _Cohesion score 0.07744107744107744 - nodes in this community are weakly interconnected._
## Extraction Coverage Notes

- `app/benchmarks/audio/benchmark.wav` was not transcribed because `faster-whisper` is unavailable. Its audio content is absent from this graph.
- Token counters show 0 input and 0 output. Agent usage metadata was unavailable, so these counters do not represent actual extraction usage.
- Integrity audit flagged 159 dangling-endpoint edges, 12 self-loops, and same-endpoint edge collapses (166 directed, 175 undirected). Treat affected graph links as incomplete or merged.
