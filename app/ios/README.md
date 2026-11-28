# JARVIS for iPhone (native)

This is a native iPhone app; it does not load the web interface. Speech recognition (WhisperKit `base.en`) and spoken replies (Piper Alan medium) run on the iPhone. The visual orb reuses the project's bundled official thinking-orbs renderer inside an offline, non-interactive WebKit view. The API authenticates requests using the signed-in Tailscale identity forwarded by Tailscale Serve, so there is no API key to enter or save on the iPhone.

## Run it on the iPhone

1. Open `ios/JARVIS.xcodeproj` in Xcode.
2. Optional: create the ignored `ios/LocalSigning.xcconfig` from the existing template and set your `DEVELOPMENT_TEAM` and `PRODUCT_BUNDLE_IDENTIFIER` for automatic signing. Keep automatic signing enabled.
3. In the JARVIS target’s **Signing & Capabilities**, select your Apple account’s Personal Team.
4. Connect and unlock the iPhone, choose it as Xcode’s run destination, then press **Run**.
5. On first launch, open JARVIS Settings. Enter the HTTPS Tailscale address that serves the existing JARVIS API, then tap **Connect**. The app validates the Tailscale identity against `/auth-check` and automatically downloads and loads Piper Alan.
6. Whisper starts loading on first launch. Keep the app open while the models download and initialize the first time. On later launches, the app reconnects, loads the cached on-device models, and waits for “Hey JARVIS.” Allow microphone and Speech Recognition access when prompted. Wake-word recognition is forced to stay on the iPhone and is only active while the app is open in the foreground. After the orb changes to listening, speak your request; recording ends after one second of silence. The orb uses the breathing state while idle or thinking and the listening state while listening or speaking. After it detects speech, it stops recording after one second of silence; you can also tap the orb to finish sooner.

Keep Tailscale connected on both devices. Use the HTTPS Tailscale Serve address for the API; the native client intentionally rejects plain HTTP URLs. The API accepts only the Tailscale account configured by the Mac app. Piper voice files are fetched from the existing `/piper-models/` API route and retained in the app’s private storage. WhisperKit downloads its English model directly to the app’s private storage.

The screen is landscape-only, with a black background, a monochrome app icon, and the orb as the main control. Text conversation is available under Settings.

## License note

The vendored Piper integration includes a GPL-3.0 `LICENSE` file, while the upstream Piper-ObjC README labels the project GPL-2.0. I preserved the upstream license file and README; that discrepancy should be resolved before distributing the app. Keep this as a private personal build for now.
