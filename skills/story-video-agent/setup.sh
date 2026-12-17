#!/bin/bash
# One-time setup for the Story Video Agent (cloud workspace)
set -e
pip install --break-system-packages -q skia-python sherpa-onnx soundfile scipy numpy opencv-python-headless
mkdir -p ~/vid/fonts ~/vid/project ~/models
cd ~/vid/fonts && G=https://raw.githubusercontent.com/google/fonts/main
for f in ofl/caveatbrush/CaveatBrush-Regular.ttf ofl/kalam/Kalam-Bold.ttf apache/permanentmarker/PermanentMarker-Regular.ttf ofl/patrickhand/PatrickHand-Regular.ttf ofl/bangers/Bangers-Regular.ttf; do [ -f "$(basename $f)" ] || curl -sSL -O $G/$f; done
cd ~/models && M=sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8
[ -d $M ] || { curl -sSL -O https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/$M.tar.bz2 && tar xjf $M.tar.bz2 && rm $M.tar.bz2; }
echo "setup done"
