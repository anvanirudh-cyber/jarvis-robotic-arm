#!/bin/zsh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
XCODE_DEV="/Applications/Xcode.app/Contents/Developer"
SWIFT="$XCODE_DEV/Toolchains/XcodeDefault.xctoolchain/usr/bin/swift"
ICON="$ROOT/ios/JARVIS/Assets.xcassets/AppIcon.appiconset/AppIcon.png"

"$SWIFT" "$ROOT/macos/RenderIcon.swift" "$ICON"
for name in apple-touch-icon.png jarvis-icon-180.png jarvis-icon.svg.png; do
  sips -z 180 180 "$ICON" --out "$ROOT/src/static/$name" >/dev/null
done
print "Updated the iPhone and web app icons."
