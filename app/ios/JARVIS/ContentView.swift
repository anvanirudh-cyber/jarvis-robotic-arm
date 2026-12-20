import SwiftUI
import simd

struct ContentView: View {
    @ObservedObject var model: JARVISModel
    @State private var showingSettings = false
    @State private var settingsRotation = 0.0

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
                                .contentTransition(.opacity)
                                .animation(.smooth(duration: 0.2), value: model.connectionStatus)
                        }
                        Spacer()
                        Button {
                            withAnimation(.smooth(duration: 0.34)) {
                                let opening = !showingSettings
                                settingsRotation = opening ? 60 : 0
                                showingSettings = opening
                            }
                        } label: {
                            SettingsGearIcon()
                                .rotationEffect(.degrees(settingsRotation))
                                .animation(.smooth(duration: 0.34), value: settingsRotation)
                                .frame(width: 42, height: 42)
                                .background(Color.white.opacity(0.035), in: Circle())
                                .overlay(Circle().stroke(.white.opacity(0.14), lineWidth: 1))
                                .contentShape(Rectangle())
                        }
                        .buttonStyle(.plain)
                        .jarvisPressFeedback()
                        .accessibilityLabel("Settings")
                    }
                    .padding(.horizontal, 30)
                    .padding(.top, 14)

                    Spacer(minLength: 0)
                    WireframeOrb(mode: model.orbMode)
                        .frame(width: min(geometry.size.width * 0.98, 390),
                               height: min(geometry.size.height * 0.70, 390))
                        .accessibilityHidden(true)
                    Spacer(minLength: 0)
                }
            }
            .sheet(isPresented: $showingSettings) {
                SettingsView(model: model, showingSettings: $showingSettings,
                             settingsRotation: $settingsRotation)
                    .presentationDetents([.medium, .large])
                    .presentationDragIndicator(.visible)
            }
            .alert("JARVIS", isPresented: Binding(get: { model.alertMessage != nil }, set: { if !$0 { model.alertMessage = nil } })) {
                Button("OK", role: .cancel) { model.alertMessage = nil }
                    .jarvisPressFeedback()
            } message: {
                Text(model.alertMessage ?? "")
            }
            .onChange(of: showingSettings) { _, isOpen in
                if !isOpen && settingsRotation != 0 {
                    withAnimation(.smooth(duration: 0.34)) { settingsRotation = 0 }
                }
            }
        }
    }
}

private struct WireframeOrb: View {
    let mode: OrbMode

    var body: some View {
        TimelineView(.animation(minimumInterval: 1.0 / 30.0, paused: false)) { timeline in
            Canvas { context, size in
                let time = timeline.date.timeIntervalSinceReferenceDate
                let center = CGPoint(x: size.width / 2, y: size.height / 2)
                let radius = min(size.width, size.height) * 0.45
                let rotationSpeed = mode == .thinking ? 1.35 : 0.7
                let rotationPeriod = 2 * Double.pi / rotationSpeed
                let spin = -(time.truncatingRemainder(dividingBy: rotationPeriod)) * rotationSpeed
                let axis = simd_normalize(SIMD3<Double>(0.28, 0.82, 0.78))
                let reference = SIMD3<Double>(0, 0, 1)
                let basisX = simd_normalize(simd_cross(reference, axis))
                let basisZ = simd_cross(basisX, axis)

                func vertex(latitude: Double, longitude: Double) -> SIMD3<Double> {
                    // Advancing longitude spins each meridian around the fixed pole axis.
                    let rotatingLongitude = longitude - spin
                    let local = SIMD3<Double>(cos(latitude) * cos(rotatingLongitude),
                                              sin(latitude),
                                              cos(latitude) * sin(rotatingLongitude))
                    // Local north/south poles align with the tilted rotation axis.
                    return basisX * local.x + axis * local.y + basisZ * local.z
                }

                func project(_ point: SIMD3<Double>) -> CGPoint {
                    let perspective = 1 / (1.3 - point.z * 0.18)
                    return CGPoint(x: center.x + point.x * radius * perspective,
                                   y: center.y - point.y * radius * perspective)
                }

                let lineColor: Color
                switch mode {
                case .ready:
                    lineColor = Color(red: 0.36, green: 0.78, blue: 1.0)
                case .listening, .speaking:
                    lineColor = Color(red: 1.0, green: 0.66, blue: 0.20)
                case .thinking:
                    lineColor = Color(red: 0.25, green: 0.48, blue: 1.0)
                case .error:
                    lineColor = Color(red: 1.0, green: 0.20, blue: 0.22)
                }
                var mesh = Path()
                var frontLines = Path()

                func appendCurve(_ vertices: [SIMD3<Double>]) {
                    for index in 1..<vertices.count {
                        let start = vertices[index - 1]
                        let end = vertices[index]
                        let startFront = start.z >= 0
                        let endFront = end.z >= 0
                        if startFront && endFront {
                            frontLines.move(to: project(start))
                            frontLines.addLine(to: project(end))
                        } else if startFront != endFront {
                            let fraction = start.z / (start.z - end.z)
                            let crossing = start + (end - start) * fraction
                            if startFront {
                                frontLines.move(to: project(start))
                                frontLines.addLine(to: project(crossing))
                            } else {
                                frontLines.move(to: project(crossing))
                                frontLines.addLine(to: project(end))
                            }
                        }
                    }
                }

                for index in 1...9 {
                    let latitude = -Double.pi / 2 + Double(index) * .pi / 10
                    var vertices: [SIMD3<Double>] = []
                    for step in 0...128 {
                        let longitude = Double(step) * 2 * .pi / 128
                        let vertex = vertex(latitude: latitude, longitude: longitude)
                        let projected = project(vertex)
                        if step == 0 { mesh.move(to: projected) } else { mesh.addLine(to: projected) }
                        vertices.append(vertex)
                    }
                    mesh.closeSubpath()
                    appendCurve(vertices)
                }

                for index in 0..<12 {
                    let longitude = Double(index) * .pi / 12
                    var vertices: [SIMD3<Double>] = []
                    for step in 0...128 {
                        let fraction = Double(step) / 128
                        let latitude: Double
                        let meridian: Double
                        if fraction <= 0.5 {
                            latitude = -Double.pi / 2 + fraction * 2 * .pi
                            meridian = longitude
                        } else {
                            latitude = 3 * Double.pi / 2 - fraction * 2 * .pi
                            meridian = longitude + .pi
                        }
                        let vertex = vertex(latitude: latitude, longitude: meridian)
                        let projected = project(vertex)
                        if step == 0 { mesh.move(to: projected) } else { mesh.addLine(to: projected) }
                        vertices.append(vertex)
                    }
                    mesh.closeSubpath()
                    appendCurve(vertices)
                }

                var glow = context
                glow.addFilter(.blur(radius: 2.5))
                glow.stroke(mesh, with: .color(lineColor.opacity(0.22)), lineWidth: 2.2)
                context.stroke(mesh, with: .color(lineColor.opacity(0.17)), lineWidth: 0.75)
                glow.stroke(frontLines, with: .color(lineColor.opacity(0.5)), lineWidth: 2.2)
                context.stroke(frontLines, with: .color(lineColor.opacity(0.88)), lineWidth: 0.8)
            }
        }
        .drawingGroup()
    }
}

