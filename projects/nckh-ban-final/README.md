# MNS-005 · Sinh viên NCKH gửi bản final cho cô hướng dẫn be like 💀

Phiếu studio: `nowmxfw5hldtxv81k` · Thương hiệu: UniGroup / UniWrite · 9:16 · 47,5 s · 30 fps · v1 (2026-12-09)
Dựng bằng HyperFrames (một composition HTML/GSAP) + `mix.py` (nhạc tự sinh FluidSynth + SFX thư viện). Không có lời dẫn.

| Cảnh | Thời gian | Nội dung |
|---|---|---|
| s1 | 0:00–0:08 | Hook "Gửi bản final cho cô hướng dẫn be like 💀" + chat cô hướng dẫn, 3 tin cuối dồn nhanh kèm punch zoom |
| tc1 | 0:08–0:09.6 | "3 ngày sau…" (chữ cong arc) |
| s2 | 0:09.6–0:14 | v2_suachuan → "dạ em đổi font ạ 🥲" → dừng hình, tem "ĐỔI FONT", tiếng kèn trombone meme |
| tc2 | 0:14–0:15.7 | "2:07 sáng, bản thứ 7" (đánh máy) |
| s3 | 0:15.7–0:22.9 | Nền tối, khoanh tay chữ "v7", "cô ngủ chưa ạ" / "đang ngủ thì em nhắn nè 🙂", tối dần → "Đã xem" |
| s3b | 0:22.9–0:26.1 | Thư mục 7 bản "final" + tem "7 bản final 💀" (thêm cho hài) |
| tc3 | 0:26.1–0:27.9 | "Giá mà gửi bản nháp sớm hơn…" (anticipate), đổi nhạc tươi |
| s4 | 0:27.9–0:35.2 | Chat "Uni / UniWrite": gõ tin, bấm gửi (ripple), 2 tin trả lời, mascot ló góc |
| s5 | 0:35.2–0:39.4 | Thẻ checklist "Bản nháp xấu? Cứ gửi UniWrite" |
| s6 | 0:39.4–0:42.8 | Thẻ uy tín: >500 mentees, 40+ mentors, 4.7/5, >350 đề tài (số liệu brand kit) |
| s7 | 0:42.8–0:47.5 | CTA "Ngại gì bản nháp xấu" · nút "Inbox Uni" · "UniWrite: mentor NCKH, khoá luận" · hotline |

## Sửa
1. Repo `dantienhehe/Edit-video`, thư mục `projects/nckh-ban-final/` (hoặc giải nén `source/hf-project.tar.gz`, chép lại font Montserrat từ `brands/unigroup/fonts` vào `hf/assets/fonts`, sinh lại nhạc: `python3 -m vagent.music bed curious 16 ...`, `calm 10`, `upbeat 22`).
2. Sửa chữ/thời gian trong `hf/index.html` (mỗi tin nhắn có `data-at` = giây xuất hiện).
3. `node .claude/skills/ext-heygen-com-hyperframes/scripts/plugin-cli.mjs --cli-version 0.10.15 render --fps 30 -o out/video_silent.mp4` (trong `hf/`) → `python3 projects/nckh-ban-final/mix.py`.
4. Bàn dựng: `projects/wrap-MNS-005/reel.yaml`.
