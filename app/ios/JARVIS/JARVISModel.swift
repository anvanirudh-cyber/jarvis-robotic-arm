import AVFoundation
import Combine
import Foundation
@preconcurrency import Speech
import piper_player
import WhisperKit

enum OrbMode: Equatable {
    case ready, listening, thinking, speaking, error
}

struct ChatMessage: Identifiable {
    let id = UUID()
    let text: String
    let isUser: Bool
}

@MainActor
final class JARVISModel: ObservableObject {
    @Published var serverAddress = UserDefaults.standard.string(forKey: "jarvis.serverAddress") ?? ""
    @Published var isConnected = false
    @Published var connectionStatus = "Not connected"
    @Published var orbMode: OrbMode = .ready
    @Published var settingsStatus = "Voice models load automatically when JARVIS connects."
    @Published var alertMessage: String?
    @Published var draftMessage = ""
    @Published var messages: [ChatMessage] = []
    @Published var voiceSetupInProgress = false
    @Published var isBusy = false
    @Published var whisperReady = false
    @Published var piperReady = false

    private var whisper: WhisperKit?
    private var piper: PiperPlayer?
    private var recorder: AVAudioRecorder?
    private var silenceMonitorTask: Task<Void, Never>?
    private var lastDetectedSpeechAt: Date?
    private var wakeWordRecognizer: SFSpeechRecognizer?
    private var wakeWordAudioEngine: AVAudioEngine?
    private var wakeWordRequest: SFSpeechAudioBufferRecognitionRequest?
    private var wakeWordTask: SFSpeechRecognitionTask?
    private var wakeWordRotationTask: Task<Void, Never>?
    private var isWakeWordListening = false
    private let audioSessionQueue = DispatchQueue(label: "com.personal.jarvis.audio-session")
    private var speechQueue: [String] = []
    private var speechQueueTask: Task<Void, Never>?
    private var isResponseInProgress = false
    private var reconnectTask: Task<Void, Never>?
    private var isConnecting = false

    func autoConnectIfSaved() async {
        guard !serverAddress.isEmpty else {
            connectionStatus = "Add your Mac’s Tailscale address in Settings"
            await prepareWhisperOnLaunch()
            return
        }
        await connect()
        if isConnected {
            await prepareVoiceModels()
        } else if !whisperReady {
            await prepareWhisperOnLaunch()
        }
    }

    func startWakeWordListeningIfReady() async {
        guard isConnected, whisperReady, piperReady, orbMode == .ready, !isWakeWordListening else { return }
        guard await microphonePermissionGranted() else {
            alertMessage = "Allow microphone access in iPhone Settings so JARVIS can hear the Hey JARVIS wake word."
            return
        }
        guard await speechRecognitionPermissionGranted() else {
            alertMessage = "Allow Speech Recognition in iPhone Settings so JARVIS can detect its wake word on this iPhone."
            return
        }
        guard let recognizer = SFSpeechRecognizer(locale: Locale(identifier: "en-US")), recognizer.isAvailable else {
            alertMessage = "The on-device English wake-word recognizer is unavailable on this iPhone."
            return
        }
        guard recognizer.supportsOnDeviceRecognition else {
            alertMessage = "This iPhone cannot detect the wake word offline, so JARVIS did not start wake listening."
            return
        }

        do {
            try await activateAudioSession()

            let engine = AVAudioEngine()
            let input = engine.inputNode
            let format = input.outputFormat(forBus: 0)
            guard format.channelCount > 0 else { throw JARVISError.server("The iPhone microphone is unavailable.") }

            let request = SFSpeechAudioBufferRecognitionRequest()
            request.shouldReportPartialResults = true
            request.requiresOnDeviceRecognition = true
            request.contextualStrings = ["Hey JARVIS", "JARVIS"]
            input.installTap(onBus: 0, bufferSize: 1024, format: format) { buffer, _ in
                request.append(buffer)
            }

            wakeWordRecognizer = recognizer
            wakeWordAudioEngine = engine
            wakeWordRequest = request
            isWakeWordListening = true
            wakeWordTask = recognizer.recognitionTask(with: request) { [weak self] result, error in
                let text = result?.bestTranscription.formattedString ?? ""
                let shouldRestart = error != nil || (result?.isFinal ?? false)
                Task { @MainActor [weak self] in
                    guard let self, self.isWakeWordListening else { return }
                    if Self.containsWakeWord(text) {
                        self.orbMode = .listening
                        self.stopWakeWordListening()
                        await self.startListening()
                    } else if shouldRestart {
                        self.restartWakeWordListenerSoon()
                    }
                }
            }

            try await startAudioEngine(engine)
            settingsStatus = "Listening for Hey JARVIS on this iPhone. Wake-word audio stays on the device."
            wakeWordRotationTask = Task { [weak self] in
                try? await Task.sleep(nanoseconds: 50_000_000_000)
                guard !Task.isCancelled, let self, self.isWakeWordListening else { return }
                self.stopWakeWordListening()
                await self.startWakeWordListeningIfReady()
            }
        } catch {
            stopWakeWordListening()
            settingsStatus = "Wake-word listening could not start: \(error.localizedDescription)"
        }
    }

