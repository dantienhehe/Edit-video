"""Bản xem thử các hiệu ứng footage người nói (vagent.reel) cho studio: chữ sau người, chữ theo tay, thẻ câu hỏi,
logo rơi / bung ra, lower third, chips, số liệu, checklist, comment CTA, đồng hồ, hook, bảng danh sách.

    python3 tools/reel_fx_previews.py <footage.mp4> [--mirror] [--only behind,follow] [--force]

Mỗi hiệu ứng = một reel.yaml ngắn (~4 s) trong projects/fx-previews/, dựng 540x960 bằng `python3 -m vagent.reel build`,
xuất studio/media/fx/<tên>.mp4 (360x640, có tiếng) + .jpg, và studio/media/fx/curated.json cho trang studio.
Footage mặc định: projects/reel-test-inbox/input/k5.mp4 (tư vấn viên UniTutor cầm bảng, quay camera trước → --mirror).
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PROJ = ROOT / "projects" / "fx-previews"
OUT = ROOT / "studio" / "media" / "fx"
A, B, C = (0.4, 4.6), (4.0, 8.4), (8.0, 12.3)  # 3 cửa sổ của footage mẫu (giây)
LOGOS = ["brand:unitutor", "brand:uniwrite", "brand:uniconnect", "brand:uninetwork"]

# tên: (nhóm, tên Việt, mô tả, cửa sổ, beat, yaml mẫu để chép vào reel.yaml)
FX = {
    "behind": ("Chữ & tiêu đề", "Chữ sau người", "Chữ khổng lồ nằm sau người nói, người che một phần chữ.", A,
               {"at": "start+0.3", "do": "behind", "text": "ACCA?", "until": "+3.4", "x": 0.5, "y": 0.2},
               '{at: "<lời>", do: behind, text: "ACCA?"}'),
    "follow": ("Chữ & tiêu đề", "Chữ theo tay", "Chữ bám theo bàn tay người nói, đi theo cử chỉ.", B,
               {"at": "start+0.2", "do": "popup", "text": "Inbox ngay!", "follow": "hand", "until": "+3.9"},
               '{at: "<lời>", do: popup, text: "Inbox ngay!", follow: hand}'),
    "question": ("Thẻ & khung", "Khung câu hỏi", "Thẻ “CÂU HỎI #1” như video anh Kiên; phụ đề tự ẩn khi thẻ hiện.", B,
                 {"at": "start+0.2", "do": "question", "n": 1, "text": "Học ACCA từ năm 2 có kịp không?", "until": "+3.7"},
                 '{at: "<lời>", do: question, n: 1, text: "Câu hỏi?"}'),
    "logos_drop": ("Logo & phần tử nhảy", "Logo rơi nảy", "Từng logo rơi xuống, chạm thì nén bẹp rồi nảy lại (như 4 logo Big4).", A,
                   {"at": "start+0.2", "do": "logos", "files": LOGOS, "title": "4 THƯƠNG HIỆU", "until": "+3.8"},
                   '{at: "Big4", do: logos, files: [assets/logos/pwc.png, …], title: "4/4 OFFER BIG4"}'),
    "logos_burst": ("Logo & phần tử nhảy", "Logo bung ra", "Logo bung ra từ tay người nói, bay vòng cung rồi nảy vào chỗ.", C,
                    {"at": "start+0.2", "do": "logos", "files": LOGOS, "style": "burst", "until": "+3.8"},
                    '{at: "Big4", do: logos, files: […], style: burst}'),
    "chips": ("Logo & phần tử nhảy", "Nhãn bật lần lượt", "Các nhãn màu bật ra từng cái, xếp so le.", B,
              {"at": "start+0.2", "do": "chips", "items": ["Tư vấn lộ trình", "Hỗ trợ lớp ACCA", "Miễn phí"], "until": "+3.8"},
              '{at: "<lời>", do: chips, items: ["Tài chính", "Kế toán"]}'),
    "hook": ("Chữ & tiêu đề", "Tiêu đề mở đầu", "Câu hook to rơi nảy ở đầu video.", A,
             {"at": "start+0.1", "do": "hook", "text": "CHƯA BIẾT BẮT ĐẦU TỪ ĐÂU?", "until": "+3.4", "anim": "bounce"},
             '{at: "start+0.1", do: hook, text: "…", anim: bounce}'),
    "lower_third": ("Thẻ & khung", "Tên người nói", "Lower third tên + vai trò, trượt vào.", A,
                    {"at": "start+0.3", "do": "lower_third", "name": "Cô Minh Anh", "role": "Tư vấn viên UniTutor", "until": "+3.4"},
                    '{at: "<tên>", do: lower_third, name: "Anh Kiên", role: "Mentor UniACCA"}'),
    "stat": ("Số liệu", "Số liệu đập mạnh", "Con số to đập xuống kèm nhãn.", C,
             {"at": "start+0.2", "do": "stat", "value": "250+", "label": "học viên đạt offer", "until": "+3.6"},
             '{at: "<lời>", do: stat, value: "90%", label: "đạt điểm 8+"}'),
    "checks": ("Thẻ & khung", "Checklist tick", "Các dòng ✓ bay vào theo lời nói.", C,
               {"at": "start+0.2", "do": "checks", "items": ["Lớp nhỏ", "Sửa bài 1-1", "Bám sát đề thi"], "until": "+3.8"},
               '{at: "<lời>", do: checks, items: […], marks: ["<lời 1>", "<lời 2>"]}'),
    "comment_cta": ("Kêu gọi", "Comment “ACCA”", "Khung kêu gọi bình luận từ khoá để nhận tài liệu.", C,
                    {"at": "start+0.2", "do": "comment_cta", "keyword": "ACCA", "note": "để nhận lộ trình miễn phí", "until": "+3.8"},
                    '{at: "<lời>", do: comment_cta, keyword: "HSK", note: "…"}'),
    "timer": ("Số liệu", "Đồng hồ đếm giờ", "Đồng hồ LED đếm ngược trong lúc nói.", A,
              {"at": "start", "do": "timer", "until": "end", "label": "GIÂY", "y": 0.42, "x": 0.2},
              '{at: "start", do: timer, until: "end", label: "GIÂY"}'),
}


POSTER_T = {"behind": 2.1, "follow": 2.0, "question": 3.4, "logos_drop": 2.5, "logos_burst": 1.8, "chips": 2.6, "hook": 2.5,
            "lower_third": 1.6, "stat": 2.0, "checks": 2.0, "comment_cta": 2.0, "timer": 2.5}


def spec(name, src, mirror):
    _, _, _, (a, b), beat, _ = FX[name]
    return {"name": name, "title": "Xem thử hiệu ứng", "brand": "unigroup", "sub_brand": "unitutor", "format": "540x960",
            "mirror": mirror, "sources": {"v": str(src)}, "clips": [{"src": "v", "from": a, "to": b}],
            "fix": {"lớp unic": "lớp ACCA"}, "watermark": False, "captions": {"style": "none"},
            "cut": {"silence": 9, "fillers": False, "retakes": False}, "beats": [beat]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("footage", nargs="?", default=str(ROOT / "projects/reel-test-inbox/input/k5.mp4"))
    ap.add_argument("--mirror", action="store_true", default=None)
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    mirror = a.mirror if a.mirror is not None else a.footage.endswith("k5.mp4")
    (PROJ / "input").mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    src = PROJ / "input" / Path(a.footage).name
    if not src.exists(): shutil.copy(a.footage, src)
    names = [n for n in FX if not a.only or n in a.only.split(",")]
    for n in names:
        if (OUT / f"{n}.mp4").exists() and not a.force: continue
        sp = PROJ / f"{n}.yaml"
        sp.write_text(yaml.safe_dump(spec(n, Path("input") / src.name, mirror), allow_unicode=True, sort_keys=False), encoding="utf-8")
        r = subprocess.run([sys.executable, "-m", "vagent.reel", "build", str(sp)], cwd=ROOT, capture_output=True, text=True)
        mp4 = PROJ / "output" / f"{n}.mp4"
        if r.returncode or not mp4.exists():
            print("✗", n, (r.stderr or r.stdout)[-400:]); continue
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-vf", "scale=360:640", "-c:v", "libx264", "-crf", "28",
                        "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart",
                        str(OUT / f"{n}.mp4")], check=True)
        # ảnh bìa: khung đẹp (mắt mở, miệng khép, hiệu ứng hiện đủ) chọn tay sau khi xem bảng ứng viên → POSTER_T
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(POSTER_T.get(n, 1.6)), "-i", str(OUT / f"{n}.mp4"), "-frames:v", "1", "-q:v", "3",
                        str(OUT / f"{n}.jpg")], check=True)
        print("✓", n, flush=True)
    man = [{"n": n, "g": g, "t": t, "d": d, "yaml": y} for n, (g, t, d, _, _, y) in FX.items() if (OUT / f"{n}.mp4").exists()]
    (OUT / "curated.json").write_text(json.dumps(man, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"curated.json: {len(man)} mục")


if __name__ == "__main__":
    main()
