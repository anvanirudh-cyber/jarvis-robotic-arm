import AppKit
import SwiftUI

private let localAPI = URL(string: "http://127.0.0.1:8000")!
private let ollamaRoot = URL(string: "http://127.0.0.1:11434")!
private let primaryModel = "qwen3.5:4b"
private let routerModel = "qwen3.5:0.8b"
private let circularArtwork: NSImage = {
    guard let url = Bundle.main.url(forResource: "JarvisCircular", withExtension: "png"),
          let image = NSImage(contentsOf: url) else { return NSImage(size: NSSize(width: 290, height: 235)) }
    return image
}()
private let menuBarIcon: NSImage = {
    guard let url = Bundle.main.url(forResource: "MenuBarIcon", withExtension: "png"),
          let image = NSImage(contentsOf: url) else { return NSImage(size: NSSize(width: 18, height: 18)) }
    image.size = NSSize(width: 18, height: 18)
    image.isTemplate = true
    return image
}()

private enum MLXConfiguration {
    static let mainPort = 11436
    static let routerPort = 11437
    static let mainModel = "mlx-community/Qwen3-4B-Instruct-2507-4bit"
    static let routerModel = "mlx-community/Qwen3-0.6B-4bit"
    static let loadTimeout: TimeInterval = 180

    static func endpoint(port: Int, path: String) -> URL {
        URL(string: "http://127.0.0.1:\(port)/\(path)")!
    }
}

@main
struct JARVISMacApp: App {
    @StateObject private var services: JARVISServices
    @NSApplicationDelegateAdaptor(JARVISAppDelegate.self) private var delegate

    init() {
        let services = JARVISServices()
        _services = StateObject(wrappedValue: services)
        JARVISAppDelegate.services = services
    }

    var body: some Scene {
        MenuBarExtra {
            JARVISMenuBarPopover(services: services)
        } label: {
            Image(nsImage: menuBarIcon)
                .accessibilityLabel("JARVIS")
        }
        .menuBarExtraStyle(.window)

        Window("JARVIS", id: "main") {
            JARVISDesktopView(services: services)
                .frame(minWidth: 420, minHeight: 620)
                .preferredColorScheme(.dark)
        }
        .windowStyle(.hiddenTitleBar)
        .commands {
            CommandGroup(replacing: .newItem) {}
            JARVISWindowCommands()
        }

        Window("JARVIS Settings", id: "settings") {
            SettingsPanel(services: services)
                .frame(width: 540, height: 470)
                .background(Color(nsColor: .windowBackgroundColor))
        }
    }
}

private struct JARVISWindowCommands: Commands {
    @Environment(\.openWindow) private var openWindow

    var body: some Commands {
        CommandGroup(after: .windowList) {
            Button("Show JARVIS") {
                JARVISWindowFocus.open("main", title: "JARVIS", using: openWindow)
            }
                .keyboardShortcut("0", modifiers: .command)
        }
    }
}

@MainActor
private enum JARVISWindowFocus {
    static func open(_ id: String, title: String, using openWindow: OpenWindowAction) {
        openWindow(id: id)
        Task { @MainActor in
            for _ in 0..<20 {
                if let window = NSApp.windows.first(where: { $0.title == title }) {
                    NSApp.activate(ignoringOtherApps: true)
                    window.makeKeyAndOrderFront(nil)
                    return
                }
                try? await Task.sleep(for: .milliseconds(25))
            }
        }
    }
}

private struct JARVISMenuBarPopover: View {
    @ObservedObject var services: JARVISServices
    @Environment(\.openWindow) private var openWindow

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack(alignment: .top, spacing: 12) {
                Image(systemName: "sparkles")
                    .font(.system(size: 16, weight: .semibold))
                    .foregroundStyle(.tint)
                    .frame(width: 28, height: 28)
                    .background(.tint.opacity(0.12), in: RoundedRectangle(cornerRadius: 8))

                VStack(alignment: .leading, spacing: 3) {
                    Text("JARVIS")
                        .font(.system(size: 15, weight: .semibold, design: .rounded))
                    Text(services.statusMessage)
                        .font(.system(size: 11))
                        .foregroundStyle(.secondary)
                        .lineLimit(2)
                        .fixedSize(horizontal: false, vertical: true)
                }
                Spacer(minLength: 4)
                ServiceStateBadge(state: services.displayState)
            }
            .padding(.bottom, 14)

            VStack(spacing: 0) {
                MenuBarServiceStatus(title: "AI backend", detail: services.modelStatus,
                    state: services.displayState(for: services.modelStatus), symbol: "cpu")
                MenuBarServiceStatus(title: "Local API", detail: services.apiStatus,
                    state: services.displayState(for: services.apiStatus), symbol: "server.rack")
                MenuBarServiceStatus(title: "Tailscale", detail: services.tailnetStatus,
                    state: services.displayState(for: services.tailnetStatus), symbol: "point.3.connected.trianglepath.dotted")
            }
            .padding(.vertical, 4)

            HStack(spacing: 8) {
                Button {
                    Task { await services.start() }
                } label: {
                    Label("Start", systemImage: "play.fill")
                        .frame(maxWidth: .infinity)
                }
                .buttonStyle(.borderedProminent)
                .disabled(!services.canStart)

                Button {
                    Task { await services.stop() }
                } label: {
                    Label("Stop", systemImage: "stop.fill")
                        .frame(maxWidth: .infinity)
                }
                .buttonStyle(.bordered)
                .disabled(!services.canStop)
            }
            .padding(.top, 12)

            HStack(spacing: 8) {
                Button {
                    JARVISWindowFocus.open("settings", title: "JARVIS Settings", using: openWindow)
                } label: {
                    Label("Settings", systemImage: "gearshape")
                }
                .buttonStyle(.plain)

                Spacer()

                Button {
                    JARVISWindowFocus.open("main", title: "JARVIS", using: openWindow)
                } label: {
                    Label("Open JARVIS", systemImage: "arrow.up.right.square")
                }
                .buttonStyle(.plain)
            }
            .font(.system(size: 11, weight: .medium))
            .padding(.top, 12)
        }
        .padding(16)
        .frame(width: 330)
        .background(Color.black)
    }
}

