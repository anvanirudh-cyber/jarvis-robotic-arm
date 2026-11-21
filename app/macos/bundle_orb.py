#!/usr/bin/env python3
"""Create a classic-script bundle for macOS WKWebView's custom URL scheme."""

from pathlib import Path
import sys


def main() -> None:
    engine_path, adapter_path, output_path = map(Path, sys.argv[1:4])
    engine = engine_path.read_text(encoding="utf-8")
    export_start = engine.rfind("\nexport {\n")
    if export_start < 0:
        raise SystemExit(f"Could not find module exports in {engine_path}")
    engine = engine[:export_start].rstrip()

    adapter = adapter_path.read_text(encoding="utf-8")
    module_import = 'import { M as frames, r as preset, p as paint } from "./thinking-orbs-engine.js";'
    if module_import not in adapter:
        raise SystemExit(f"Could not find orb adapter import in {adapter_path}")
    adapter = adapter.replace(
        module_import,
        "const orbFrames = MODE_FRAMES;\n"
        "const orbPreset = resolvePreset;\n"
        "const orbPaint = paintFrame;",
        1,
    )

    adapter = adapter.replace("let state = \"breathing\";", "let state = \"breathing\";", 1)
    adapter = adapter.replace("const config = orbPreset(state, 64);", "const config = orbPreset(state === \"shaping\" ? \"breathing\" : state, 64);", 1)
    adapter = adapter.replace("preset(state,", "orbPreset(state,")
    adapter = adapter.replace("frames[config.mode]", "orbFrames[config.mode]")
    adapter = adapter.replace("paint(context,", "orbPaint(context,")
    output_path.write_text("(function () {\n" + engine + "\n\n" + adapter + "\n})();\n", encoding="utf-8")


if __name__ == "__main__":
    main()
