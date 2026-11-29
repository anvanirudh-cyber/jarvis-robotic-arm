import AppKit
import SwiftUI
import WebKit

private let localAPI = URL(string: "http://127.0.0.1:8000")!
private let ollamaRoot = URL(string: "http://127.0.0.1:11434")!
private let primaryModel = "qwen3:4b-instruct-2507-q4_K_M"
private let routerModel = "qwen3:0.6b"

@main
struct JARVISMacApp: App {
    @StateObject private var services = JARVISServices()
    @NSApplicationDelegateAdaptor(JARVISAppDelegate.self) private var delegate

    var body: some Scene {
        WindowGroup {
            JARVISDesktopView(services: services)
                .frame(minWidth: 420, minHeight: 620)
                .preferredColorScheme(.dark)
                .task {
                    JARVISAppDelegate.services = services
                    await services.start()
                }
        }
        .windowStyle(.hiddenTitleBar)
        .commands { CommandGroup(replacing: .newItem) {} }
    }
}

@MainActor
final class JARVISAppDelegate: NSObject, NSApplicationDelegate {
    static weak var services: JARVISServices?
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
    func applicationWillTerminate(_ notification: Notification) { Self.services?.stop() }
}

@MainActor
final class JARVISServices: ObservableObject {
    @Published var apiStatus = "Waiting"
    @Published var modelStatus = "Waiting"
    @Published var tailnetStatus = "Waiting"
    @Published var titleStatus = "Tap the orb to start JARVIS"
    @Published var isRunning = false
    @Published var isStarting = false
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