private struct MenuBarServiceStatus: View {
    let title: String
    let detail: String
    let state: ServiceDisplayState
    let symbol: String

    var body: some View {
        HStack(spacing: 10) {
            Image(systemName: symbol)
                .font(.system(size: 12, weight: .medium))
                .foregroundStyle(.secondary)
                .frame(width: 18)
            VStack(alignment: .leading, spacing: 2) {
                Text(title)
                    .font(.system(size: 12, weight: .medium))
                Text(detail)
                    .font(.system(size: 11))
                    .foregroundStyle(.secondary)
                    .lineLimit(1)
                    .truncationMode(.tail)
            }
            Spacer(minLength: 8)
            Circle()
                .fill(state.tint)
                .frame(width: 7, height: 7)
        }
        .padding(.vertical, 7)
    }
}

private struct ServiceStateBadge: View {
    let state: ServiceDisplayState

    var body: some View {
        HStack(spacing: 5) {
            if state == .starting || state == .stopping {
                ProgressView().controlSize(.mini)
            } else {
                Circle().fill(state.tint).frame(width: 6, height: 6)
            }
            Text(state.label)
                .font(.system(size: 10, weight: .medium))
        }
        .foregroundStyle(state.tint)
        .padding(.horizontal, 9)
        .padding(.vertical, 5)
        .background(state.tint.opacity(0.11), in: Capsule())
        .fixedSize()
    }
}

private enum ServiceDisplayState: Equatable {
    case stopped, starting, ready, failed, stopping

    var label: String {
        switch self {
        case .stopped: "Stopped"
        case .starting: "Starting"
        case .ready: "Ready"
        case .failed: "Failed"
        case .stopping: "Stopping"
        }
    }

    var tint: Color {
        switch self {
        case .stopped: .secondary
        case .starting, .stopping: .orange
        case .ready: .green
        case .failed: .red
        }
    }
}

@MainActor
final class JARVISAppDelegate: NSObject, NSApplicationDelegate {
    static weak var services: JARVISServices?

    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApp.setActivationPolicy(.accessory)
        guard let services = Self.services else { return }
        Task { await services.start() }
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { false }

    func applicationShouldTerminate(_ sender: NSApplication) -> NSApplication.TerminateReply {
        guard let services = Self.services else { return .terminateNow }
        Task { @MainActor in
            await services.stop()
            sender.reply(toApplicationShouldTerminate: true)
        }
        return .terminateLater
    }
}

@MainActor
final class JARVISServices: ObservableObject {
    @Published var apiStatus = "Waiting"
    @Published var modelStatus = "Waiting"
    @Published var tailnetStatus = "Waiting"
    @Published var titleStatus = "Tap JARVIS to start"
    @Published var isRunning = false
    @Published var isStarting = false
    @Published var isStopping = false
    @Published var hasError = false
    @Published var projectPath: String
    @Published var gmailStatus = "Start JARVIS to connect"

    private var apiProcess: Process?
    private var ollamaProcess: Process?
    private var mlxProcesses: [Process] = []
    private var serveProcess: Process?
    private var startedOllama = false
    private var warmedModel = false
    private var tailnetIdentity = ""
    private var stopRequested = false
    private var processLogHandles: [String: FileHandle] = [:]

    private var llmBackend: String {
        UserDefaults.standard.string(forKey: "jarvisLLMBackend")?.lowercased() == "ollama"
            ? "ollama"
            : "mlx"
    }

    private var hasOwnedServices: Bool {
        apiProcess != nil || ollamaProcess != nil || serveProcess != nil || warmedModel || !mlxProcesses.isEmpty
    }

    init() {
        projectPath = UserDefaults.standard.string(forKey: "jarvisProjectPath")
            ?? Self.detectProjectPath()
    }

    private static func detectProjectPath() -> String {
        let fileManager = FileManager.default
        let home = fileManager.homeDirectoryForCurrentUser
        let candidates = [
            home.appendingPathComponent("Development/Jarvis/app"),
            home.appendingPathComponent("Development/Jarvis"),
            Bundle.main.bundleURL
                .deletingLastPathComponent()
                .deletingLastPathComponent()
                .deletingLastPathComponent()
                .deletingLastPathComponent()
                .appendingPathComponent("app")
        ]
        return candidates.first {
            fileManager.fileExists(atPath: $0.appendingPathComponent("src/api.py").path)
        }?.path ?? home.appendingPathComponent("Development/Jarvis").path
    }

    var canStart: Bool { !isRunning && !isStarting && !isStopping && !hasOwnedServices }
    var canStop: Bool { !isStarting && !isStopping && (isRunning || hasOwnedServices) }

    fileprivate var displayState: ServiceDisplayState {
        if isStopping { return .stopping }
        if isStarting { return .starting }
        if isRunning { return .ready }
        if hasError || [titleStatus, modelStatus, apiStatus, tailnetStatus].contains(where: statusIndicatesFailure) {
            return .failed
        }
        return .stopped
    }

    fileprivate var statusMessage: String {
        if isStopping { return "Stopping services…" }
        if isStarting {
            let statuses = [tailnetStatus, modelStatus, apiStatus]
            return statuses.first(where: statusIndicatesProgress) ?? titleStatus
        }
        if isRunning { return "AI, API, and Tailscale are ready" }
        if displayState == .failed { return titleStatus }
        if titleStatus == "JARVIS is off" { return "AI, API, and Tailscale are stopped" }
        return titleStatus
    }

    fileprivate func displayState(for status: String) -> ServiceDisplayState {
        if isStopping { return .stopping }
        if statusIndicatesFailure(status) { return .failed }
        if statusIndicatesProgress(status) { return .starting }
        if ["ready", "loaded", "connected", "active", "existing"].contains(where: status.localizedCaseInsensitiveContains) {
            return .ready
        }
        return .stopped
    }

    private func statusIndicatesProgress(_ status: String) -> Bool {
        ["starting", "loading", "updating"].contains(where: status.localizedCaseInsensitiveContains)
    }

