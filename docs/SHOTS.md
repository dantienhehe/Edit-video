# Ngôn ngữ điện ảnh → preset của công cụ

Dùng khi phân tích video mẫu (`vagent.stylepack`, skill `style-learn`) và khi viết storyboard: gọi đúng tên cú máy,
rồi chọn preset gần nhất. Không có preset tương đương → ghi `needs:` (khối HyperFrames hoặc composition mới).

## Cỡ cảnh (shot size) — đo theo chiều cao khuôn mặt / khung
| Tên | Mặt chiếm | Dùng để | Trong công cụ |
|---|---|---|---|
| Cận mặt (ECU/CU) | > 38% | cảm xúc, nhấn câu chốt | reel: `punch` (zoom 1.25–1.4) · Remotion: `camera: punch` |
| Cận (CU) | 20–38% | nói chuyện thân mật, hook | reel: khung gốc quay dọc + `punch` nhẹ |
| Trung cận (MCU) | 11–20% | talking-head chuẩn | reel mặc định (zoom 1.0–1.1) |
| Trung (MS) | 5–11% | có tay + đạo cụ, chừa chỗ đồ hoạ | reel: zoom 1.0, đồ hoạ `side`/`image` chia đôi |
| Toàn (WS) | < 5% | bối cảnh, mở cảnh | B-roll / ảnh `image` + `motion: zoom_out` |
| Không người | — | đồ hoạ, sản phẩm, màn hình | Remotion / Manim / HyperFrames / `type: image` |

## Chuyển động máy (camera move)
| Tên | Cảm giác | Preset |
|---|---|---|
| Đẩy vào (push in / dolly in) | tập trung, căng dần | `camera: push_in` · reel `zoom` tăng dần |
| Kéo ra (pull out) | mở bối cảnh, kết | `camera: pull_out` |
| Lia trái/phải (pan) | dẫn mắt ngang, liệt kê | `camera: pan_left/pan_right` · ảnh `motion: pan_left` |
| Tilt lên/xuống | phát hiện, tầm vóc | `camera: tilt_up` |
| Rung tay (handheld) | đời thường, thật, gấp | `camera: handheld` |
| Punch / snap zoom | nhấn mạnh từ khoá, nhịp | `camera: punch` · reel beat `do: punch` |
| Trôi nhẹ (drift / Ken Burns) | giữ hình tĩnh không chết | `camera: drift` · ảnh `motion: zoom_in` |
| Whip pan | chuyển ý nhanh | `transition: whip` · HyperFrames `whip-pan-cut` |

## Góc máy
| Tên | Ý nghĩa | Ghi chú dựng |
|---|---|---|
| Ngang mắt (eye level) | trung tính, tin cậy | mặc định talking-head |
| Thấp nhìn lên (low angle) | uy quyền, tự tin | không đổi được sau khi quay → nhắc khi brief quay |
| Cao nhìn xuống (high angle) | nhỏ bé, tổng quan | B-roll bàn học, flat-lay |
| Qua vai (OTS) | đối thoại, xem màn hình | quay màn hình + PiP (`vagent.footage pip`) |
| Chính diện đối xứng | mạnh, kiểu tài liệu | chữ `behind` đặt giữa |

## Chuyển cảnh
| Tên | Khi nào | Preset |
|---|---|---|
| Cắt thẳng (hard cut) | mặc định, nhịp nhanh | (không cần) |
| Jump cut cùng khung | bỏ đoạn thừa trong talking-head | reel tự cắt + `punch` xen kẽ để che |
| Cắt theo nhịp nhạc | video năng lượng, liệt kê | style ghi `cut_on_beat: true` → khi dựng, đặt điểm cắt/`punch`/đồ hoạ vào nhịp trống của nhạc nền (±80 ms; lấy nhịp bằng librosa hoặc skill sound-effects) |
| Mờ dần / qua đen | đổi chương, kết | `transition: fade` |
| Loé trắng (flash) | bất ngờ, số liệu sốc | `transition: flash` · reel `do: flash` |
| Wipe màu brand | đổi phần, thương hiệu | `transition: wipe` |
| Match cut / zoom chuyển | nối 2 hình cùng hình dạng | `transition: zoom` · HyperFrames `zoom-through` |
| Glitch | công nghệ, "lỗi" | `transition: glitch` |

## Ánh sáng & màu → look
| Quan sát | Preset |
|---|---|
| Tông ấm, tương phản thấp, mềm | `look: [grain]`, `theme.bgStyle: paper` |
| Tông tối, tương phản mạnh, điện ảnh | `look: [film, letterbox, vignette]` |
| Sáng, bão hoà cao, mạng xã hội | không look; màu nhấn brand `neon_pink` / `yellow` |
| Loé sáng chuyển đoạn | `look: [light_leak]` · reel `do: leak` |

## Chữ trên hình → typo
pop · typewriter · rise · slam · blur · stagger · scramble · bounce · arc · anticipate (Remotion) ·
reel `anim:` pop · bounce · slam · arc_l · arc_r · slide_* · drop · zoom_in · burst · `follow: hand`.

## Nhịp (pacing) tham khảo
| Loại | Cú máy TB | Cắt/phút |
|---|---|---|
| TikTok/Reels năng lượng cao | 1–2,5 s | 25–50 |
| Talking-head marketing (kiểu anh Kiên) | 4–8 s + đồ hoạ mỗi 3–4 s | 8–15 |
| Explainer kiểu Vox | 3–6 s | 10–20 |
| Phim tài liệu dài | 6–12 s | 5–10 |
