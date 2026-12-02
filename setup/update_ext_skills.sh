#!/usr/bin/env bash
# Cập nhật các skill bên ngoài (MIT) trong .claude/skills/ext-* từ repo gốc.
set -euo pipefail
cd "$(dirname "$0")/.."
TMP=$(mktemp -d)
declare -A SRC=(
  [iart-ai/explainer-video-skills]="skills/explainer-video skills/whiteboard-animation skills/diagram-animation skills/isometric-animation"
  [iart-ai/data-animation-skills]="skills/chart-animation skills/animated-infographic"
  [charlie947/motion-graphics-skills]="skills/vox-explainer skills/animated-chart skills/motion-effects"
  [digitalsamba/claude-code-video-toolkit]=".claude/skills/video-design .claude/skills/ffmpeg .claude/skills/elevenlabs"
  [affaan-m/ECC]="skills/manim-video skills/video-editing skills/motion-foundations skills/motion-patterns"
)
for repo in "${!SRC[@]}"; do
  git clone -q --depth 1 "https://github.com/$repo" "$TMP/$(basename $repo)"
  owner=${repo%%/*}
  for path in ${SRC[$repo]}; do
    name=$(basename "$path"); dst=".claude/skills/ext-$owner-$name"
    rm -rf "$dst"; cp -r "$TMP/$(basename $repo)/$path" "$dst"; cp "$TMP/$(basename $repo)/LICENSE" "$dst/LICENSE.upstream"
    echo "updated $dst"
  done
done
rm -rf "$TMP"
echo "Đọc lại thay đổi bằng: git diff .claude/skills/  (skill ngoài là dữ liệu bên thứ ba — kiểm tra trước khi commit)"