    private func statusIndicatesFailure(_ status: String) -> Bool {
        [
            "couldn’t", "couldn't", "didn’t", "didn't", "not found", "not installed",
            "unavailable", "offline", "attention", "failed", "error", "still running",
            "needs restart", "another tailscale", "timed out", "exited", "in use"
        ].contains(where: status.localizedCaseInsensitiveContains)
    }

    private var logsDirectory: URL {
        FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("JARVIS", isDirectory: true)
            .appendingPathComponent("Logs", isDirectory: true)
    }

    private func logURL(named name: String) -> URL {
        logsDirectory.appendingPathComponent(name, isDirectory: false)
    }

    private func attachLogs(to process: Process, named name: String) throws {
        let fileManager = FileManager.default
        try fileManager.createDirectory(
            at: logsDirectory,
            withIntermediateDirectories: true,
            attributes: [.posixPermissions: 0o700]
        )
        try fileManager.setAttributes([.posixPermissions: 0o700], ofItemAtPath: logsDirectory.path)
        let url = logURL(named: name)
        if let attributes = try? fileManager.attributesOfItem(atPath: url.path),
           let size = attributes[.size] as? NSNumber, size.intValue > 5 * 1024 * 1024 {
            let previous = url.appendingPathExtension("1")
            try? fileManager.removeItem(at: previous)
            try fileManager.moveItem(at: url, to: previous)
        }
        if !fileManager.fileExists(atPath: url.path) {
            fileManager.createFile(atPath: url.path, contents: nil, attributes: [.posixPermissions: 0o600])
        }
        try fileManager.setAttributes([.posixPermissions: 0o600], ofItemAtPath: url.path)
        let handle = try FileHandle(forWritingTo: url)
        try handle.seekToEnd()
        try handle.write(contentsOf: Data("\n--- JARVIS managed process started ---\n".utf8))
        process.standardOutput = handle
        process.standardError = handle
        processLogHandles[name] = handle
        process.terminationHandler = { [weak self] terminatedProcess in
            let status = terminatedProcess.terminationStatus
            Task { @MainActor [weak self] in
                self?.managedProcessDidExit(terminatedProcess, name: name, status: status)
            }
        }
    }

    private func logSummary(named name: String) -> String {
        try? processLogHandles[name]?.synchronize()
        guard let data = try? Data(contentsOf: logURL(named: name)),
              let contents = String(data: data, encoding: .utf8) else { return "" }
        let summary = contents.split(whereSeparator: \.isNewline).suffix(5).joined(separator: " · ")
        return String(summary.suffix(360))
    }

    private func managedProcessDidExit(_ process: Process, name: String, status: Int32) {
        guard !stopRequested else { return }
        let detail = logSummary(named: name)
        let logPath = logURL(named: name).path
        let suffix = detail.isEmpty ? "See \(logPath)." : detail
        if apiProcess === process {
            apiStatus = "Failed (exit \(status)): \(suffix)"
            titleStatus = "Local API exited. Check its log, then stop and restart JARVIS."
            isRunning = false
            isStarting = false
            hasError = true
            return
        }
        if let index = mlxProcesses.firstIndex(where: { $0 === process }) {
            let model = index == 0 ? "main" : "router"
            modelStatus = "MLX \(model) failed (exit \(status)): \(suffix)"
            titleStatus = "MLX stopped. Check \(logPath), then stop and restart JARVIS."
            isRunning = false
            isStarting = false
            hasError = true
        }
    }

    private func closeProcessLogs() {
        for handle in processLogHandles.values { try? handle.close() }
        processLogHandles.removeAll()
    }

    func toggle() async {
        guard !isStarting, !isStopping else { return }
        if isRunning || hasOwnedServices { await stop() } else { await start() }
    }

    func start() async {
        guard canStart else { return }
        stopRequested = false
        hasError = false
        isStarting = true
        titleStatus = "Starting JARVIS services…"
        defer { isStarting = false }

        let root = URL(fileURLWithPath: projectPath).standardizedFileURL
        let python = root.appendingPathComponent(".venv/bin/python")
        guard FileManager.default.fileExists(atPath: root.appendingPathComponent("src/api.py").path),
              FileManager.default.isExecutableFile(atPath: python.path) else {
            titleStatus = "Choose the JARVIS project folder in Settings"
            apiStatus = "Project not found"
            return
        }

        guard await startTailscaleClient() else { hasError = !stopRequested; return }
        guard !stopRequested else { return }
        if llmBackend == "mlx" {
            let mlxLaunched = await launchMLXBackend(python: python)
            guard !stopRequested else { return }
            guard await startAPI(python: python, root: root) else { hasError = !stopRequested; return }
            guard !stopRequested else { return }
            guard await startTailnetServe() else { hasError = !stopRequested; return }
            guard !stopRequested else { return }
            guard mlxLaunched else { hasError = true; return }
            guard await waitForMLXModels() else { hasError = !stopRequested; return }
        } else {
            guard await startOllamaIfNeeded() else { hasError = !stopRequested; return }
            guard !stopRequested else { return }
            guard await warmPrimaryModel() else { hasError = !stopRequested; return }
            guard !stopRequested else { return }
            guard await startAPI(python: python, root: root) else { hasError = !stopRequested; return }
            guard !stopRequested else { return }
            guard await startTailnetServe() else { hasError = !stopRequested; return }
        }
        guard !stopRequested else { return }

        isRunning = true
        titleStatus = "JARVIS is online"
    }

    func stop() async {
        if isStopping {
            while isStopping { try? await Task.sleep(for: .milliseconds(100)) }
            return
        }
        stopRequested = true
        isStopping = true
        titleStatus = "Stopping JARVIS services…"

        if warmedModel {
            await unloadPrimaryModel()
            warmedModel = false
        }
        let processes = [serveProcess, apiProcess, ollamaProcess].compactMap { $0 } + mlxProcesses
        for process in processes where process.isRunning { process.terminate() }
        while isStarting { try? await Task.sleep(for: .milliseconds(100)) }

        for process in processes where process.isRunning { process.terminate() }
        while processes.contains(where: \.isRunning) {
            try? await Task.sleep(for: .milliseconds(100))
        }

        closeProcessLogs()
        serveProcess = nil
        apiProcess = nil
        mlxProcesses.removeAll()
        ollamaProcess = nil
        startedOllama = false
        tailnetStatus = "Off"
        apiStatus = "Off"
        modelStatus = "Off"
        isRunning = false
        hasError = false
        titleStatus = "JARVIS is off"
        isStopping = false
    }