    private var hasOwnedServices: Bool {
        apiProcess != nil || ollamaProcess != nil || serveProcess != nil || warmedModel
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

    var orbMode: String {
        // Use the iPhone’s composing state for JARVIS’s normal Mac animation.
        hasError ? "shaping" : "composing"
    }

    var canStop: Bool { isRunning || hasOwnedServices }

    func toggle() async {
        if isRunning || isStarting || hasOwnedServices { stop() } else { await start() }
    }

    func start() async {
        guard !isRunning, !isStarting else { return }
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

        guard await startTailscaleClient() else { hasError = true; return }
        let backend = UserDefaults.standard.string(forKey: "jarvisLLMBackend") ?? "ollama"
        if backend == "mlx" {
            guard await startMLXIfNeeded(python: python) else { hasError = true; return }
        } else {
            guard await startOllamaIfNeeded() else { hasError = true; return }
            guard await warmPrimaryModel() else { hasError = true; return }
        }
        guard await startAPI(python: python, root: root) else { hasError = true; return }
        guard await startTailnetServe() else { hasError = true; return }

        isRunning = true
        titleStatus = "JARVIS is online"
    }

    func stop() {
        if let process = serveProcess, process.isRunning { process.terminate() }
        serveProcess = nil
        tailnetStatus = "Off"

        if let process = apiProcess, process.isRunning { process.terminate() }
        apiProcess = nil
        apiStatus = "Off"

        if warmedModel {
            Task { await unloadPrimaryModel() }
            warmedModel = false
        }
        for process in mlxProcesses where process.isRunning { process.terminate() }
        mlxProcesses.removeAll()
        if startedOllama, let process = ollamaProcess, process.isRunning { process.terminate() }
        ollamaProcess = nil
        startedOllama = false
        modelStatus = "Off"
        isRunning = false
        isStarting = false
        hasError = false
        titleStatus = "JARVIS is off · tap the orb to start"
    }

    func saveSettings() async {
        UserDefaults.standard.set(projectPath, forKey: "jarvisProjectPath")
        stop()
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
        environment["OLLAMA_KEEP_ALIVE"] = "-1"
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
                "model": primaryModel, "prompt": "", "stream": false, "keep_alive": -1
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
                    "model": model, "prompt": "", "stream": false, "keep_alive": -1,
                    "options": ["num_predict": 1]
                ])
            }
        }
    }

    private func warmMLXModelsInBackground() {
        let models = [
            (port: 11434, model: "mlx-community/Qwen3-4B-Instruct-2507-4bit"),
            (port: 11435, model: "mlx-community/Qwen3-0.6B-4bit")
        ]
        for item in models {
            Task.detached(priority: .utility) {
                await self.warmModel(url: URL(string: "http://127.0.0.1:\(item.port)/v1/chat/completions")!, body: [
                    "model": item.model, "messages": [["role": "user", "content": ""]], "max_tokens": 1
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

    private func startMLXIfNeeded(python: URL) async -> Bool {
        modelStatus = "Starting local MLX models…"
        let specs = [
            (port: 11434, model: "mlx-community/Qwen3-4B-Instruct-2507-4bit"),
            (port: 11435, model: "mlx-community/Qwen3-0.6B-4bit")
        ]
        for spec in specs {
            let process = Process()
            process.executableURL = python
            process.arguments = ["-m", "mlx_lm.server", "--model", spec.model, "--host", "127.0.0.1", "--port", String(spec.port)]
            process.standardOutput = FileHandle.nullDevice
            process.standardError = FileHandle.nullDevice
            do { try process.run(); mlxProcesses.append(process) }
            catch { titleStatus = error.localizedDescription; return false }
        }
        for _ in 0..<60 {
            var ready = true
            for (index, process) in mlxProcesses.enumerated() {
                var serverReady = false
                if process.isRunning {
                    serverReady = await localServerIsReady(port: specs[index].port)
                }
                ready = ready && serverReady
            }
            if ready {
                modelStatus = "MLX models are loaded"
                warmMLXModelsInBackground()
                return true
            }
            try? await Task.sleep(for: .seconds(1))
        }
        modelStatus = "MLX models didn’t start"
        return false
    }

    private func localServerIsReady(port: Int) async -> Bool {
        guard let url = URL(string: "http://127.0.0.1:\(port)/v1/models"),
              let (_, response) = try? await URLSession.shared.data(from: url) else { return false }
        return (response as? HTTPURLResponse)?.statusCode == 200
    }

    private func unloadPrimaryModel() async {
        var request = URLRequest(url: ollamaRoot.appendingPathComponent("api/generate"))
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try? JSONSerialization.data(withJSONObject: [
            "model": primaryModel, "prompt": "", "stream": false, "keep_alive": 0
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

        let appPath = "/Applications/Tailscale.app"
        if FileManager.default.fileExists(atPath: appPath) {
            _ = await run("/usr/bin/open", ["-g", "-a", appPath])
        }

        // Launching the Mac client starts its network extension. The CLI then
        // reconnects an already-authenticated device without exposing a key.
        for _ in 0..<5 {
            if await tailnetIsConnected(using: executable) {
                tailnetStatus = "Tailscale is connected"
                return true
            }
            try? await Task.sleep(for: .seconds(1))
        }

        let activation = await run(executable, ["up", "--timeout=15s"])
        if await tailnetIsConnected(using: executable) {
            tailnetStatus = "Tailscale is connected"
            return true
        }

        tailnetStatus = "Tailscale needs attention"
        let detail = activation.output.trimmingCharacters(in: .whitespacesAndNewlines)
        if detail.localizedCaseInsensitiveContains("login") || detail.localizedCaseInsensitiveContains("auth") {
            titleStatus = "Finish the one-time Tailscale sign-in, then tap the orb again"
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
            if await apiHasGmailRoutes(tailnetUser) {
                apiStatus = "Local API is ready"
                return true
            }
            apiStatus = "Updating older local API..."
            guard await stopOutdatedAPI(root: root) else {
                apiStatus = "Old API still running"
                titleStatus = "Quit the older JARVIS API process, then tap the orb again"
                return false
            }
        }
        let process = Process()
        process.executableURL = python
        process.arguments = ["-m", "uvicorn", "src.api:app", "--host", "127.0.0.1", "--port", "8000"]
        process.currentDirectoryURL = root
        var environment = ProcessInfo.processInfo.environment
        environment["JARVIS_TAILSCALE_USER"] = tailnetUser
        environment["JARVIS_LLM_BACKEND"] = UserDefaults.standard.string(forKey: "jarvisLLMBackend") ?? "mlx"
        process.environment = environment
        process.standardOutput = FileHandle.nullDevice
        process.standardError = FileHandle.nullDevice
        do { try process.run(); apiProcess = process }
        catch {
            apiStatus = "Couldn’t start local API"
            titleStatus = error.localizedDescription
            return false
        }
        for _ in 0..<30 {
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
                apiStatus = "Local API is ready"
                return true
            }
            try? await Task.sleep(for: .milliseconds(500))
        }
        apiStatus = "Local API didn’t start"
        titleStatus = "Check the JARVIS project folder and Python environment"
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
        guard let (data, response) = try? await URLSession.shared.data(from: localAPI.appendingPathComponent("health")),
              (response as? HTTPURLResponse)?.statusCode == 200 else { return false }
        return String(data: data, encoding: .utf8)?.contains("JARVIS") == true
    }

    private func apiAcceptsTailnetIdentity(_ user: String) async -> Bool {
        var request = URLRequest(url: localAPI.appendingPathComponent("auth-check"))
        request.setValue(user, forHTTPHeaderField: "Tailscale-User-Login")
        guard let (_, response) = try? await URLSession.shared.data(for: request) else { return false }
        return (response as? HTTPURLResponse)?.statusCode == 200
    }

    private func apiHasGmailRoutes(_ user: String) async -> Bool {
        var request = URLRequest(url: localAPI.appendingPathComponent("integrations/gmail/status"))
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
    @State private var showingSettings = false

    var body: some View {
        GeometryReader { geometry in
            let width = geometry.size.width
            let height = geometry.size.height
            let orbSize: CGFloat = 320
            let sideInset = max(12, min(width * 0.025, 32))

            VStack(spacing: 0) {
                HStack {
                    Text("JARVIS")
                        .font(.system(size: min(22, max(15, width * 0.016)), weight: .medium, design: .rounded))
                        .tracking(5)
                    Spacer()
                    Button { showingSettings = true } label: {
                        Image(systemName: "gearshape")
                            .font(.system(size: 17)).foregroundStyle(.white.opacity(0.82))
                            .frame(width: 44, height: 44)
                            .background(.white.opacity(0.04), in: Circle())
                            .overlay(Circle().stroke(.white.opacity(0.14), lineWidth: 1))
                    }.buttonStyle(.plain).help("JARVIS settings")
                }

                ZStack {
                    OrbWebView(mode: services.orbMode)
                        .frame(width: orbSize, height: orbSize)
                        .contentShape(Circle())
                        .onTapGesture { Task { await services.toggle() } }
                    .accessibilityLabel(services.isRunning ? "Stop JARVIS" : "Start JARVIS")
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .layoutPriority(1)

                Text(services.titleStatus)
                    .font(.system(size: min(17, max(13, width * 0.012)), weight: .regular, design: .rounded))
                    .foregroundStyle(.white.opacity(0.7)).multilineTextAlignment(.center)
                    .frame(maxWidth: 560).padding(.top, 8)

                HStack(spacing: 12) {
                    ServiceRow(title: "LOCAL AI MODEL", detail: services.modelStatus, active: services.modelStatus.contains("loaded") || services.modelStatus.contains("ready"))
                    ServiceRow(title: "JARVIS API", detail: services.apiStatus, active: services.apiStatus.contains("ready"))
                    ServiceRow(title: "TAILSCALE", detail: services.tailnetStatus, active: services.tailnetStatus.contains("active") || services.tailnetStatus.contains("existing"))
                }
                .frame(maxWidth: 900)
                .padding(.top, max(18, height * 0.035))

                Spacer(minLength: height * 0.025)
                Text(services.isStarting ? "STARTING LOCAL SERVICES" : (services.canStop ? "TAP THE ORB TO STOP" : "TAP THE ORB TO START"))
                    .font(.system(size: 10, weight: .medium, design: .rounded)).tracking(2.2)
                    .foregroundStyle(.white.opacity(0.34))
            }
            .padding(.horizontal, sideInset)
            .padding(.top, max(8, height * 0.015))
            .padding(.bottom, max(18, height * 0.03))
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .background(Color.black.ignoresSafeArea())
            .sheet(isPresented: $showingSettings) {
                SettingsPanel(services: services).frame(width: 480, height: 430)
            }
        }
    }
}

private struct ServiceRow: View {
    let title: String
    let detail: String
    let active: Bool
    var body: some View {
        HStack(spacing: 10) {
            Circle().fill(active ? Color.white : Color.white.opacity(0.22)).frame(width: 6, height: 6)
                .shadow(color: active ? .white.opacity(0.6) : .clear, radius: 5)
            VStack(alignment: .leading, spacing: 5) {
                Text(title).font(.system(size: 9, weight: .semibold, design: .rounded)).tracking(1.4)
                    .foregroundStyle(.white.opacity(0.42))
                Text(detail).font(.system(size: 11, weight: .regular, design: .rounded))
                    .foregroundStyle(.white.opacity(0.76)).lineLimit(2).fixedSize(horizontal: false, vertical: true)
            }
            Spacer(minLength: 0)
        }
        .frame(maxWidth: .infinity, minHeight: 66, alignment: .leading)
        .padding(.horizontal, 14)
        .padding(.vertical, 10)
        .background(Color.white.opacity(0.035), in: RoundedRectangle(cornerRadius: 14, style: .continuous))
        .overlay(RoundedRectangle(cornerRadius: 14, style: .continuous).stroke(Color.white.opacity(0.09), lineWidth: 1))
    }
}

private struct SettingsPanel: View {
    @ObservedObject var services: JARVISServices
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            HStack { Text("JARVIS Settings").font(.system(size: 20, weight: .semibold)); Spacer(); Button("Done") { dismiss() }.buttonStyle(.plain) }
            Text("Project folder").font(.system(size: 12, weight: .semibold)).foregroundStyle(.white.opacity(0.55)).textCase(.uppercase)
            HStack {
                Text(services.projectPath).font(.system(size: 11, design: .monospaced)).lineLimit(1).truncationMode(.middle)
                Button("Choose...", action: services.chooseProjectFolder)
            }
            Text("Private iPhone connection").font(.system(size: 12, weight: .semibold)).foregroundStyle(.white.opacity(0.55)).textCase(.uppercase)
            Text("The iPhone is authenticated automatically through your Tailscale account. No API key is stored on either device.")
                .font(.system(size: 11)).foregroundStyle(.white.opacity(0.55))
            Divider().overlay(.white.opacity(0.1))
            HStack {
                Text("Gmail read access").font(.system(size: 12, weight: .semibold)).foregroundStyle(.white.opacity(0.55)).textCase(.uppercase)
                Spacer()
                Button("Check") { Task { await services.refreshGmailStatus() } }
                Button("Connect") { Task { await services.connectGmail() } }.disabled(!services.isRunning)
            }
            Text(services.gmailStatus)
                .font(.system(size: 11)).foregroundStyle(.white.opacity(0.68)).textSelection(.enabled)
            Text("Read-only. Email content is processed by the local JARVIS model. Save a Google Desktop OAuth client JSON at ~/Library/Application Support/JARVIS/gmail-oauth-client.json.")
                .font(.system(size: 10)).foregroundStyle(.white.opacity(0.42)).fixedSize(horizontal: false, vertical: true)
            Spacer()
            HStack { Spacer(); Button("Save") { Task { await services.saveSettings(); dismiss() } }.keyboardShortcut(.defaultAction) }
        }
        .padding(24)
        .background(Color(red: 0.045, green: 0.045, blue: 0.05))
        .onAppear { Task { await services.refreshGmailStatus() } }
    }
}

private struct OrbWebView: NSViewRepresentable {
    let mode: String
    func makeCoordinator() -> Coordinator { Coordinator() }
    func makeNSView(context: Context) -> WKWebView {
        let configuration = WKWebViewConfiguration()
        let contentController = WKUserContentController()
        contentController.add(context.coordinator, name: "orbDiagnostic")
        contentController.addUserScript(WKUserScript(
            source: "window.addEventListener('error',e=>window.webkit.messageHandlers.orbDiagnostic.postMessage(String(e.message||e.error||'script error')));window.addEventListener('unhandledrejection',e=>window.webkit.messageHandlers.orbDiagnostic.postMessage(String(e.reason||'promise rejection')));",
            injectionTime: .atDocumentStart,
            forMainFrameOnly: true
        ))
        configuration.userContentController = contentController
        let view = WKWebView(frame: .zero, configuration: configuration)
        view.wantsLayer = true
        view.layer?.backgroundColor = NSColor.black.cgColor
        view.setValue(true, forKey: "drawsBackground")
        view.underPageBackgroundColor = NSColor.black
        view.navigationDelegate = context.coordinator
        guard let htmlURL = Bundle.main.url(forResource: "native-orb", withExtension: "html"),
              let scriptURL = Bundle.main.url(forResource: "thinking-orb.bundle", withExtension: "js"),
              let html = try? String(contentsOf: htmlURL, encoding: .utf8),
              let script = try? String(contentsOf: scriptURL, encoding: .utf8) else {
            NSLog("JARVIS orb HTML or bundled renderer is missing from the app resources")
            return view
        }
        let placeholder = "<script src=\"./thinking-orb.bundle.js\"></script>"
        guard html.contains(placeholder) else {
            NSLog("JARVIS orb HTML is missing the renderer placeholder")
            return view
        }
        let inlineHTML = html.replacingOccurrences(
            of: placeholder,
            with: "<script>\n\(script)\n</script>",
            range: nil
        )
        view.loadHTMLString(inlineHTML, baseURL: URL(string: "https://jarvis.local/"))
        context.coordinator.webView = view
        return view
    }
    func updateNSView(_ view: WKWebView, context: Context) {
        context.coordinator.update(mode: mode)
    }
    final class Coordinator: NSObject, WKNavigationDelegate, WKScriptMessageHandler {
        weak var webView: WKWebView?
        var mode = "breathing"

        func update(mode: String) {
            self.mode = mode
            applyMode()
        }

        func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
            NSLog("JARVIS orb HTML finished loading")
            applyMode()
            resizeOrb()
            webView.evaluateJavaScript("JSON.stringify({state:document.readyState,renderer:!!window.JarvisThinkingOrb,canvas:!!document.getElementById('orbCanvas'),width:document.getElementById('orbCanvas')?.getBoundingClientRect().width||0})") { value, error in
                if let error { NSLog("JARVIS orb diagnostics failed: %@", error.localizedDescription) }
                else { NSLog("JARVIS orb diagnostics: %@", String(describing: value)) }
            }
        }

        func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
            NSLog("JARVIS orb navigation failed: %@", error.localizedDescription)
        }

        func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
            NSLog("JARVIS orb navigation failed before load: %@", error.localizedDescription)
        }

        func applyMode() { webView?.evaluateJavaScript("window.setJarvisOrbMode && window.setJarvisOrbMode('\\(mode)')") }
        func resizeOrb() {
            webView?.evaluateJavaScript("window.dispatchEvent(new Event('resize'));window.JarvisThinkingOrb?.resize()")
        }

        func userContentController(_ userContentController: WKUserContentController, didReceive message: WKScriptMessage) {
            NSLog("JARVIS orb JavaScript error: %@", String(describing: message.body))
        }
    }
}

