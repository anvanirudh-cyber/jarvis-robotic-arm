import SwiftUI
import WebKit

struct ContentView: View {
    @ObservedObject var model: JARVISModel
    @State private var showingSettings = false

    var body: some View {
        GeometryReader { geometry in
            ZStack {
                Color.black.ignoresSafeArea()
                VStack(spacing: 0) {
                    HStack {
                        Text("JARVIS")
                            .font(.system(size: 17, weight: .medium, design: .rounded))
                            .tracking(5)
                            .foregroundStyle(.white.opacity(0.88))
                        Spacer()
                        Button { showingSettings = true } label: {
                            Image(systemName: "gearshape")
                                .font(.system(size: 17, weight: .regular))
                                .foregroundStyle(.white.opacity(0.8))
                                .frame(width: 42, height: 42)
                                .background(Color.white.opacity(0.035), in: Circle())
                                .overlay(Circle().stroke(.white.opacity(0.14), lineWidth: 1))
                                .contentShape(Rectangle())
                        }
                        .accessibilityLabel("Settings")
                    }
                    .padding(.horizontal, 30)
                    .padding(.top, 14)

                    Spacer(minLength: 10)
                    let orbSize = min(geometry.size.height * 0.66, geometry.size.width * 0.42, 380)
                    ZStack {
                        NativeOrbView(mode: model.orbMode)
                            .frame(width: orbSize, height: orbSize)
                            .allowsHitTesting(false)
                            .accessibilityHidden(true)
                        Button(action: model.orbTapped) {
                            Circle()
                                .fill(Color.white.opacity(0.001))
                                .contentShape(Circle())
                                .frame(width: orbSize, height: orbSize)
                        }
                        .buttonStyle(.plain)
                        .accessibilityLabel(model.orbAccessibilityLabel)
                        .accessibilityHint("Tap once to start listening. Tap again when you are finished speaking.")
                    }
                    .frame(width: orbSize, height: orbSize)
                    Spacer(minLength: 22)
                }
            }
            .sheet(isPresented: $showingSettings) {
                SettingsView(model: model)
                    .presentationDetents([.medium, .large])
                    .presentationDragIndicator(.visible)
            }
            .alert("JARVIS", isPresented: Binding(get: { model.alertMessage != nil }, set: { if !$0 { model.alertMessage = nil } })) {
                Button("OK", role: .cancel) { model.alertMessage = nil }
            } message: {
                Text(model.alertMessage ?? "")
            }
        }
    }
}

private struct NativeOrbView: UIViewRepresentable {
    let mode: OrbMode
    func makeCoordinator() -> Coordinator { Coordinator() }
    func makeUIView(context: Context) -> WKWebView {
        let configuration = WKWebViewConfiguration()
        configuration.setURLSchemeHandler(context.coordinator.schemeHandler, forURLScheme: "jarvis-orb")
        let webView = WKWebView(frame: .zero, configuration: configuration)
        webView.isOpaque = false
        webView.backgroundColor = .black
        webView.scrollView.isScrollEnabled = false
        webView.isUserInteractionEnabled = false
        webView.navigationDelegate = context.coordinator
        context.coordinator.webView = webView
        if let page = URL(string: "jarvis-orb://bundle/native-orb.html") {
            webView.load(URLRequest(url: page))
        }
        return webView
    }
    func updateUIView(_ webView: WKWebView, context: Context) {
        context.coordinator.mode = mode
        context.coordinator.applyMode()
    }
    final class Coordinator: NSObject, WKNavigationDelegate {
        let schemeHandler = OrbBundleSchemeHandler()
        weak var webView: WKWebView?
        var mode: OrbMode = .ready

        func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
            applyMode()
        }

        func applyMode() {
            let rendererMode: String
            switch mode {
            case .ready, .thinking: rendererMode = "breathing"
            case .listening, .speaking: rendererMode = "listening"
            }
            webView?.evaluateJavaScript("window.setJarvisOrbMode && window.setJarvisOrbMode('\(rendererMode)')")
        }
    }
}

