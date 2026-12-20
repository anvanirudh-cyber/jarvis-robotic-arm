#!/bin/sh
set -eu

APP_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
MODEL_DIR="$APP_DIR/models/piper"
BASE_URL="https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/alan/medium"
MODEL="$MODEL_DIR/en_GB-alan-medium.onnx"
CONFIG="$MODEL.json"

mkdir -p "$MODEL_DIR"
temporary_model=$(mktemp "$MODEL_DIR/.en_GB-alan-medium.onnx.XXXXXX")
temporary_config=$(mktemp "$MODEL_DIR/.en_GB-alan-medium.onnx.json.XXXXXX")
cleanup() {
    rm -f "$temporary_model" "$temporary_config"
    rmdir "$MODEL_DIR" 2>/dev/null || true
}
trap cleanup EXIT HUP INT TERM

if [ ! -s "$MODEL" ]; then
    curl --fail --location --silent --show-error --retry 2 \
        --connect-timeout 15 --max-time 180 \
        --output "$temporary_model" "$BASE_URL/en_GB-alan-medium.onnx"
    [ -s "$temporary_model" ] || { echo "Downloaded Piper model is empty." >&2; exit 1; }
fi

if [ ! -s "$CONFIG" ]; then
    curl --fail --location --silent --show-error --retry 2 \
        --connect-timeout 15 --max-time 60 \
        --output "$temporary_config" "$BASE_URL/en_GB-alan-medium.onnx.json"
    [ -s "$temporary_config" ] || { echo "Downloaded Piper config is empty." >&2; exit 1; }
fi

if [ -s "$temporary_model" ]; then mv -f "$temporary_model" "$MODEL"; fi
if [ -s "$temporary_config" ]; then mv -f "$temporary_config" "$CONFIG"; fi