    private func restartWakeWordListenerSoon() {
        guard isWakeWordListening else { return }
        stopWakeWordListening()
        wakeWordRotationTask = Task { [weak self] in
            try? await Task.sleep(nanoseconds: 500_000_000)
            guard !Task.isCancelled, let self else { return }
            await self.startWakeWordListeningIfReady()
        }
    }

    func pauseWakeWordListening() {
        stopWakeWordListening()
    }

    private func stopWakeWordListening() {
        isWakeWordListening = false
        wakeWordRotationTask?.cancel()
        wakeWordRotationTask = nil
        let engine = wakeWordAudioEngine
        let request = wakeWordRequest
        let task = wakeWordTask
        wakeWordAudioEngine = nil
        wakeWordRequest = nil
        wakeWordTask = nil
        wakeWordRecognizer = nil
        audioSessionQueue.async {
            if let engine {
                engine.inputNode.removeTap(onBus: 0)
                engine.stop()
            }
            request?.endAudio()
            task?.cancel()
        }
    }

    private func startAudioEngine(_ engine: AVAudioEngine) async throws {
        try await withCheckedThrowingContinuation { (continuation: CheckedContinuation<Void, Error>) in
            audioSessionQueue.async {
                do {
                    try engine.start()
                    continuation.resume()
                } catch {
                    continuation.resume(throwing: error)
                }
            }
        }
    }

    private func activateAudioSession() async throws {
        try await withCheckedThrowingContinuation { (continuation: CheckedContinuation<Void, Error>) in
            audioSessionQueue.async {
                do {
                    let session = AVAudioSession.sharedInstance()
                    try session.setCategory(.playAndRecord, mode: .default, options: [.defaultToSpeaker, .allowBluetoothHFP])
                    try session.setActive(true)
                    continuation.resume()
                } catch {
                    continuation.resume(throwing: error)
                }
            }
        }
    }

    private func microphonePermissionGranted() async -> Bool {
        await withCheckedContinuation { continuation in
            AVAudioApplication.requestRecordPermission { continuation.resume(returning: $0) }
        }
    }

    private func speechRecognitionPermissionGranted() async -> Bool {
        switch SFSpeechRecognizer.authorizationStatus() {
        case .authorized:
            return true
        case .notDetermined:
            return await withCheckedContinuation { continuation in
                SFSpeechRecognizer.requestAuthorization { status in
                    continuation.resume(returning: status == .authorized)
                }
            }
        default:
            return false
        }
    }

    private static func containsWakeWord(_ text: String) -> Bool {
        text.lowercased().split { !$0.isLetter && !$0.isNumber }.contains("jarvis")
    }