    func saveSettings() async {
        guard !isStarting, !isStopping else { return }
        UserDefaults.standard.set(projectPath, forKey: "jarvisProjectPath")
        await stop()
        await start()
    }

    func chooseProjectFolder() {
        let panel = NSOpenPanel()
        panel.canChooseFiles = false
        panel.canChooseDirectories = true
        panel.allowsMultipleSelection = false
        panel.prompt = "Choose JARVIS Folder"
        if panel.runModal() == .OK, let url = panel.url { projectPath = url.path }
    }

    func refreshGmailStatus() async {
        guard !tailnetIdentity.isEmpty else { gmailStatus = "Start JARVIS first"; return }
        guard let data = await gmailRequest("integrations/gmail/status", method: "GET"),
              let result = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else {
            gmailStatus = "Could not check Gmail status"
            return
        }
        gmailStatus = result["message"] as? String ?? "Gmail status unavailable"
    }

    func connectGmail() async {
        guard isRunning, !tailnetIdentity.isEmpty else { gmailStatus = "Start JARVIS first"; return }
        guard let data = await gmailRequest("integrations/gmail/connect", method: "POST"),
              let result = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else {
            gmailStatus = "Could not start Google sign-in"
            return
        }
        gmailStatus = result["message"] as? String ?? "Google sign-in started"
    }

    private func gmailRequest(_ path: String, method: String) async -> Data? {
        var request = URLRequest(url: localAPI.appendingPathComponent(path))
        request.httpMethod = method
        request.setValue(tailnetIdentity, forHTTPHeaderField: "Tailscale-User-Login")
        request.timeoutInterval = 10
        guard let (data, _) = try? await URLSession.shared.data(for: request) else { return nil }
        return data
    }

    private func startOllamaIfNeeded() async -> Bool {
        modelStatus = "Starting Ollama…"
        if await ollamaIsReady() {
            modelStatus = "Ollama is ready"
            warmOllamaModelsInBackground()
            return true
        }
        guard let executable = ["/opt/homebrew/bin/ollama", "/usr/local/bin/ollama"]
            .first(where: { FileManager.default.isExecutableFile(atPath: $0) }) else {
            modelStatus = "Ollama isn’t installed"
            titleStatus = "Install Ollama, then try again"
            return false
        }
        let process = Process()
        process.executableURL = URL(fileURLWithPath: executable)
        process.arguments = ["serve"]
        var environment = ProcessInfo.processInfo.environment
        environment["OLLAMA_HOST"] = "127.0.0.1:11434"
        environment["OLLAMA_MAX_LOADED_MODELS"] = "2"
        environment["OLLAMA_FLASH_ATTENTION"] = "1"
        environment["OLLAMA_KV_CACHE_TYPE"] = "q8_0"
        process.environment = environment
        process.standardOutput = FileHandle.nullDevice
        process.standardError = FileHandle.nullDevice
        do { try process.run(); ollamaProcess = process; startedOllama = true }
        catch {
            modelStatus = "Couldn’t start Ollama"
            titleStatus = error.localizedDescription
            return false
        }
        for _ in 0..<30 {
            if stopRequested { return false }
            if await ollamaIsReady() {
                modelStatus = "Ollama is ready"
                warmOllamaModelsInBackground()
                return true
            }
            try? await Task.sleep(for: .seconds(1))
        }
        modelStatus = "Ollama didn’t start"
        titleStatus = "Check that Ollama is installed and available"
        return false
    }

    private func warmPrimaryModel() async -> Bool {
        modelStatus = "Loading JARVIS AI model…"
        let wasLoaded = await modelIsLoaded()
        do {
            var request = URLRequest(url: ollamaRoot.appendingPathComponent("api/generate"))
            request.httpMethod = "POST"
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
            request.timeoutInterval = 600
            request.httpBody = try JSONSerialization.data(withJSONObject: [
                "model": primaryModel, "prompt": "", "stream": false
            ])
            let (data, response) = try await URLSession.shared.data(for: request)
            guard (response as? HTTPURLResponse)?.statusCode == 200 else {
                let detail = String(data: data, encoding: .utf8) ?? ""
                modelStatus = "Couldn’t load the JARVIS model"
                titleStatus = detail.contains("not found") ? "The configured Ollama model isn’t installed" : "Ollama couldn’t load the configured model"
                return false
            }
            warmedModel = !wasLoaded
            modelStatus = "JARVIS AI model is loaded"
            return true
        } catch {
            modelStatus = "Couldn’t load the JARVIS model"
            titleStatus = error.localizedDescription
            return false
        }
    }

    private func warmOllamaModelsInBackground() {
        for model in [routerModel, primaryModel] {
            Task.detached(priority: .utility) {
                await self.warmModel(url: ollamaRoot.appendingPathComponent("api/generate"), body: [
                    "model": model, "prompt": "", "stream": false,
                    "options": ["num_predict": 1]
                ])
            }
        }
    }

    private func warmModel(url: URL, body: [String: Any]) async {
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try? JSONSerialization.data(withJSONObject: body)
        _ = try? await URLSession.shared.data(for: request)
    }

    private func launchMLXBackend(python: URL) async -> Bool {
        modelStatus = "Starting MLX servers…"
        let specs = [
            (name: "mlx-main.log", port: MLXConfiguration.mainPort, model: MLXConfiguration.mainModel),
            (name: "mlx-router.log", port: MLXConfiguration.routerPort, model: MLXConfiguration.routerModel)
        ]
        for spec in specs {
            let listener = await run("/usr/sbin/lsof", ["-nP", "-t", "-iTCP:\(spec.port)", "-sTCP:LISTEN"])
            if !listener.output.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
                modelStatus = "MLX port \(spec.port) is already in use"
                titleStatus = "Quit the process using port \(spec.port), then stop and restart JARVIS."
                return false
            }
        }