private struct SettingsView: View {
    @ObservedObject var model: JARVISModel
    @Binding var showingSettings: Bool
    @Binding var settingsRotation: Double
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            Form {
                Section("Private connection") {
                    TextField("https://your-device.your-tailnet.ts.net", text: $model.serverAddress)
                        .textInputAutocapitalization(.never)
                        .keyboardType(.URL)
                        .autocorrectionDisabled()
                    Button {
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
                    } label: {
                        HStack(spacing: 7) {
                            if model.isBusy || model.voiceSetupInProgress {
                                ProgressView().controlSize(.small)
                            }
                            Text(model.voiceSetupInProgress ? "Preparing on this iPhone…" :
                                (model.isBusy ? "Connecting…" :
                                    (model.isConnected ? "Connected to JARVIS" : "Connect")))
                        }
                    }
                    .disabled(model.isBusy || model.voiceSetupInProgress)
                    .buttonStyle(.borderedProminent)
                    .jarvisPressFeedback()
                    .animation(.smooth(duration: 0.2), value: model.isBusy)
                    .animation(.smooth(duration: 0.2), value: model.voiceSetupInProgress)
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
                    Button {
                        Task { await model.prepareVoiceModels() }
                    } label: {
                        HStack(spacing: 7) {
                            if model.voiceSetupInProgress { ProgressView().controlSize(.small) }
                            Text(model.voiceSetupInProgress ? "Preparing on this iPhone…" : "Prepare voice models on this iPhone")
                        }
                    }
                    .disabled(!model.isConnected || model.voiceSetupInProgress)
                    .jarvisPressFeedback()
                    .animation(.smooth(duration: 0.2), value: model.voiceSetupInProgress)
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
                        Button {
                            Task { await model.sendDraft() }
                        } label: {
                            HStack(spacing: 5) {
                                if model.isBusy { ProgressView().controlSize(.small) }
                                Text(model.isBusy ? "Working…" : "Send")
                            }
                        }
                            .disabled(model.draftMessage.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty || model.isBusy)
                            .jarvisPressFeedback()
                    }
                }
            }
            .scrollContentBackground(.hidden)
            .background(Color.black)
            .navigationTitle("JARVIS Settings")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    Button {
                        withAnimation(.smooth(duration: 0.34)) { settingsRotation = 0 }
                        Task { @MainActor in
                            try? await Task.sleep(for: .milliseconds(110))
                            showingSettings = false
                        }
                    } label: {
                        SettingsGearIcon()
                            .rotationEffect(.degrees(settingsRotation))
                            .animation(.smooth(duration: 0.34), value: settingsRotation)
                    }
                    .buttonStyle(.plain)
                    .jarvisPressFeedback()
                    .accessibilityLabel("Close Settings")
                }
                ToolbarItem(placement: .topBarTrailing) {
                    Button("Done") { dismiss() }.jarvisPressFeedback()
                }
            }
        }
        .preferredColorScheme(.dark)
        .animation(.smooth(duration: 0.2), value: model.messages.count)
        .animation(.smooth(duration: 0.2), value: model.settingsStatus)
        .animation(.smooth(duration: 0.2), value: model.whisperReady)
        .animation(.smooth(duration: 0.2), value: model.piperReady)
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
private struct SettingsGearIcon: View {
    var body: some View {
        Image("SettingsCog6Tooth")
            .renderingMode(.template)
            .resizable()
            .aspectRatio(contentMode: .fit)
            .foregroundStyle(.white.opacity(0.8))
            .frame(width: 17, height: 17)
            .accessibilityHidden(true)
    }
}