    private func prepareWhisperOnLaunch() async {
        guard !whisperReady, !voiceSetupInProgress else { return }
        voiceSetupInProgress = true
        settingsStatus = "Preparing Whisper on this iPhone…"
        defer { voiceSetupInProgress = false }
        do {
            if whisper == nil {
                whisper = try await WhisperKit(WhisperKitConfig(model: "base.en"))
            }
            whisperReady = true
            if isConnected {
                settingsStatus = "Whisper is ready on this iPhone."
            } else {
                settingsStatus = "Whisper is ready. Connect to JARVIS in Settings to load Piper Alan."
            }
        } catch {
            settingsStatus = "Whisper setup failed: \(error.localizedDescription)"
        }
    }

    func restoreCachedPiperIfPresent() async {
        guard piper == nil, let files = Self.cachedPiperVoiceFiles else { return }
        do {
            let params = PiperPlayer.Params(modelPath: files.model.path, configPath: files.config.path, espeakNGData: "")
            piper = try PiperPlayer(params: params)
            piperReady = true
            settingsStatus = "Piper Alan loaded from saved files on this iPhone."
        } catch {
            piperReady = false
            settingsStatus = "Saved Piper files could not be opened: \(error.localizedDescription)"
        }
    }

    var orbAccessibilityLabel: String {
        switch orbMode {
        case .ready: "JARVIS ready. Say Hey JARVIS to speak."
        case .listening: "JARVIS listening. Tap to finish."
        case .thinking: "JARVIS processing."
        case .speaking: "JARVIS speaking. Tap to stop."
        case .error: "JARVIS encountered an error. Tap to try again."
        }
    }

    func connect() async {
        guard !isConnecting else { return }
        guard let base = normalizedBaseURL else {
            connectionStatus = "Enter your Mac’s HTTPS Tailscale address"
            settingsStatus = "Enter your Mac’s HTTPS Tailscale address."
            return
        }
        isConnecting = true
        isBusy = true
        connectionStatus = "Connecting to JARVIS…"
        defer { isBusy = false }
        defer { isConnecting = false }
        do {
            var request = URLRequest(url: base.appending(path: "auth-check"))
            request.timeoutInterval = 10
            let (data, response) = try await URLSession.shared.data(for: request)
            guard let http = response as? HTTPURLResponse else {
                throw JARVISError.server("The JARVIS API is not reachable at that address.")
            }
            guard http.statusCode == 200 else {
                if http.statusCode == 401 {
                    connectionStatus = "Tailscale authorization failed"
                    throw JARVISError.server("Tailscale did not authorize this device. Confirm both devices are signed into your tailnet.")
                }
                connectionStatus = "Mac API unavailable · retrying automatically"
                throw JARVISError.server("The JARVIS API could not verify the connection (\(http.statusCode)).")
            }
            _ = data
            UserDefaults.standard.set(base.absoluteString, forKey: "jarvis.serverAddress")
            isConnected = true
            connectionStatus = "Connected through Tailscale"
            settingsStatus = "Connected securely through Tailscale. Whisper and Piper run on this iPhone."
            reconnectTask?.cancel()
            reconnectTask = nil
        } catch {
            isConnected = false
            if connectionStatus != "Tailscale authorization failed" {
                connectionStatus = "Mac unavailable · retrying automatically"
                settingsStatus = "\(error.localizedDescription) Retrying automatically."
                startReconnectLoop()
            } else {
                settingsStatus = error.localizedDescription
            }
        }
    }