        for spec in specs {
            let process = Process()
            process.executableURL = python
            process.arguments = ["-m", "mlx_lm.server", "--model", spec.model, "--host", "127.0.0.1", "--port", String(spec.port)]
            do {
                try attachLogs(to: process, named: spec.name)
                try process.run()
                mlxProcesses.append(process)
            } catch {
                for startedProcess in mlxProcesses where startedProcess.isRunning { startedProcess.terminate() }
                mlxProcesses.removeAll()
                closeProcessLogs()
                modelStatus = "Couldn’t launch MLX"
                titleStatus = "Couldn’t start MLX. Check the app folder and Python environment, then retry."
                return false
            }
        }
        return true
    }

    private func waitForMLXModels() async -> Bool {
        modelStatus = "Loading MLX models into memory…"
        let deadline = Date().addingTimeInterval(MLXConfiguration.loadTimeout)
        async let mainFailure = waitForMLXInference(
            process: mlxProcesses[0],
            port: MLXConfiguration.mainPort,
            model: MLXConfiguration.mainModel,
            deadline: deadline
        )
        async let routerFailure = waitForMLXInference(
            process: mlxProcesses[1],
            port: MLXConfiguration.routerPort,
            model: MLXConfiguration.routerModel,
            deadline: deadline
        )
        let (mainError, routerError) = await (mainFailure, routerFailure)
        guard !stopRequested else { return false }
        if let error = mainError {
            modelStatus = "Main MLX model failed: \(error)"
            titleStatus = "Main MLX model did not become ready. Check ~/Library/Application Support/JARVIS/Logs/mlx-main.log, then restart JARVIS."
            return false
        }
        if let error = routerError {
            modelStatus = "MLX router model failed: \(error)"
            titleStatus = "MLX router model did not become ready. Check ~/Library/Application Support/JARVIS/Logs/mlx-router.log, then restart JARVIS."
            return false
        }
        modelStatus = "MLX models are ready"
        return true
    }

    private func waitForMLXInference(process: Process, port: Int, model: String, deadline: Date) async -> String? {
        var lastError = "The MLX server did not respond."
        while Date() < deadline {
            guard !stopRequested else { return "Startup was cancelled." }
            guard process.isRunning else {
                return "Process exited (\(process.terminationStatus)); see its JARVIS log."
            }

            var request = URLRequest(url: MLXConfiguration.endpoint(port: port, path: "v1/chat/completions"))
            request.httpMethod = "POST"
            request.timeoutInterval = max(1, deadline.timeIntervalSinceNow)
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
            request.httpBody = try? JSONSerialization.data(withJSONObject: [
                "model": model,
                "messages": [["role": "user", "content": "Reply with OK."]],
                "max_tokens": 1,
                "stream": false
            ])

            do {
                let (data, response) = try await URLSession.shared.data(for: request)
                guard let httpResponse = response as? HTTPURLResponse, httpResponse.statusCode == 200 else {
                    let status = (response as? HTTPURLResponse)?.statusCode ?? -1
                    let detail = String(data: data, encoding: .utf8)?.prefix(240) ?? "No response body"
                    return "Inference returned HTTP \(status): \(detail)"
                }
                guard process.isRunning else {
                    return "Process exited (\(process.terminationStatus)) during inference."
                }
                guard let result = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                      let choices = result["choices"] as? [[String: Any]], !choices.isEmpty else {
                    return "Inference returned no completion."
                }
                return nil
            } catch {
                guard process.isRunning else {
                    let name = port == MLXConfiguration.mainPort ? "mlx-main.log" : "mlx-router.log"
                    return "Process exited (\(process.terminationStatus)); see \(logURL(named: name).path)."
                }
                lastError = error.localizedDescription
                if Date() < deadline { try? await Task.sleep(for: .seconds(1)) }
            }
        }
        return "Inference timed out after 180 seconds. Last error: \(lastError)"
    }

    private func unloadPrimaryModel() async {
        var request = URLRequest(url: ollamaRoot.appendingPathComponent("api/generate"))
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try? JSONSerialization.data(withJSONObject: [
            "model": primaryModel, "prompt": "", "stream": false
        ])
        _ = try? await URLSession.shared.data(for: request)
    }

    private func startTailscaleClient() async -> Bool {
        tailnetStatus = "Starting Tailscale…"
        guard let executable = tailscaleExecutable else {
            tailnetStatus = "Tailscale CLI not found"
            titleStatus = "Install Tailscale on this Mac, then try again"
            return false
        }

        if await tailnetIsConnected(using: executable) {
            tailnetStatus = "Tailscale is connected"
            return true
        }
        if stopRequested { return false }

        let appPath = "/Applications/Tailscale.app"
        if FileManager.default.fileExists(atPath: appPath) {
            _ = await run("/usr/bin/open", ["-g", "-a", appPath])
        }

        // Launching the Mac client starts its network extension. The CLI then
        // reconnects an already-authenticated device without exposing a key.
        for _ in 0..<5 {
            if stopRequested { return false }
            if await tailnetIsConnected(using: executable) {
                tailnetStatus = "Tailscale is connected"
                return true
            }
            try? await Task.sleep(for: .seconds(1))
        }

        if stopRequested { return false }
        let activation = await run(executable, ["up", "--timeout=15s"])
        if stopRequested { return false }
        if await tailnetIsConnected(using: executable) {
            tailnetStatus = "Tailscale is connected"
            return true
        }

        tailnetStatus = "Tailscale needs attention"
        let detail = activation.output.trimmingCharacters(in: .whitespacesAndNewlines)
        if detail.localizedCaseInsensitiveContains("login") || detail.localizedCaseInsensitiveContains("auth") {
            titleStatus = "Finish the one-time Tailscale sign-in, then tap JARVIS again"
        } else if !detail.isEmpty {
            titleStatus = detail
        } else {
            titleStatus = "Tailscale could not connect; check its sign-in and permissions"
        }
        return false
    }

    private var tailscaleExecutable: String? {
        ["/usr/local/bin/tailscale", "/opt/homebrew/bin/tailscale"]
            .first(where: { FileManager.default.isExecutableFile(atPath: $0) })
    }

    private func tailnetIsConnected(using executable: String) async -> Bool {
        let status = await tailnetStatusSnapshot(using: executable)
        return status.isOnline && status.login != nil
    }

    private func tailnetStatusSnapshot(using executable: String) async -> (isOnline: Bool, login: String?) {
        let result = await run(executable, ["status", "--json"])
        guard result.status == 0,
              let data = result.output.data(using: .utf8),
              let status = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let selfStatus = status["Self"] as? [String: Any],
              let userID = selfStatus["UserID"] else { return (false, nil) }
        let users = status["User"] as? [String: [String: Any]] ?? [:]
        let profile = (selfStatus["UserProfile"] as? [String: Any]) ?? users[String(describing: userID)]
        let login = (profile?["LoginName"] as? String)?.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        return (selfStatus["Online"] as? Bool == true, login?.isEmpty == false ? login : nil)
    }

    private func startAPI(python: URL, root: URL) async -> Bool {
        apiStatus = "Starting local API…"
        guard let tailscale = tailscaleExecutable,
              let tailnetUser = await tailnetUserLogin(using: tailscale) else {
            apiStatus = "Tailscale identity unavailable"
            titleStatus = "Connect Tailscale on this Mac, then start JARVIS again"
            return false
        }
        tailnetIdentity = tailnetUser
        if await apiIsReady() {
            guard await apiAcceptsTailnetIdentity(tailnetUser) else {
                apiStatus = "API needs restart"
                titleStatus = "Quit the older JARVIS app, then reopen this version"
                return false
            }
            if await apiHasGmailRoutes(tailnetUser), await apiUsesBackend(llmBackend, user: tailnetUser) {
                apiStatus = "Local API is ready"
                return true
            }
            apiStatus = "Updating older local API..."
            guard await stopOutdatedAPI(root: root) else {
                apiStatus = "Old API still running"
                titleStatus = "Quit the older JARVIS API process, then tap JARVIS again"
                return false
            }
        }
        let apiListener = await run("/usr/sbin/lsof", ["-nP", "-t", "-iTCP:8000", "-sTCP:LISTEN"])
        if !apiListener.output.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
            apiStatus = "Local API port 8000 is in use"
            titleStatus = "Another process uses port 8000. Quit it, then stop and restart JARVIS."
            return false
        }

        let process = Process()
        process.executableURL = python
        process.arguments = ["-m", "uvicorn", "src.api:app", "--host", "127.0.0.1", "--port", "8000"]
        process.currentDirectoryURL = root
        var environment = ProcessInfo.processInfo.environment
        environment["JARVIS_TAILSCALE_USER"] = tailnetUser
        environment["JARVIS_LLM_BACKEND"] = llmBackend
        process.environment = environment
        do {
            try attachLogs(to: process, named: "api.log")
            try process.run()
            apiProcess = process
        }
        catch {
            apiStatus = "Couldn’t start local API"
            titleStatus = "Couldn’t start local API. Check ~/Library/Application Support/JARVIS/Logs/api.log, then retry."
            return false
        }
        let deadline = Date().addingTimeInterval(30)
        while Date() < deadline {
            if stopRequested { return false }
            guard process.isRunning else {
                apiStatus = "Local API exited (\(process.terminationStatus)): \(logSummary(named: "api.log"))"
                titleStatus = "Local API stopped during startup. Check api.log and restart JARVIS."
                return false
            }
            if await apiIsReady() {
                guard await apiAcceptsTailnetIdentity(tailnetUser) else {
                    apiStatus = "API identity check failed"
                    titleStatus = "Restart JARVIS and confirm Tailscale is connected"
                    return false
                }
                guard await apiHasGmailRoutes(tailnetUser) else {
                    apiStatus = "API integration check failed"
                    titleStatus = "Restart JARVIS and check its project folder"
                    return false
                }
                guard await apiUsesBackend(llmBackend, user: tailnetUser) else {
                    apiStatus = "API backend check failed"
                    titleStatus = "Restart JARVIS to apply the selected AI backend"
                    return false
                }
                apiStatus = "Local API is ready"
                return true
            }
            try? await Task.sleep(for: .milliseconds(250))
        }
        apiStatus = "Local API timed out"
        titleStatus = "Local API did not respond within 30 seconds. Check ~/Library/Application Support/JARVIS/Logs/api.log, then restart JARVIS."
        return false
    }

    private func startTailnetServe() async -> Bool {
        tailnetStatus = "Starting Tailscale Serve…"
        guard let executable = ["/usr/local/bin/tailscale", "/opt/homebrew/bin/tailscale"]
            .first(where: { FileManager.default.isExecutableFile(atPath: $0) }) else {
            tailnetStatus = "Tailscale CLI not found"
            titleStatus = "Open the Tailscale app and install its command-line tools"
            return false
        }

        let current = await run(executable, ["serve", "status"])
        if stopRequested { return false }
        guard current.status == 0 else {
            tailnetStatus = "Tailscale is offline"
            titleStatus = "Open the Tailscale app and connect this Mac"
            return false
        }
        if current.output.localizedCaseInsensitiveContains("8000") {
            tailnetStatus = "Existing JARVIS Serve route is active"
            return true
        }
        guard current.output.localizedCaseInsensitiveContains("no serve config") || current.output.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            tailnetStatus = "Another Tailscale Serve route is configured"
            titleStatus = "Left the existing Tailscale route unchanged"
            return false
        }

        let process = Process()
        process.executableURL = URL(fileURLWithPath: executable)
        process.arguments = ["serve", "8000"]
        process.standardOutput = FileHandle.nullDevice
        process.standardError = FileHandle.nullDevice
        do { try process.run(); serveProcess = process }
        catch {
            tailnetStatus = "Couldn’t start Tailscale Serve"
            titleStatus = error.localizedDescription
            return false
        }
        try? await Task.sleep(for: .seconds(1))
        if stopRequested { return false }
        let confirmed = await run(executable, ["serve", "status"])
        guard process.isRunning, confirmed.status == 0,
              confirmed.output.localizedCaseInsensitiveContains("8000") else {
            process.terminate()
            serveProcess = nil
            tailnetStatus = "Tailscale Serve didn’t start"
            titleStatus = confirmed.output.isEmpty ? "Check the Tailscale app and Serve permissions" : confirmed.output
            return false
        }
        tailnetStatus = "Private Tailscale route is active"
        return true
    }

    private func run(_ executable: String, _ arguments: [String]) async -> (status: Int32, output: String) {
        await Task.detached(priority: .utility) {
            let process = Process()
            let pipe = Pipe()
            process.executableURL = URL(fileURLWithPath: executable)
            process.arguments = arguments
            process.standardOutput = pipe
            process.standardError = pipe
            do {
                try process.run()
                let data = pipe.fileHandleForReading.readDataToEndOfFile()
                process.waitUntilExit()
                return (process.terminationStatus, String(data: data, encoding: .utf8) ?? "")
            } catch { return (-1, error.localizedDescription) }
        }.value
    }

    private func apiIsReady() async -> Bool {
        var request = URLRequest(url: localAPI.appendingPathComponent("health"))
        request.timeoutInterval = 2
        guard let (data, response) = try? await URLSession.shared.data(for: request),
              (response as? HTTPURLResponse)?.statusCode == 200 else { return false }
        return String(data: data, encoding: .utf8)?.contains("JARVIS") == true
    }

    private func apiAcceptsTailnetIdentity(_ user: String) async -> Bool {
        var request = URLRequest(url: localAPI.appendingPathComponent("auth-check"))
        request.timeoutInterval = 3
        request.setValue(user, forHTTPHeaderField: "Tailscale-User-Login")
        guard let (_, response) = try? await URLSession.shared.data(for: request) else { return false }
        return (response as? HTTPURLResponse)?.statusCode == 200
    }

    private func apiUsesBackend(_ backend: String, user: String) async -> Bool {
        var request = URLRequest(url: localAPI.appendingPathComponent("auth-check"))
        request.timeoutInterval = 3
        request.setValue(user, forHTTPHeaderField: "Tailscale-User-Login")
        guard let (data, response) = try? await URLSession.shared.data(for: request),
              (response as? HTTPURLResponse)?.statusCode == 200,
              let result = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return false }
        return result["backend"] as? String == backend
    }

    private func apiHasGmailRoutes(_ user: String) async -> Bool {
        var request = URLRequest(url: localAPI.appendingPathComponent("integrations/gmail/status"))
        request.timeoutInterval = 3
        request.setValue(user, forHTTPHeaderField: "Tailscale-User-Login")
        guard let (_, response) = try? await URLSession.shared.data(for: request) else { return false }
        return (response as? HTTPURLResponse)?.statusCode == 200
    }

    private func stopOutdatedAPI(root: URL) async -> Bool {
        let lsof = "/usr/sbin/lsof"
        let listener = await run(lsof, ["-nP", "-t", "-iTCP:8000", "-sTCP:LISTEN"])
        guard let pid = listener.output.split(whereSeparator: \.isNewline).first.map(String.init),
              Int32(pid) != ProcessInfo.processInfo.processIdentifier else { return false }

        let command = await run("/bin/ps", ["-p", pid, "-o", "command="])
        guard command.status == 0,
              command.output.contains("uvicorn src.api:app"),
              command.output.contains("--host 127.0.0.1 --port 8000") else { return false }

        let directory = await run(lsof, ["-a", "-p", pid, "-d", "cwd", "-Fn"])
        let workingDirectory = directory.output
            .split(whereSeparator: \.isNewline)
            .first(where: { $0.hasPrefix("n") })
            .map { String($0.dropFirst()) }
        guard workingDirectory == root.standardizedFileURL.path else { return false }

        let termination = await run("/bin/kill", ["-TERM", pid])
        guard termination.status == 0 else { return false }
        for _ in 0..<20 {
            if !(await apiIsReady()) { return true }
            try? await Task.sleep(for: .milliseconds(100))
        }
        return !(await apiIsReady())
    }

    private func tailnetUserLogin(using executable: String) async -> String? {
        await tailnetStatusSnapshot(using: executable).login
    }

    private func ollamaIsReady() async -> Bool {
        guard let (_, response) = try? await URLSession.shared.data(from: ollamaRoot.appendingPathComponent("api/tags")) else { return false }
        return (response as? HTTPURLResponse)?.statusCode == 200
    }

    private func modelIsLoaded() async -> Bool {
        guard let (data, _) = try? await URLSession.shared.data(from: ollamaRoot.appendingPathComponent("api/ps")),
              let object = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let models = object["models"] as? [[String: Any]] else { return false }
        return models.contains { ($0["name"] as? String) == primaryModel || ($0["model"] as? String) == primaryModel }
    }

}

