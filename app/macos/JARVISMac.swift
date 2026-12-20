import AppKit
import SwiftUI
import Darwin

private let localAPI = URL(string: "http://127.0.0.1:8000")!
private let appLogo: NSImage = {
    guard let url = Bundle.main.url(forResource: "AppIcon", withExtension: "png"),
          let image = NSImage(contentsOf: url) else { return NSImage(size: NSSize(width: 48, height: 48)) }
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

        Window("JARVIS Settings", id: "settings") {
            SettingsPanel(services: services)
                .frame(width: 540, height: 470)
                .background(Color(nsColor: .windowBackgroundColor))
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
                Image(nsImage: appLogo)
                    .resizable()
                    .interpolation(.high)
                    .aspectRatio(contentMode: .fit)
                    .frame(width: 46, height: 46)
                    .accessibilityHidden(true)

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
            .animation(.smooth(duration: 0.2), value: services.displayState)
            .animation(.smooth(duration: 0.2), value: services.statusMessage)

            VStack(spacing: 0) {
                MenuBarServiceStatus(title: "AI backend", detail: services.modelStatus,
                    state: services.displayState(for: services.modelStatus), symbol: "cpu")
                MenuBarServiceStatus(title: "Local API", detail: services.apiStatus,
                    state: services.displayState(for: services.apiStatus), symbol: "server.rack")
                MenuBarServiceStatus(title: "Tailscale", detail: services.tailnetStatus,
                    state: services.displayState(for: services.tailnetStatus), symbol: "point.3.connected.trianglepath.dotted")
            }
            .padding(.vertical, 4)

            Button {
                Task {
                    if services.canStop {
                        await services.stop()
                    } else if services.canStart {
                        await services.start()
                    }
                }
            } label: {
                HStack(spacing: 7) {
                    if services.isStopping || services.isStarting {
                        ProgressView().controlSize(.small)
                    } else {
                        Image(systemName: services.canStop ? "stop.fill" : "play.fill")
                    }
                    Text(services.isStopping ? "Stopping…" : services.isStarting ? "Starting…" : services.canStop ? "Stop" : "Start")
                }
                .frame(maxWidth: .infinity)
            }
            .buttonStyle(.bordered)
            .jarvisPressFeedback()
            .disabled(!services.canStop && !services.canStart)
            .animation(.smooth(duration: 0.2), value: services.isStopping)
            .animation(.smooth(duration: 0.2), value: services.isStarting)
            .padding(.top, 12)

            HStack(spacing: 8) {
                Button {
                    let isOpen = NSApp.windows.contains { $0.title == "JARVIS Settings" && $0.isVisible }
                    withAnimation(.smooth(duration: 0.34)) { services.isSettingsOpen = !isOpen }
                    Task { @MainActor in
                        try? await Task.sleep(for: .milliseconds(110))
                        if isOpen {
                            NSApp.windows.first { $0.title == "JARVIS Settings" && $0.isVisible }?.close()
                        } else {
                            JARVISWindowFocus.open("settings", title: "JARVIS Settings", using: openWindow)
                        }
                    }
                } label: {
                    Text("Settings")
                }
                .buttonStyle(.plain)
                .jarvisPressFeedback()
                .onHover { isHovering in
                    if isHovering { NSCursor.pointingHand.set() }
                    else { NSCursor.arrow.set() }
                }

                Spacer()

            }
            .font(.system(size: 11, weight: .medium))
            .padding(.top, 12)
            .animation(.smooth(duration: 0.2), value: services.displayState)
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
        .animation(.smooth(duration: 0.2), value: detail)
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
    @Published var titleStatus = "Starting JARVIS services…"
    @Published var isRunning = false
    @Published var isStarting = false
    @Published var isStopping = false
    @Published var hasError = false
    @Published var projectPath: String
    @Published var isSettingsOpen = false

    private var apiProcess: Process?
    private var mlxProcesses: [Process] = []
    private var serveProcess: Process?
    private var tailnetIdentity = ""
    private var stopRequested = false
    private var piperProvisioningWarning: String?
    private var processLogHandles: [String: FileHandle] = [:]
    private var restartControlFD: Int32 = -1
    private var restartControlSource: DispatchSourceRead?

    private var hasOwnedServices: Bool {
        apiProcess != nil || serveProcess != nil || !mlxProcesses.isEmpty
    }

    init() {
        projectPath = UserDefaults.standard.string(forKey: "jarvisProjectPath")
            ?? Self.detectProjectPath()
        startRestartControlSocket()
    }

    deinit {
        restartControlSource?.cancel()
        if restartControlFD >= 0 { Darwin.close(restartControlFD) }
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
        let mlxLaunched = await launchMLXBackend(python: python)
        guard !stopRequested else { return }
        let piperProvisioner = root.appendingPathComponent("scripts/provision_piper_model.sh")
        let piperResult = await run(piperProvisioner.path, [])
        piperProvisioningWarning = piperResult.status == 0
            ? nil
            : (piperResult.output.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
                ? "Provisioning script exited with status \(piperResult.status)."
                : piperResult.output.trimmingCharacters(in: .whitespacesAndNewlines))
        guard !stopRequested else { return }
        guard await startAPI(python: python, root: root) else { hasError = !stopRequested; return }
        guard !stopRequested else { return }
        guard await startTailnetServe() else { hasError = !stopRequested; return }
        guard mlxLaunched else { hasError = true; return }
        guard await waitForMLXModels() else { hasError = !stopRequested; return }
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

        let appProcesses = [serveProcess, apiProcess].compactMap { $0 } + mlxProcesses
        for process in appProcesses where process.isRunning { process.terminate() }
        while isStarting { try? await Task.sleep(for: .milliseconds(100)) }

        let processes = [serveProcess, apiProcess].compactMap { $0 } + mlxProcesses
        for process in processes where process.isRunning { process.terminate() }
        while processes.contains(where: \.isRunning) {
            try? await Task.sleep(for: .milliseconds(100))
        }

        closeProcessLogs()
        serveProcess = nil
        apiProcess = nil
        mlxProcesses.removeAll()
        tailnetStatus = "Off"
        apiStatus = "Off"
        modelStatus = "Off"
        isRunning = false
        hasError = false
        titleStatus = "JARVIS is off"
        isStopping = false
    }

    private func restartManagedAPI() async -> Bool {
        guard !isStarting, !isStopping, let process = apiProcess, !tailnetIdentity.isEmpty else { return false }
        isStarting = true
        apiStatus = "Restarting local API…"
        titleStatus = "Restarting local API…"
        defer { isStarting = false }
        if process.isRunning { process.terminate() }
        for _ in 0..<100 {
            if !process.isRunning { break }
            try? await Task.sleep(for: .milliseconds(100))
        }
        guard !process.isRunning else {
            apiStatus = "API did not stop"
            return false
        }
        apiProcess = nil
        try? processLogHandles.removeValue(forKey: "api.log")?.close()
        let root = URL(fileURLWithPath: projectPath).standardizedFileURL
        let python = root.appendingPathComponent(".venv/bin/python")
        let started = await startAPI(python: python, root: root)
        if started { titleStatus = isRunning ? "JARVIS is online" : titleStatus }
        else { hasError = true }
        return started
    }

    private func startRestartControlSocket() {
        let support = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("JARVIS", isDirectory: true)
        do {
            try FileManager.default.createDirectory(at: support, withIntermediateDirectories: true,
                attributes: [.posixPermissions: 0o700])
            try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: support.path)
        } catch { return }
        let path = support.appendingPathComponent("control.sock").path
        let listener = Darwin.socket(AF_UNIX, SOCK_STREAM, 0)
        guard listener >= 0 else { return }
        let probe = Darwin.socket(AF_UNIX, SOCK_STREAM, 0)
        guard probe >= 0 else { Darwin.close(listener); return }
        var existing = sockaddr_un()
        existing.sun_len = UInt8(MemoryLayout<sockaddr_un>.size)
        existing.sun_family = sa_family_t(AF_UNIX)
        _ = path.withCString { source in strlcpy(&existing.sun_path.0, source, MemoryLayout.size(ofValue: existing.sun_path)) }
        let existingConnection = withUnsafePointer(to: &existing) {
            $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                Darwin.connect(probe, $0, socklen_t(MemoryLayout<sockaddr_un>.size))
            }
        }
        let probeError = errno
        Darwin.close(probe)
        if existingConnection == 0 { Darwin.close(listener); return }
        if probeError == ECONNREFUSED || probeError == ENOENT {
            var info = stat()
            if lstat(path, &info) == 0, (info.st_mode & S_IFMT) == S_IFSOCK,
               info.st_uid == getuid() { _ = unlink(path) }
        } else { Darwin.close(listener); return }
        var address = sockaddr_un()
        address.sun_len = UInt8(MemoryLayout<sockaddr_un>.size)
        address.sun_family = sa_family_t(AF_UNIX)
        let bytes = Array(path.utf8CString)
        guard bytes.count <= MemoryLayout.size(ofValue: address.sun_path) else { Darwin.close(listener); return }
        _ = path.withCString { source in strlcpy(&address.sun_path.0, source, MemoryLayout.size(ofValue: address.sun_path)) }
        let bindResult = withUnsafePointer(to: &address) {
            $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                Darwin.bind(listener, $0, socklen_t(MemoryLayout<sockaddr_un>.size))
            }
        }
        guard bindResult == 0, Darwin.listen(listener, 4) == 0 else {
            Darwin.close(listener)
            return
        }
        _ = Darwin.chmod(path, 0o600)
        restartControlFD = listener
        let source = DispatchSource.makeReadSource(fileDescriptor: listener, queue: .global(qos: .utility))
        source.setEventHandler { [weak self] in
            var peer = sockaddr_storage()
            var length = socklen_t(MemoryLayout<sockaddr_storage>.size)
            let client = withUnsafeMutablePointer(to: &peer) {
                $0.withMemoryRebound(to: sockaddr.self, capacity: 1) { Darwin.accept(listener, $0, &length) }
            }
            guard client >= 0 else { return }
            var euid: uid_t = 0
            var egid: gid_t = 0
            guard getpeereid(client, &euid, &egid) == 0, euid == getuid() else {
                Darwin.close(client)
                return
            }
            var request = [UInt8](repeating: 0, count: 64)
            let count = Darwin.recv(client, &request, request.count, 0)
            guard count > 0, String(bytes: request[..<count], encoding: .utf8)?.trimmingCharacters(in: .whitespacesAndNewlines) == "restart-api" else {
                Darwin.close(client)
                return
            }
            var noSignal: Int32 = 1
            setsockopt(client, SOL_SOCKET, SO_NOSIGPIPE, &noSignal, socklen_t(MemoryLayout.size(ofValue: noSignal)))
            Task { @MainActor [weak self] in
                let ok = await self?.restartManagedAPI() ?? false
                let response = Array((ok ? "OK\n" : "ERROR\n").utf8)
                _ = response.withUnsafeBytes { Darwin.write(client, $0.baseAddress, $0.count) }
                Darwin.close(client)
            }
        }
        source.setCancelHandler { unlink(path) }
        restartControlSource = source
        source.resume()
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
            if await apiHasCurrentVersion(tailnetUser) {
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
        process.environment = environment
        do {
            try attachLogs(to: process, named: "api.log")
            if let piperProvisioningWarning {
                try processLogHandles["api.log"]?.write(contentsOf: Data(
                    "Piper model provisioning failed; starting API without Piper voice files: \(piperProvisioningWarning)\n".utf8
                ))
            }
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
                guard await apiHasCurrentVersion(tailnetUser) else {
                    apiStatus = "API version check failed"
                    titleStatus = "Restart JARVIS and check its project folder"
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

    private func apiHasCurrentVersion(_ user: String) async -> Bool {
        var request = URLRequest(url: localAPI.appendingPathComponent("auth-check"))
        request.timeoutInterval = 3
        request.setValue(user, forHTTPHeaderField: "Tailscale-User-Login")
        guard let (data, response) = try? await URLSession.shared.data(for: request),
              (response as? HTTPURLResponse)?.statusCode == 200,
              let result = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return false }
        return result["authorized"] as? Bool == true && result["api_version"] as? Int == 2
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

}

private struct JARVISPressFeedback: ViewModifier {
    @GestureState private var isPressed = false

    func body(content: Content) -> some View {
        content
            .scaleEffect(isPressed ? 0.975 : 1)
            .animation(.smooth(duration: 0.16), value: isPressed)
            .simultaneousGesture(
                DragGesture(minimumDistance: 0)
                    .updating($isPressed) { _, state, _ in state = true }
            )
    }
}

private extension View {
    func jarvisPressFeedback() -> some View { modifier(JARVISPressFeedback()) }
}

private struct SettingsPanel: View {
    @ObservedObject var services: JARVISServices
    @Environment(\.dismiss) private var dismiss
    @State private var isSaving = false

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 14) {
                HStack {
                    VStack(alignment: .leading, spacing: 3) {
                        Text("Settings").font(.system(size: 20, weight: .semibold))
                        Text("Configure your local JARVIS setup")
                            .font(.system(size: 12)).foregroundStyle(.secondary)
                    }
                    Spacer()
                    Button("Done") { dismiss() }
                        .keyboardShortcut(.cancelAction)
                        .jarvisPressFeedback()
                }

                GroupBox("Project") {
                    HStack(spacing: 12) {
                        Text(services.projectPath)
                            .font(.system(size: 11, design: .monospaced))
                            .lineLimit(1).truncationMode(.middle)
                            .textSelection(.enabled)
                        Spacer(minLength: 4)
                        Button("Choose…", action: services.chooseProjectFolder)
                            .jarvisPressFeedback()
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                }

                GroupBox("iPhone connection") {
                    VStack(alignment: .leading, spacing: 8) {
                        Label("Private through Tailscale", systemImage: "lock.shield")
                            .font(.system(size: 12, weight: .medium))
                        Text("Your Tailscale account authenticates the iPhone. No API key is stored on either device.")
                            .font(.system(size: 11)).foregroundStyle(.secondary)
                            .fixedSize(horizontal: false, vertical: true)
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                }

                GroupBox("Apple Mail & Notes") {
                    VStack(alignment: .leading, spacing: 8) {
                        Label("Read-only local search", systemImage: "lock.shield")
                            .font(.system(size: 12, weight: .medium))
                        Text("First search asks for Automation access. Allow JARVIS under System Settings → Privacy & Security → Automation.")
                            .font(.system(size: 10)).foregroundStyle(.secondary)
                            .fixedSize(horizontal: false, vertical: true)
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                }

                HStack {
                    Spacer()
                    Button {
                        Task {
                            isSaving = true
                            await services.saveSettings()
                            isSaving = false
                            dismiss()
                        }
                    } label: {
                        HStack(spacing: 6) {
                            if isSaving { ProgressView().controlSize(.small) }
                            Text(isSaving ? "Saving…" : "Save")
                        }
                    }
                    .keyboardShortcut(.defaultAction)
                    .disabled(isSaving || services.isStarting || services.isStopping)
                    .jarvisPressFeedback()
                }
            }
            .padding(16)
            .frame(maxWidth: .infinity, minHeight: 438, alignment: .topLeading)
            .contentShape(Rectangle())
        }
        .scrollIndicators(.visible)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Color(nsColor: .windowBackgroundColor).contentShape(Rectangle()))
        .animation(.smooth(duration: 0.2), value: isSaving)
        .onAppear {
            services.isSettingsOpen = true
        }
        .onDisappear { services.isSettingsOpen = false }
    }
}