    private func startReconnectLoop() {
        guard reconnectTask == nil, !serverAddress.isEmpty else { return }
        reconnectTask = Task { [weak self] in
            var delay: Double = 2
            while !Task.isCancelled {
                do { try await Task.sleep(for: .seconds(delay)) }
                catch { break }
                guard let self, !Task.isCancelled else { break }
                await self.connect()
                if self.isConnected {
                    await self.prepareVoiceModels()
                    self.reconnectTask = nil
                    return
                }
                guard self.connectionStatus != "Tailscale authorization failed" else { break }
                delay = min(delay * 2, 30)
                self.connectionStatus = "Mac unavailable · retrying in \(Int(delay))s"
                self.settingsStatus = "Mac API unavailable. Retrying in \(Int(delay)) seconds."
            }
            self?.reconnectTask = nil
        }
    }

    func prepareVoiceModels() async {
        guard isConnected else { settingsStatus = "Connect to JARVIS first."; return }
        guard !voiceSetupInProgress else { return }
        guard let base = normalizedBaseURL else { return }
        voiceSetupInProgress = true
        settingsStatus = "Preparing Whisper on this iPhone…"
        defer { voiceSetupInProgress = false }
        do {
            if whisper == nil {
                // English base model keeps the first download smaller and recognition responsive.
                whisper = try await WhisperKit(WhisperKitConfig(model: "base.en"))
            }
            whisperReady = true
            settingsStatus = Self.cachedPiperVoiceFiles == nil
                ? "Downloading Piper Alan to this iPhone…"
                : "Loading Piper Alan from saved files on this iPhone…"
            let files = try await Self.downloadPiperVoice(from: base)
            if piper == nil {
                let params = PiperPlayer.Params(modelPath: files.model.path, configPath: files.config.path, espeakNGData: "")
                piper = try PiperPlayer(params: params)
            }
            piperReady = true
            settingsStatus = "Whisper and Piper Alan are ready on this iPhone."
        } catch {
            settingsStatus = "Voice setup failed: \(error.localizedDescription)"
        }
    }

    func orbTapped() {
        switch orbMode {
        case .ready:
            guard isConnected else { alertMessage = "Open Settings and connect JARVIS first."; return }
            Task { await startListening() }
        case .listening:
            Task { await finishListening() }
        case .speaking:
            Task {
                await piper?.stopAndCancel()
                orbMode = .ready
                await startWakeWordListeningIfReady()
            }
        case .thinking:
            break
        case .error:
            guard isConnected else { alertMessage = "Open Settings and reconnect JARVIS first."; return }
            Task { await startListening() }
        }
    }

    func sendDraft() async {
        let text = draftMessage.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty else { return }
        draftMessage = ""
        await send(text)
    }

    private func send(_ text: String) async {
        guard let base = normalizedBaseURL, isConnected, !isBusy else { return }
        messages.append(ChatMessage(text: text, isUser: true))
        orbMode = .thinking
        isBusy = true
        isResponseInProgress = true
        defer { isBusy = false }
        do {
            var request = URLRequest(url: base.appending(path: "chat/stream"))
            request.httpMethod = "POST"
            request.timeoutInterval = 120
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
            request.httpBody = try JSONEncoder().encode(ChatRequest(message: text))
            let (bytes, response) = try await URLSession.shared.bytes(for: request)
            guard let http = response as? HTTPURLResponse else { throw JARVISError.server("Invalid response from JARVIS.") }
            guard http.statusCode == 200 else {
                if http.statusCode == 401 {
                    isConnected = false
                    connectionStatus = "Tailscale authorization failed"
                    throw JARVISError.server("Tailscale could not verify this iPhone. Check that both devices are connected to your tailnet.")
                }
                if http.statusCode >= 500 {
                    isConnected = false
                    connectionStatus = "Mac API unavailable · retrying automatically"
                    startReconnectLoop()
                }
                throw JARVISError.server("JARVIS returned an error (\(http.statusCode)).")
            }
            var reply = ""
            for try await line in bytes.lines {
                guard line.hasPrefix("data: ") else { continue }
                let payload = String(line.dropFirst(6))
                guard let data = payload.data(using: .utf8),
                      let object = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { continue }
                if let sentence = object["text"] as? String {
                    reply += (reply.isEmpty ? "" : " ") + sentence
                    messages.append(ChatMessage(text: sentence, isUser: false))
                    enqueueSpeech(sentence)
                }
                if object["error"] != nil { throw JARVISError.server("JARVIS could not process the message.") }
            }
            guard !reply.isEmpty else { throw JARVISError.server("JARVIS returned an empty response.") }
            isResponseInProgress = false
            await waitForSpeechQueue()
            if orbMode != .error {
                orbMode = .ready
                await startWakeWordListeningIfReady()
            }
        } catch {
            isResponseInProgress = false
            messages.append(ChatMessage(text: error.localizedDescription, isUser: false))
            if error is URLError {
                isConnected = false
                connectionStatus = "Connection lost · retrying automatically"
                settingsStatus = "Connection to the Mac was lost. Retrying automatically."
                startReconnectLoop()
            }
            orbMode = .error
        }
    }

