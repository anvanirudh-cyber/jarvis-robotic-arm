#!/bin/zsh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APP="$ROOT/macos/build/JARVIS.app"
CONTENTS="$APP/Contents"

zsh "$ROOT/macos/render_icon.sh"
mkdir -p "$CONTENTS/MacOS" "$CONTENTS/Resources"
cp "$ROOT/macos/Info.plist" "$CONTENTS/Info.plist"
cp "$ROOT/macos/native-orb.html" "$ROOT/src/static/THINKING_ORBS_LICENSE.txt" \
  "$CONTENTS/Resources/"
python3 "$ROOT/macos/bundle_orb.py" \
  "$ROOT/src/static/thinking-orbs-engine.js" \
  "$ROOT/src/static/thinking-orb.js" \
  "$CONTENTS/Resources/thinking-orb.bundle.js"
cp "$ROOT/ios/JARVIS/Assets.xcassets/AppIcon.appiconset/AppIcon.png" \
  "$CONTENTS/Resources/AppIcon.png"

ICONSET="$CONTENTS/Resources/AppIcon.iconset"
mkdir -p "$ICONSET"
for entry in "16 icon_16x16.png" "32 icon_16x16@2x.png" \
  "32 icon_32x32.png" "64 icon_32x32@2x.png" \
  "128 icon_128x128.png" "256 icon_128x128@2x.png" \
  "256 icon_256x256.png" "512 icon_256x256@2x.png" \
  "512 icon_512x512.png" "1024 icon_512x512@2x.png"; do
  size="${entry%% *}"
  name="${entry#* }"
  sips -z "$size" "$size" "$CONTENTS/Resources/AppIcon.png" \
    --out "$ICONSET/$name" >/dev/null
done
iconutil -c icns "$ICONSET" -o "$CONTENTS/Resources/AppIcon.icns"
rm -R "$ICONSET"

XCODE_DEV="/Applications/Xcode.app/Contents/Developer"
"$XCODE_DEV/Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc" \
  -sdk "$XCODE_DEV/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk" \
  -parse-as-library -O -framework SwiftUI -framework WebKit -framework Security \
  "$ROOT/macos/JARVISMac.swift" -o "$CONTENTS/MacOS/JARVISMac"
codesign --force --deep --sign - "$APP" >/dev/null
if [[ "${1:-}" == "--install" ]]; then
  ditto "$APP" "/Applications/JARVIS.app"
  rm -R "$APP"
  print "Built and installed /Applications/JARVIS.app"
else
  print "Built $APP. Use --install to copy it to Applications."
fi