private struct JARVISDesktopView: View {
    @ObservedObject var services: JARVISServices
    @Environment(\.openWindow) private var openWindow

    var body: some View {
        GeometryReader { geometry in
            let width = geometry.size.width
            let height = geometry.size.height
            let artworkWidth = min(380, max(150, min(width * 0.70, height * 0.35)))
            let artworkHeight = artworkWidth * circularArtwork.size.height / circularArtwork.size.width
            let contentInset = max(18, min(width * 0.06, 48))
            let columns = Array(repeating: GridItem(.flexible(), spacing: 10), count: 3)

            VStack(spacing: 0) {
                HStack(spacing: 10) {
                    VStack(alignment: .leading, spacing: 3) {
                        Text("JARVIS")
                            .font(.system(size: 19, weight: .semibold, design: .rounded))
                            .tracking(2.5)
                        Text("LOCAL ASSISTANT")
                            .font(.system(size: 9, weight: .medium))
                            .tracking(1.5)
                            .foregroundStyle(.secondary)
                    }
                    Spacer()
                    ServiceStateBadge(state: services.displayState)
                    Button {
                        JARVISWindowFocus.open("settings", title: "JARVIS Settings", using: openWindow)
                    } label: {
                        Image(systemName: "gearshape")
                            .font(.system(size: 14, weight: .medium))
                            .frame(width: 32, height: 32)
                            .background(.white.opacity(0.06), in: RoundedRectangle(cornerRadius: 9))
                            .overlay(RoundedRectangle(cornerRadius: 9).stroke(.white.opacity(0.09), lineWidth: 1))
                    }
                    .buttonStyle(.plain)
                    .help("JARVIS settings")
                }
                .padding(.horizontal, contentInset)
                .padding(.top, 18)

                VStack(spacing: 20) {
                    ZStack {
                        Image(nsImage: circularArtwork)
                            .resizable()
                            .interpolation(.high)
                            .aspectRatio(contentMode: .fit)
                            .frame(width: artworkWidth, height: artworkHeight)
                            .contentShape(Circle())
                            .onTapGesture { Task { await services.toggle() } }
                            .accessibilityLabel(services.isRunning ? "Stop JARVIS" : "Start JARVIS")
                        if services.isStarting || services.isStopping {
                            ProgressView()
                                .controlSize(.small)
                                .tint(.white.opacity(0.8))
                                .offset(y: artworkHeight * 0.5)
                                .accessibilityLabel(services.isStarting ? "Starting services" : "Stopping services")
                        }
                    }
                    .frame(maxWidth: .infinity)

                    VStack(spacing: 5) {
                        Text(services.statusMessage)
                            .font(.system(size: 15, weight: .medium, design: .rounded))
                            .multilineTextAlignment(.center)
                            .foregroundStyle(.primary)
                        if services.isStarting || services.isStopping {
                            Text(services.isStarting ? "Starting local services" : "Stopping local services")
                                .font(.system(size: 11))
                                .foregroundStyle(.secondary)
                        }
                    }
                    .frame(maxWidth: 560)

                    LazyVGrid(columns: columns, spacing: 10) {
                        ServiceStatusCard(title: "AI model", detail: services.modelStatus,
                            state: services.displayState(for: services.modelStatus), symbol: "cpu")
                        ServiceStatusCard(title: "Local API", detail: services.apiStatus,
                            state: services.displayState(for: services.apiStatus), symbol: "server.rack")
                        ServiceStatusCard(title: "Tailscale", detail: services.tailnetStatus,
                            state: services.displayState(for: services.tailnetStatus), symbol: "point.3.connected.trianglepath.dotted")
                    }
                    .frame(maxWidth: 760)
                    .frame(maxWidth: .infinity, alignment: .center)

                    Button {
                        Task { if services.canStop { await services.stop() } else { await services.start() } }
                    } label: {
                        Label(services.isStarting ? "Starting…" : (services.isStopping ? "Stopping…" : (services.canStop ? "Stop JARVIS" : "Start JARVIS")),
                              systemImage: services.canStop ? "stop.fill" : "play.fill")
                            .frame(minWidth: 140)
                    }
                    .buttonStyle(.borderedProminent)
                    .disabled(services.isStarting || services.isStopping || (!services.canStart && !services.canStop))
                    .padding(.top, 1)
                }
                .padding(.horizontal, contentInset)
                .padding(.vertical, 20)
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .center)
            }
            .background(Color.black.ignoresSafeArea())
        }
    }
}

