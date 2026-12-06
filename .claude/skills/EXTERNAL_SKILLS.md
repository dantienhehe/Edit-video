# Skill bên ngoài (vendored)

Các skill dưới đây được sao chép nguyên vẹn từ repo mã nguồn mở (giấy phép MIT). Thư mục có tiền tố `ext-`. Cập nhật bằng `bash setup/update_ext_skills.sh`.
Khi skill ngoài mâu thuẫn với `CLAUDE.md` hoặc brand kit (màu, font, logo), **CLAUDE.md và brand kit thắng**.

| Thư mục | Nguồn | Giấy phép |
|---|---|---|
| ext-charlie947-motion-effects | https://github.com/charlie947/motion-graphics-skills | MIT |
| ext-iart-ai-explainer-video | https://github.com/iart-ai/explainer-video-skills | MIT |
| ext-affaan-m-motion-foundations | https://github.com/affaan-m/ECC | MIT |
| ext-affaan-m-video-editing | https://github.com/affaan-m/ECC | MIT |
| ext-iart-ai-animated-infographic | https://github.com/iart-ai/data-animation-skills | MIT |
| ext-digitalsamba-video-design | https://github.com/digitalsamba/claude-code-video-toolkit | MIT |
| ext-digitalsamba-ffmpeg | https://github.com/digitalsamba/claude-code-video-toolkit | MIT |
| ext-affaan-m-manim-video | https://github.com/affaan-m/ECC | MIT |
| ext-iart-ai-isometric-animation | https://github.com/iart-ai/explainer-video-skills | MIT |
| ext-iart-ai-diagram-animation | https://github.com/iart-ai/explainer-video-skills | MIT |
| ext-digitalsamba-elevenlabs | https://github.com/digitalsamba/claude-code-video-toolkit | MIT |
| ext-affaan-m-motion-patterns | https://github.com/affaan-m/ECC | MIT |
| ext-iart-ai-whiteboard-animation | https://github.com/iart-ai/explainer-video-skills | MIT |
| ext-iart-ai-chart-animation | https://github.com/iart-ai/data-animation-skills | MIT |
| ext-charlie947-animated-chart | https://github.com/charlie947/motion-graphics-skills | MIT |
| ext-charlie947-vox-explainer | https://github.com/charlie947/motion-graphics-skills | MIT |

| ext-kajisho5-ffmpeg-skill | https://github.com/kajisho5/ffmpeg-skill | MIT |
| ext-kurbaitaev-ghost-editor | https://github.com/kurbaitaev/ghost-editor | MIT (SFX CC0, nhạc Mixkit, model MediaPipe Apache) |
| ext-agricidaniel-claude-shorts | https://github.com/agricidaniel/claude-shorts | MIT |
| ext-Barty-Bart-motion-broll | https://github.com/Barty-Bart/motion-graphics | MIT |
| ext-Barty-Bart-sound-effects | https://github.com/Barty-Bart/motion-graphics | MIT (SFX CC0) |
| ext-cloudai-x-threejs-fundamentals / -animation / -react-three-fiber / -materials | https://github.com/cloudai-x/threejs-skills | MIT |
| ext-heygen-com-hyperframes / -hyperframes-cli / -reverse-any-video / -style-sampling | https://github.com/heygen-com/hyperframes | Apache-2.0 |
| ext-anthropics-canvas-design | https://github.com/anthropics/skills | Apache-2.0 |
| ext-nextlevelbuilder-ui-ux-pro-max / -banner-design | https://github.com/nextlevelbuilder/ui-ux-pro-max-skill | MIT |

## Dùng khi nào (đợt 03/12/2026)
- **ghost-editor**: talking-head quay điện thoại → reel dọc (chọn take tốt, cắt nghỉ, phụ đề né mặt). Dùng cùng `vagent.footage auto`.
- **claude-shorts**: cắt video dài (livestream, bài giảng) thành nhiều short có chấm điểm.
- **motion-broll + sound-effects**: đồ hoạ động theo lời người nói; lượt SFX khớp nhịp.
- **HyperFrames**: renderer HTML→video (Apache-2.0, `npx hyperframes`, đã render thử trên cloud). Dùng cho style-sampling và reverse-any-video. Mặc định KHÔNG gửi usage note/telemetry: `DO_NOT_TRACK=1`, bỏ bước `hyperframes events`.
- **threejs-***: cảnh 3D trong Remotion (`@remotion/three`).
- **canvas-design / banner-design**: thumbnail YouTube, poster, banner quảng cáo.
- **ui-ux-pro-max**: sửa trang Studio, giao diện mô phỏng trong video.
- Màu, font, logo luôn theo brand kit; bỏ qua bảng màu/font gợi ý của skill.

Tham khảo thêm (không vendor): `remotion-dev/skills` (đã cài qua plugin Remotion) · `calesthio/openmontage` (AGPL — chỉ đọc tham khảo, không copy code vào dự án thương mại) · `heygen-com/hyperframes` · `Vincentwei1021/video-shotcraft` (plugin video-shotcraft) · `iart-ai/motion-skills` (danh mục 50+ skill).

## Skill giáo dục (tiền tố `edu-`, giấy phép CC BY-SA 4.0 — khác MIT)

12 skill sao chép từ [Education Agent Skills Library](https://github.com/GarethManning/education-agent-skills) (Gareth Manning, commit 17b648e),
chỉ đổi `name` thành `edu-<tên>` và thêm dòng ghi nguồn. **CC BY-SA 4.0**: phải ghi nguồn; mọi bản sửa/phỏng theo các file này giữ cùng giấy phép
(không áp lên phần còn lại của repo). Cách áp dụng cho video: `docs/EDU_VIDEO.md`. Cập nhật: clone repo gốc, chép lại `skills/<domain>/<tên>/SKILL.md`.

dual-coding-designer · cognitive-load-analyser · worked-example-fading-designer · retrieval-practice-generator · elaborative-interrogation-generator ·
erroneous-example-designer · hinge-question-designer · lesson-opening-designer · think-aloud-script-generator · vocabulary-tiering-tool ·
cpa-sequence-designer · ai-hallucination-fact-check-protocol
