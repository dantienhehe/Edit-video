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
# Tách người (chữ sau người) + dò mặt (đồ hoạ né mặt, zoom neo vào mặt) cho vagent.reel
[ -f u2net_human_seg.onnx ] || curl -L -o u2net_human_seg.onnx https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2net_human_seg.onnx
# bám tay cho `follow: hand` (MediaPipe HandLandmarker, Apache-2.0; bản sao trên GitHub vì storage.googleapis.com hay bị chặn)
[ -f hand_landmarker.task ] || curl -L -o hand_landmarker.task https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task || true
[ -s hand_landmarker.task ] && [ $(stat -c%s hand_landmarker.task 2>/dev/null || stat -f%z hand_landmarker.task) -gt 1000000 ] || curl -L -o hand_landmarker.task https://media.githubusercontent.com/media/torinmb/mediapipe-touchdesigner/main/src/mediapipe/models/hand_landmark_detection/hand_landmarker.task
python3 -c "import mediapipe" 2>/dev/null || pip install -q --break-system-packages mediapipe 2>/dev/null || pip install -q mediapipe
[ -f face_yunet.onnx ] || curl -L -o face_yunet.onnx https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx
echo "Models ready in $(pwd)"