    private func startListening() async {
        orbMode = .listening
        stopWakeWordListening()
        guard whisperReady else {
            orbMode = .error
            alertMessage = "Open Settings and prepare the on-device voice models first."
            await startWakeWordListeningIfReady()
            return
        }
        let allowed = await microphonePermissionGranted()
        guard allowed else {
            orbMode = .error
            alertMessage = "Allow microphone access in iPhone Settings to speak to JARVIS."
            await startWakeWordListeningIfReady()
            return
        }
        do {
            try await activateAudioSession()
            let audioURL = FileManager.default.temporaryDirectory.appending(path: "jarvis-\(UUID().uuidString).m4a")
            let audioRecorder = try AVAudioRecorder(url: audioURL, settings: [AVFormatIDKey: Int(kAudioFormatMPEG4AAC), AVSampleRateKey: 16_000, AVNumberOfChannelsKey: 1, AVEncoderAudioQualityKey: AVAudioQuality.high.rawValue])
            audioRecorder.isMeteringEnabled = true
            guard audioRecorder.record() else { throw JARVISError.server("The microphone recorder could not start.") }
            recorder = audioRecorder
            startSilenceMonitor()
        } catch {
            orbMode = .error
            alertMessage = "Could not start the microphone: \(error.localizedDescription)"
            await startWakeWordListeningIfReady()
        }
    }

    private func startSilenceMonitor() {
        silenceMonitorTask?.cancel()
        lastDetectedSpeechAt = nil
        silenceMonitorTask = Task { [weak self] in
            while !Task.isCancelled {
                try? await Task.sleep(nanoseconds: 100_000_000)
                guard !Task.isCancelled, let self,
                      self.orbMode == .listening,
                      let recorder = self.recorder else { return }
                recorder.updateMeters()
                if recorder.averagePower(forChannel: 0) > -45 {
                    self.lastDetectedSpeechAt = Date()
                } else if let lastSpeech = self.lastDetectedSpeechAt,
                          Date().timeIntervalSince(lastSpeech) >= 1 {
                    self.silenceMonitorTask = nil
                    await self.finishListening()
                    return
                }
            }
        }
    }

    private func finishListening() async {
        silenceMonitorTask?.cancel()
        silenceMonitorTask = nil
        lastDetectedSpeechAt = nil
        guard let recorder else { return }
        recorder.stop()
        self.recorder = nil
        let audioURL = recorder.url
        orbMode = .thinking
        isBusy = true
        defer { isBusy = false; try? FileManager.default.removeItem(at: audioURL) }
        do {
            let result = try await whisper?.transcribe(audioPath: audioURL.path) ?? []
            let text = result.map(\.text).joined(separator: " ").trimmingCharacters(in: .whitespacesAndNewlines)
            guard !text.isEmpty else { throw JARVISError.server("I couldn’t make out any speech. Tap the orb and try again.") }
            isBusy = false
            await send(text)
        } catch {
            orbMode = .error
            alertMessage = error.localizedDescription
        }
    }

