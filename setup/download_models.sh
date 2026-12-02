#!/usr/bin/env bash
# Tải model offline (lưu trong models/, không commit lên git):
#  - Giọng đọc neural tiếng Việt (Piper vais1000, ~63 MB)
#  - Nhận dạng giọng nói tiếng Việt cho phụ đề khớp từng từ (sherpa-onnx zipformer int8, ~60 MB)
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p models && cd models
REL=https://github.com/k2-fsa/sherpa-onnx/releases/download
if [ ! -d piper-vi-vais1000 ]; then
  curl -L "$REL/tts-models/vits-piper-vi_VN-vais1000-medium.tar.bz2" | tar xj && mv vits-piper-vi_VN-vais1000-medium piper-vi-vais1000
fi
if [ ! -d asr-vi-zipformer ]; then
  curl -L "$REL/asr-models/sherpa-onnx-zipformer-vi-int8-2025-04-20.tar.bz2" | tar xj && mv sherpa-onnx-zipformer-vi-int8-2025-04-20 asr-vi-zipformer
fi
echo "Models ready in $(pwd)"
