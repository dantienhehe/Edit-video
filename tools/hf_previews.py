"""Render bản xem trước (theo brand UniGroup) cho các hiệu ứng HyperFrames tuyển chọn → studio/media/hf/<tên>.mp4 + .jpg.

Chạy:  python3 tools/hf_previews.py /tmp/hf/p1 [tên ...]
  /tmp/hf/p1 = dự án HyperFrames đã `init` + `add` các mục trong CURATED (xem docs/HYPERFRAMES.md).
Mỗi mục: chép file hiệu ứng → *_brand.html với mọi mã màu đổi về bảng màu brand (theo sắc độ), host 1080x1920 nền trắng,
font Montserrat, biến tuỳ chỉnh điền nội dung tiếng Việt, rồi `hyperframes render --quality draft`, thu nhỏ 360x640.
"""
from __future__ import annotations

import colorsys
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ["node", str(ROOT / ".claude/skills/ext-heygen-com-hyperframes/scripts/plugin-cli.mjs"), "--cli-version", "0.10.15"]
OUT = ROOT / "studio/media/hf"
FIRE, PINK, YEL, BLUE, DARK = "#B7192F", "#F60354", "#FF9101", "#316DD3", "#1D0408"

# tên → (nhóm tiếng Việt, tên tiếng Việt, mô tả ngắn, biến, khe nội dung, thời lượng)
SLOT_CARD = ('<div style="width:100%;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;'
             'background:{bg};color:{fg};font-family:Montserrat;text-align:center;padding:40px"><div style="font-size:27px;'
             'font-weight:700;opacity:.8">{k}</div><div style="font-size:60px;font-weight:900;line-height:1.05;margin-top:10px">{t}</div></div>')
