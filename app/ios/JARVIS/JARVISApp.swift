import SwiftUI

@main
struct JARVISApp: App {
    @StateObject private var model = JARVISModel()
    @Environment(\.scenePhase) private var scenePhase

    var body: some Scene {
        WindowGroup {
            ContentView(model: model)
                .preferredColorScheme(.dark)
                .task {
                    await model.restoreCachedPiperIfPresent()
                    await model.autoConnectIfSaved()
                    await model.startWakeWordListeningIfReady()
                }
                .onChange(of: scenePhase) { _, phase in
                    if phase == .active {
                        Task { await model.startWakeWordListeningIfReady() }
                    } else {
                        model.pauseWakeWordListening()
                    }
                }
        }
    }
}