private struct ServiceStatusCard: View {
    let title: String
    let detail: String
    let state: ServiceDisplayState
    let symbol: String

    var body: some View {
        VStack(alignment: .leading, spacing: 9) {
            HStack(spacing: 7) {
                Image(systemName: symbol)
                    .font(.system(size: 11, weight: .medium))
                    .foregroundStyle(state.tint)
                Text(title).font(.system(size: 12, weight: .semibold))
                Spacer(minLength: 3)
                Circle().fill(state.tint).frame(width: 6, height: 6)
            }
            Text(detail)
                .font(.system(size: 11))
                .foregroundStyle(.secondary)
                .lineLimit(2)
                .fixedSize(horizontal: false, vertical: true)
        }
        .frame(maxWidth: .infinity, minHeight: 58, alignment: .leading)
        .padding(12)
        .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 12, style: .continuous))
        .overlay(RoundedRectangle(cornerRadius: 12, style: .continuous).stroke(.white.opacity(0.07), lineWidth: 1))
    }
}

private struct SettingsPanel: View {
    @ObservedObject var services: JARVISServices
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        VStack(spacing: 0) {
            HStack {
                VStack(alignment: .leading, spacing: 3) {
                    Text("Settings").font(.system(size: 20, weight: .semibold))
                    Text("Configure your local JARVIS setup")
                        .font(.system(size: 12)).foregroundStyle(.secondary)
                }
                Spacer()
                Button("Done") { dismiss() }.keyboardShortcut(.cancelAction)
            }
            .padding(.horizontal, 20)
            .padding(.vertical, 16)

            Form {
                Section("Project") {
                    HStack(spacing: 12) {
                        Text(services.projectPath)
                            .font(.system(size: 11, design: .monospaced))
                            .lineLimit(1).truncationMode(.middle)
                            .textSelection(.enabled)
                        Spacer(minLength: 4)
                        Button("Choose…", action: services.chooseProjectFolder)
                    }
                }

                Section("iPhone connection") {
                    Label("Private through Tailscale", systemImage: "lock.shield")
                        .font(.system(size: 12, weight: .medium))
                    Text("Your Tailscale account authenticates the iPhone. No API key is stored on either device.")
                        .font(.system(size: 11)).foregroundStyle(.secondary)
                        .fixedSize(horizontal: false, vertical: true)
                }

                Section("Gmail · read only") {
                    HStack {
                        Text(services.gmailStatus)
                            .font(.system(size: 11)).foregroundStyle(.secondary)
                            .textSelection(.enabled)
                        Spacer()
                        Button("Check") { Task { await services.refreshGmailStatus() } }
                        Button("Connect") { Task { await services.connectGmail() } }
                            .disabled(!services.isRunning)
                    }
                    Text("Email content is processed by the local JARVIS model. Save a Google Desktop OAuth client JSON at ~/Library/Application Support/JARVIS/gmail-oauth-client.json.")
                        .font(.system(size: 10)).foregroundStyle(.secondary)
                        .fixedSize(horizontal: false, vertical: true)
                }
            }
            .formStyle(.grouped)

            HStack {
                Spacer()
                Button("Save") { Task { await services.saveSettings(); dismiss() } }
                    .keyboardShortcut(.defaultAction)
                    .disabled(services.isStarting || services.isStopping)
            }
            .padding(16)
        }
        .onAppear { Task { await services.refreshGmailStatus() } }
    }
}