    private func enqueueSpeech(_ text: String) {
        speechQueue.append(text)
        guard speechQueueTask == nil else { return }
        speechQueueTask = Task { [weak self] in
            await self?.drainSpeechQueue()
        }
    }

    private func drainSpeechQueue() async {
        while !speechQueue.isEmpty, orbMode != .error {
            let sentence = speechQueue.removeFirst()
            await speak(sentence)
        }
        speechQueueTask = nil
        if isResponseInProgress, orbMode != .error { orbMode = .thinking }
    }

    private func waitForSpeechQueue() async {
        while speechQueueTask != nil {
            try? await Task.sleep(nanoseconds: 20_000_000)
        }
    }

    private func speak(_ text: String) async {
        guard piperReady, let piper else {
            orbMode = .error
            return
        }
        do {
            orbMode = .thinking
            try await piper.play(text: text) { [weak self] in
                self?.orbMode = .speaking
            }
        } catch {
            orbMode = .error
            alertMessage = "Piper playback failed: \(error.localizedDescription)"
        }
    }

    private var normalizedBaseURL: URL? {
        let raw = serverAddress.trimmingCharacters(in: .whitespacesAndNewlines).trimmingCharacters(in: CharacterSet(charactersIn: "/"))
        guard let url = URL(string: raw), url.scheme == "https", url.host != nil else { return nil }
        return url
    }

    private static var piperVoiceDirectory: URL {
        FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
            .appending(path: "Piper", directoryHint: .isDirectory)
    }

    private static var cachedPiperVoiceFiles: (model: URL, config: URL)? {
        let model = piperVoiceDirectory.appending(path: "en_GB-alan-medium.onnx")
        let config = piperVoiceDirectory.appending(path: "en_GB-alan-medium.onnx.json")
        guard FileManager.default.fileExists(atPath: model.path),
              FileManager.default.fileExists(atPath: config.path) else { return nil }
        return (model, config)
    }

    private static func downloadPiperVoice(from base: URL) async throws -> (model: URL, config: URL) {
        let directory = piperVoiceDirectory
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        let model = directory.appending(path: "en_GB-alan-medium.onnx")
        let sourceConfig = directory.appending(path: "en_GB-alan-medium.source.json")
        let config = directory.appending(path: "en_GB-alan-medium.onnx.json")
        if !FileManager.default.fileExists(atPath: model.path) {
            try await download(base.appending(path: "piper-models/en_GB-alan-medium.onnx"), to: model)
        }
        if !FileManager.default.fileExists(atPath: config.path) {
            try await download(base.appending(path: "piper-models/en_GB-alan-medium.onnx.json"), to: sourceConfig)
            let data = try Data(contentsOf: sourceConfig)
            guard var object = try JSONSerialization.jsonObject(with: data) as? [String: Any] else { throw JARVISError.server("Piper voice settings are invalid.") }
            var inference = object["inference"] as? [String: Any] ?? [:]
            inference["length_scale"] = 0.68
            object["inference"] = inference
            try JSONSerialization.data(withJSONObject: object, options: [.prettyPrinted, .sortedKeys]).write(to: config, options: .atomic)
        }
        return (model, config)
    }

    private static func download(_ url: URL, to destination: URL) async throws {
        let (temporary, response) = try await URLSession.shared.download(from: url)
        guard let http = response as? HTTPURLResponse, http.statusCode == 200 else { throw JARVISError.server("Could not download Piper voice files from the JARVIS API.") }
        try? FileManager.default.removeItem(at: destination)
        try FileManager.default.moveItem(at: temporary, to: destination)
    }
}

private struct ChatRequest: Encodable { let message: String }
private struct ChatResponse: Decodable { let response: String }
private enum JARVISError: LocalizedError {
    case server(String)
    var errorDescription: String? { if case let .server(message) = self { return message }; return nil }
}

