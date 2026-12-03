import SwiftUI

struct ContentView: View {
    @ObservedObject var model: JARVISModel
    @State private var showingSettings = false

    var body: some View {
        GeometryReader { geometry in
            ZStack {
                Color.black.ignoresSafeArea()
                VStack(spacing: 0) {
                    HStack {
                        VStack(alignment: .leading, spacing: 4) {
                            Text("JARVIS")
                                .font(.system(size: 17, weight: .medium, design: .rounded))
                                .tracking(5)
                                .foregroundStyle(.white.opacity(0.88))
                            Text(model.connectionStatus)
                                .font(.system(size: 10, weight: .regular, design: .rounded))
                                .foregroundStyle(model.isConnected ? Color.green : Color.white.opacity(0.58))
                        }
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
                        Image("JarvisCircular")
                            .resizable()
                            .aspectRatio(contentMode: .fit)
                            .frame(width: orbSize, height: orbSize)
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