private final class OrbBundleSchemeHandler: NSObject, WKURLSchemeHandler {
    func webView(_ webView: WKWebView, start urlSchemeTask: WKURLSchemeTask) {
        guard let url = urlSchemeTask.request.url else {
            urlSchemeTask.didFailWithError(URLError(.badURL))
            return
        }
        let resourceName = url.lastPathComponent
        guard ["native-orb.html", "thinking-orb.js", "thinking-orbs-engine.js"].contains(resourceName),
              let fileURL = Bundle.main.url(forResource: resourceName, withExtension: nil),
              let data = try? Data(contentsOf: fileURL) else {
            urlSchemeTask.didFailWithError(URLError(.fileDoesNotExist))
            return
        }
        let mimeType = resourceName.hasSuffix(".html") ? "text/html" : "text/javascript"
        let response = URLResponse(url: url, mimeType: mimeType, expectedContentLength: data.count, textEncodingName: "utf-8")
        urlSchemeTask.didReceive(response)
        urlSchemeTask.didReceive(data)
        urlSchemeTask.didFinish()
    }

    func webView(_ webView: WKWebView, stop urlSchemeTask: WKURLSchemeTask) {}
}

private struct SettingsView: View {
    @ObservedObject var model: JARVISModel
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            Form {
                Section("Private connection") {
                    TextField("https://your-device.your-tailnet.ts.net", text: $model.serverAddress)
                        .textInputAutocapitalization(.never)
                        .keyboardType(.URL)
                        .autocorrectionDisabled()
                    Button(model.isBusy ? "Connecting…" : (model.isConnected ? "Connected to JARVIS" : "Connect")) {
                        Task {
                            await model.connect()
                            if model.isConnected {
                                await model.prepareVoiceModels()
                                if model.whisperReady && model.piperReady {
                                    dismiss()
                                    await model.startWakeWordListeningIfReady()
                                }
                            }
                        }
                    }
                    .disabled(model.isBusy || model.voiceSetupInProgress)
                    .buttonStyle(.borderedProminent)
                    Text("Use your Mac’s HTTPS Tailscale address. Tailscale verifies your account automatically; no API key is needed on this iPhone.")
                        .font(.footnote)
                        .foregroundStyle(.secondary)
                    Text(model.settingsStatus)
                        .font(.footnote)
                        .foregroundStyle(.secondary)
                }

                Section("On-device voice") {
                    LabeledContent("Speech recognition", value: model.whisperReady ? "Ready on iPhone" : "Whisper English")
                    LabeledContent("Spoken reply", value: model.piperReady ? "Piper Alan · 235 WPM" : "Piper Alan · not downloaded")
                    Button(model.voiceSetupInProgress ? "Preparing on this iPhone…" : "Prepare voice models on this iPhone") {
                        Task { await model.prepareVoiceModels() }
                    }
                    .disabled(!model.isConnected || model.voiceSetupInProgress)
                }

                Section("Text mode") {
                    ForEach(model.messages) { message in
                        VStack(alignment: .leading, spacing: 4) {
                            Text(message.isUser ? "You" : "JARVIS").font(.caption).foregroundStyle(.secondary)
                            Text(message.text).textSelection(.enabled)
                        }
                        .padding(.vertical, 3)
                    }
                    HStack {
                        TextField("Message JARVIS…", text: $model.draftMessage, axis: .vertical)
                        Button("Send") { Task { await model.sendDraft() } }
                            .disabled(model.draftMessage.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty || model.isBusy)
                    }
                }
            }
            .scrollContentBackground(.hidden)
            .background(Color.black)
            .navigationTitle("JARVIS Settings")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) { Button("Done") { dismiss() } }
            }
        }
        .preferredColorScheme(.dark)
    }
}
