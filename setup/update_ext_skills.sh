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
  [kajisho5/ffmpeg-skill]="skills/ffmpeg-skill"
  [kurbaitaev/ghost-editor]=".:ghost-editor"
  [agricidaniel/claude-shorts]=".:claude-shorts"
  [Barty-Bart/motion-graphics]="skills/motion-broll skills/sound-effects"
  [cloudai-x/threejs-skills]="skills/threejs-fundamentals skills/threejs-animation skills/threejs-react-three-fiber skills/threejs-materials"
  [anthropics/skills]="skills/canvas-design"
  [nextlevelbuilder/ui-ux-pro-max-skill]=".claude/skills/ui-ux-pro-max .claude/skills/banner-design"
  [heygen-com/hyperframes]="skills/hyperframes skills/hyperframes-cli skills/reverse-any-video skills/style-sampling"
)
EXCL=(--exclude=.git --exclude=.github --exclude=docs --exclude=node_modules --exclude='*.jpeg' --exclude='*.gif')
for repo in "${!SRC[@]}"; do
  [ -d "$TMP/$(basename $repo)" ] || git clone -q --depth 1 "https://github.com/$repo" "$TMP/$(basename $repo)"
  owner=${repo%%/*}
  for item in ${SRC[$repo]}; do
    path=${item%%:*}; name=$(basename "$path"); [[ $item == *:* ]] && name=${item#*:}
    dst=".claude/skills/ext-$owner-$name"
    rm -rf "$dst"; mkdir -p "$dst"; rsync -a "${EXCL[@]}" "$TMP/$(basename $repo)/$path/" "$dst/"; cp "$TMP/$(basename $repo)/LICENSE" "$dst/LICENSE.upstream" 2>/dev/null || cp "$dst/LICENSE.txt" "$dst/LICENSE.upstream"
    echo "updated $dst"
  done
done
rm -rf "$TMP"
echo "Đọc lại thay đổi bằng: git diff .claude/skills/  (skill ngoài là dữ liệu bên thứ ba — kiểm tra trước khi commit)"
