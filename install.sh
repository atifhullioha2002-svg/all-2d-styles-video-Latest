#!/bin/bash
# One-time setup in a new chat: packages, map data, voice model, fonts.
set -e
cd "$(dirname "$0")"
pip install --break-system-packages -q pycairo numpy kokoro-onnx soundfile fonttools 2>&1 | grep -v WARN || true
mkdir -p data models
[ -s data/countries-50m.json ] || { (cd /tmp && npm pack world-atlas@2 --silent >/dev/null && tar xzf world-atlas-2.0.2.tgz) && cp /tmp/package/countries-*.json data/; }
for f in kokoro-v1.0.onnx voices-v1.0.bin; do [ -s models/$f ] || curl -sL -o models/$f https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f; done
python3 tools/fetch_fonts.py ~/.fonts
for f in "Lora" "Inter" "Archivo Black" "Poppins"; do fc-list | grep -qi "$f" || echo "WARNING: $f font missing"; done
python3 studio.py scenes