A = SLOT_CARD.format(bg=FIRE, fg="#fff", k="Phần 1", t="Vì sao<br>học ACCA?")
B = SLOT_CARD.format(bg="#FFEFDA", fg=FIRE, k="Phần 2", t="Lộ trình<br>4 bước")
CURATED = {
    # chuyển cảnh
    "torn-paper-rip": ("Chuyển cảnh", "Xé giấy", "Một đường xé giấy chạy ngang, lật sang cảnh mới.", {"tone": "white"}, {"torn-paper-rip-from": A, "torn-paper-rip-to": B}, 2.6),
    "ink-bleed-reveal": ("Chuyển cảnh", "Mực loang", "Vệt mực loang ra rồi hiện nội dung.", {"accent": "red"}, {"ink-bleed-reveal-mark": B}, 3.5),
    "paper-collage-reveal": ("Chuyển cảnh", "Ghép giấy", "Các mảnh giấy bay ra để lộ cảnh mới.", {"tone": "red"}, {"paper-collage-reveal-content": B}, 2.8),
    "hw-scribble-transition": ("Chuyển cảnh", "Nét vẽ tay quét", "Nét bút vẽ tay quét kín khung rồi mở cảnh sau.", {}, {}, 2.2),
    "curtain-reveal": ("Chuyển cảnh", "Kéo rèm", "Rèm sân khấu kéo ra, đèn rọi vào nội dung.", {"tone": "burgundy"}, {"curtain-reveal-stage": B}, 2.6),
    "split-flap-board": ("Chuyển cảnh", "Bảng lật sân bay", "Chữ lật từng ô như bảng giờ bay.", {"boardText": "ACCA 2027", "cellCount": 10}, {}, 3.5),
    "whiteboard-ink": ("Chuyển cảnh", "Vẽ bảng trắng", "Bút vẽ hình ý tưởng trên bảng trắng.", {"sketch": "bulb", "caption": "Ý tưởng nghiên cứu", "accent": "red"}, {}, 5),
    # chữ
    "marker-highlight": ("Chữ & phụ đề", "Bút dạ quang", "Tô dạ quang vào từ khoá trong câu.", {"text": "Research gap là chìa khoá", "emphasis_word": "chìa", "accent": "red"}, {}, 3.5),
    "vox-annotate": ("Chữ & phụ đề", "Ghi chú kiểu Vox", "Khoanh từ khoá + ghi chú tay bên cạnh.", {"text": "Học ACCA từ năm hai", "keyword": "năm", "note": "càng sớm càng tốt", "accent": "red"}, {}, 4),
    "headline-slam": ("Chữ & phụ đề", "Tiêu đề đập mạnh", "Tiêu đề đập vào khung, một từ đổi màu.", {"text": "OFFER BIG4", "accent_word_index": 1, "accent": "red"}, {}, 3.5),
    "char-slam-explode": ("Chữ & phụ đề", "Chữ nổ tung", "Từng chữ cái đập vào rồi văng ra.", {"text": "ACCA", "accent": "red", "spread": "wild"}, {}, 3.5),
    # số liệu
    "count-up": ("Biểu đồ & số liệu", "Số đếm lên", "Con số chạy lên rồi dừng đúng giá trị.", {"start": 0, "end": 95, "suffix": "%", "accent": "red", "glow": True}, {}, 3),
    "conic-progress-ring": ("Biểu đồ & số liệu", "Vòng tiến độ", "Vòng tròn chạy đến phần trăm.", {"progress": 87, "label": "87%"}, {}, 3.5),
    "star-rating-fill": ("Biểu đồ & số liệu", "Sao đánh giá", "Sao lấp đầy đến điểm đánh giá.", {"rating": 4.9}, {}, 3.5),
    # giao diện / mạng xã hội
    "chat-thread": ("Giao diện & con trỏ", "Đoạn chat", "Tin nhắn hiện lần lượt như đang chat.", {"contact": "Tư vấn UniTutor", "unread": 3,
                    "messages": "recv:em năm 2 học ACCA được không ạ|sent:được em, càng sớm càng lợi|recv:bắt đầu từ môn nào ạ?|sent:inbox mình gửi lộ trình nhé|emoji:🎯📚✅", "beat": 1.2}, {}, 6),
    "typed-prompt": ("Giao diện & con trỏ", "Gõ câu lệnh", "Ô nhập gõ từng chữ như đang chat với AI.", {"text": "Tóm tắt research gap trong 3 câu", "accent": "red"}, {}, 4),
    "press-ripple": ("Giao diện & con trỏ", "Bấm nút", "Con trỏ bấm nút, gợn sóng, đổi trạng thái.", {"label": "Đăng ký tư vấn", "done_label": "Đã đăng ký", "accent": "red"}, {}, 2.6),
    "cursor-annotate": ("Giao diện & con trỏ", "Con trỏ khoanh vùng", "Con trỏ khoanh tròn vùng cần chú ý.", {"color": PINK, "shape": "circle"}, {}, 3),
    "native-notification-pop": ("Giao diện & con trỏ", "Thông báo điện thoại", "Thông báo bật xuống như iPhone.", {"title": "Bạn đã đỗ F7!", "body": "Kết quả ACCA kỳ tháng 12 đã có", "app_label": "UniTutor", "accent": "red"}, {"scene": B}, 3),
    "browser-device-stage": ("Giao diện & con trỏ", "Khung trình duyệt", "Màn hình web/điện thoại nổi lên giới thiệu trang.", {"chrome": "phone", "title": "unitutor.vn", "accent": "red"}, {"browser-device-stage-screen": B}, 4),
    # hiệu ứng / thẻ
    "marker-checklist-card": ("Khác", "Thẻ checklist bút dạ", "Thẻ tiêu đề + 3 dòng checklist viết bút dạ.", {"top": "BÍ KÍP", "mid": "ĐỖ", "circled": "ACCA", "rest": "NHANH",
                              "l1": "HỌC", "v1": "ĐỀU", "l2": "LÀM", "v2": "ĐỀ THẬT", "l3": "HỎI", "v3": "MENTOR"}, {}, 4.5),
    "testimonial-card": ("Khác", "Thẻ cảm nhận học viên", "Thẻ trích lời học viên + sao đánh giá.", {"quote": "Lớp nhỏ, mentor sửa từng bài, mình đỗ F7 ngay lần đầu.", "author": "Minh Anh", "handle": "Học viên ACCA", "rating": 5}, {}, 4),
    "cta-lockup": ("Khác", "Khối kêu gọi hành động", "Câu kêu gọi + nút bấm + dòng nhỏ.", {"action_line": "Bắt đầu lộ trình ACCA", "button_label": "Inbox tư vấn", "microcopy": "Lớp nhỏ · sửa bài 1-1", "accent": "red"}, {}, 4),
    # bổ sung (đều chạy sẵn, không cần viết hoạt ảnh)
    "whip-pan-cut": ("Chuyển cảnh", "Lia máy nhanh", "Lia máy thật nhanh, nhoè chuyển động sang cảnh sau.", {"direction": "left"}, {"before": A, "after": B}, 1.6),
    "per-word-rise": ("Chữ & phụ đề", "Chữ trồi từng từ", "Từng từ trồi lên lần lượt.", {"text": "HỌC ACCA TỪ NĂM HAI"}, {}, 3.5),
    "shutter-slam": ("Chữ & phụ đề", "Chữ chớp màn trập", "Chữ đập vào kèm nhoè màn trập máy ảnh.", {"text": "BIG4"}, {}, 3),
    "scramble-reveal": ("Chữ & phụ đề", "Chữ giải mã", "Ký tự nhảy loạn rồi ra đúng chữ.", {"text": "RESEARCH GAP", "style": "terminal"}, {}, 3),
    "kinetic-type-swap": ("Chữ & phụ đề", "Đổi từ liên tục", "Một từ trong câu đổi liên tục.", {"prefix": "Học ACCA", "options": "nhanh hơn,chắc hơn,rẻ hơn"}, {}, 4),
    "spring-pop": ("Chữ & phụ đề", "Nhãn bật lò xo", "Nhãn bật lên có quá đà kiểu lò xo.", {"text": "MỚI"}, {}, 2),
    "social-proof-card": ("Khác", "Thẻ uy tín", "Thẻ thương hiệu + con số người dùng + 3 điểm mạnh.", {"brand": "UniTutor", "proof": "1.200+ học viên ACCA", "cta": "Inbox tư vấn miễn phí",
                          "f1": "Lớp|nhỏ 8–12 bạn", "f2": "Mentor|sửa bài 1-1", "f3": "Tỉ lệ đỗ|95%"}, {}, 4),
    "lt-soft-pill": ("Chữ & phụ đề", "Tên người nói bo tròn", "Lower third dạng viên thuốc mềm.", {}, {}, 4.5),
}


def brand_hex(h: str) -> str:
    """mã màu bất kỳ → màu gần nhất trong brand kit theo sắc độ (giữ màu trung tính)."""
    s = h.lstrip("#")
    if len(s) == 3: s = "".join(c * 2 for c in s)
    if len(s) == 8: s = s[:6]
    if len(s) != 6: return h
    r, g, b = (int(s[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hh, l, sat = colorsys.rgb_to_hls(r, g, b)
    if sat < 0.2 or l < 0.08 or l > 0.94: return h  # trắng, đen, xám giữ nguyên
    deg = hh * 360
    if deg < 18 or deg >= 330: return FIRE if l < 0.45 else PINK
    if deg < 60: return YEL
    if deg < 270: return BLUE
    return PINK


TEXT_SWAP = {">Dr. Maya Chen<": ">Cô Minh Anh<", "Host · Neuroscientist": "Giảng viên ACCA · UniTutor"}


def brandify(src: Path, dst: Path):
    s = src.read_text(encoding="utf-8")
    s = re.sub(r"#[0-9a-fA-F]{8}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", lambda m: brand_hex(m.group(0)), s)
    s = re.sub(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", lambda m: "rgba(" + ",".join(str(int(brand_hex("#%02x%02x%02x" % tuple(map(int, m.groups())))[i:i + 2], 16))
                                                                                        for i in (1, 3, 5)) if brand_hex("#%02x%02x%02x" % tuple(map(int, m.groups()))).startswith("#") else m.group(0), s)
    for a, b in TEXT_SWAP.items():
        s = s.replace(a, b)
    dst.write_text(s, encoding="utf-8")


HOST = """<!doctype html><html lang="vi"><head><meta charset="UTF-8"><meta name="viewport" content="width=540, height=960">
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>
@font-face{{font-family:Montserrat;font-weight:400;src:url(assets/Montserrat-Regular.ttf)}}
@font-face{{font-family:Montserrat;font-weight:600;src:url(assets/Montserrat-SemiBold.ttf)}}
@font-face{{font-family:Montserrat;font-weight:700;src:url(assets/Montserrat-Bold.ttf)}}
@font-face{{font-family:Montserrat;font-weight:800;src:url(assets/Montserrat-ExtraBold.ttf)}}
@font-face{{font-family:Montserrat;font-weight:900;src:url(assets/Montserrat-Black.ttf)}}
:root{{--bg:#FFFFFF;--bg-2:#FFEFDA;--surface:#FFFFFF;--card:#FFFFFF;--ground:#FFFFFF;--ink:{fire};--fg:{fire};--brand:{pink};--accent:{pink};--font-display:Montserrat;--font-body:Montserrat}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:540px;height:960px;overflow:hidden;background:#fff;font-family:Montserrat}}
#root{{width:100%;height:100%;background:#fff;background-image:linear-gradient(#E6EFFF 1px,transparent 1px),linear-gradient(90deg,#E6EFFF 1px,transparent 1px);background-size:45px 45px}}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="540" data-height="960">
  <div id="fx" data-composition-id="{name}" data-composition-src="{src}" data-start="0" data-duration="{dur}" data-track-index="0"
       data-variable-values='{vals}' style="position:absolute;inset:0"></div>
</div>
{slots}
<script>const tl=gsap.timeline({{paused:true}});window.__timelines["main"]=tl;tl.seek(0);</script>
</body></html>"""


def render(proj: Path, name: str):
    g, vi, desc, vals, slots, dur = CURATED[name]
    reg = json.loads((proj / "hyperframes.json").read_text())
    tgt = next(r["target"] for r in reg["registryItems"] if r["name"] == name)
    src = proj / tgt
    bsrc = src.with_name(src.stem + "_brand.html")
    brandify(src, bsrc)
    slot_html = "\n".join(f'<template data-slot="{k}">{v}</template>' for k, v in slots.items())
    (proj / "index.html").write_text(HOST.format(dur=dur, name=name, src=bsrc.relative_to(proj).as_posix(), fire=FIRE, pink=PINK,
                                                 vals=json.dumps(vals, ensure_ascii=False).replace("'", "&#39;"), slots=slot_html), encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    raw = proj / "out" / f"{name}.mp4"; raw.parent.mkdir(exist_ok=True)
    r = subprocess.run(CLI + ["render", "--quality", "draft", "--fps", "15", "-o", str(raw)], cwd=proj, capture_output=True, text=True, timeout=200)
    if r.returncode != 0 or not raw.exists():
        print(f"✗ {name}: {(r.stdout + r.stderr)[-400:]}"); return False
    mp4 = OUT / f"{name}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-t", f"{max(dur - 0.2, 0.5):.2f}", "-vf", "scale=360:640:flags=lanczos", "-an", "-c:v", "libx264", "-crf", "30", "-preset", "veryfast",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(mp4)], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{dur * 0.7:.2f}", "-i", str(raw), "-frames:v", "1", "-vf", "scale=360:640", "-q:v", "5",
                    str(OUT / f"{name}.jpg")], check=True)
    print(f"✓ {name} ({mp4.stat().st_size // 1024} KB)")
    return True


def manifest():
    items = [{"n": n, "t": v[1], "g": v[0], "d": v[2], "dur": v[5]} for n, v in CURATED.items() if (OUT / f"{n}.mp4").exists()]
    (OUT / "curated.json").write_text(json.dumps(items, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"curated.json: {len(items)} mục")


if __name__ == "__main__":
    proj = Path(sys.argv[1]); names = [a for a in sys.argv[2:] if not a.startswith("--")] or list(CURATED)
    ok = 0
    for n in names:
        if (OUT / f"{n}.mp4").exists() and "--force" not in sys.argv: ok += 1; continue
        try: ok += bool(render(proj, n))
        except subprocess.TimeoutExpired: print(f"✗ {n}: quá 200 s"); subprocess.run(["pkill", "-f", "hyperframes render"])
    manifest(); print(f"xong {ok}/{len(names)}")
