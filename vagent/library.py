"""Thư viện tư liệu có sẵn cho trang studio (tab Thư viện, collection `library`).

    python3 -m vagent.library seed [-o dist/library]     → tải/tạo tư liệu + manifest.json
    python3 -m vagent.library check                      → nguồn nào dùng được trong môi trường này

Nguồn:
- Emoji động Fluent (Microsoft, MIT): APNG 256px từ microsoft/fluentui-emoji-animated (qua media.githubusercontent.com, LFS),
  không có bản động thì lấy ảnh 3D tĩnh từ microsoft/fluentui-emoji (raw.githubusercontent.com).
- Nhạc nền tự sinh (`vagent.music bed`, FluidSynth + soundfont GM, dùng thương mại được): 5 phong cách, ~40 s, mp3.
- Mixkit (assets.mixkit.co, Mixkit Free License) và Pexels (api.pexels.com, cần PEXELS_API_KEY): chỉ chạy khi domain mở
  (và có key / có danh sách id trong references/library_sources.yaml); không có thì bỏ qua, không báo lỗi.

Sau `seed`: phiên Claude tải các file lên artifact studio (Artifact publish, asset: true, file_paths ≤ 25 mỗi lần),
rồi ghi mỗi file một document `library/<id>` = {kind, name, tags[], asset, type, license, by: "claude", createdAt}.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from pathlib import Path
from urllib.parse import quote

import requests

ROOT = Path(__file__).resolve().parents[1]
UA = {"User-Agent": "vagent.library"}
RAW = "https://raw.githubusercontent.com/microsoft/fluentui-emoji/main/assets/"
LFS = "https://media.githubusercontent.com/media/microsoft/fluentui-emoji-animated/main/assets/"
EMOJI = [  # (tên thư mục Fluent, tên tiếng Việt, nhãn)
    ("Party popper", "Pháo giấy", ["chúc mừng", "vui", "thành công"]),
    ("Fire", "Lửa", ["hot", "nổi bật", "xu hướng"]),
    ("Hundred points", "100 điểm", ["điểm cao", "tuyệt đối"]),
    ("Red heart", "Trái tim", ["yêu thích", "cảm ơn"]),
    ("Thumbs up", "Like", ["đồng ý", "tốt"]),
    ("Clapping hands", "Vỗ tay", ["khen", "chúc mừng"]),
    ("Rocket", "Tên lửa", ["tăng tốc", "bứt phá"]),
    ("Star-struck", "Mắt sao", ["bất ngờ", "thích"]),
    ("Face with tears of joy", "Cười ra nước mắt", ["hài", "meme"]),
    ("Thinking face", "Đang nghĩ", ["câu hỏi", "suy nghĩ"]),
    ("Exploding head", "Nổ não", ["bất ngờ", "wow"]),
    ("Sparkles", "Lấp lánh", ["điểm nhấn", "mới"]),
    ("Light bulb", "Bóng đèn", ["ý tưởng", "mẹo"]),
    ("Check mark button", "Dấu tích", ["đúng", "checklist"]),
    ("Money bag", "Túi tiền", ["lương", "tài chính"]),
    ("Graduation cap", "Mũ tốt nghiệp", ["học tập", "tốt nghiệp"]),
    ("Books", "Sách", ["học", "tài liệu"]),
    ("Eyes", "Đôi mắt", ["chú ý", "xem"]),
    ("Alarm clock", "Đồng hồ báo thức", ["deadline", "thời gian"]),
    ("Loudly crying face", "Khóc to", ["buồn", "meme"]),
]
MUSIC = [("upbeat", "Nhạc vui nhịp nhanh", ["vui", "tiktok", "quảng cáo"]), ("lofi", "Lofi nhẹ", ["học bài", "thư giãn"]),
         ("curious", "Tò mò", ["giải thích", "khám phá"]), ("calm", "Êm dịu", ["tâm sự", "chậm"]),
         ("corporate", "Doanh nghiệp", ["giới thiệu", "chuyên nghiệp"])]


def _snake(name: str) -> str:
    return name.lower().replace("-", "_").replace(" ", "_")


def _get(url, timeout=40):
    try:
        r = requests.get(url, timeout=timeout, headers=UA)
        return r if r.status_code == 200 and r.content else None
    except requests.RequestException:
        return None


def reachable(url: str) -> bool:
    try:
        return requests.head(url, timeout=8, headers=UA, allow_redirects=True).status_code < 500
    except requests.RequestException:
        return False


def fluent_emoji(out: Path, log=print) -> list[dict]:
    out.mkdir(parents=True, exist_ok=True)
    items = []
    for folder, vi, tags in EMOJI:
        s = _snake(folder)
        f = quote(folder)
        cands = [(f"{LFS}{f}/animated/{s}_animated.png", "animated"),
                 (f"{LFS}{f}/Default/animated/{s}_animated_default.png", "animated"),
                 (f"{RAW}{f}/3D/{s}_3d.png", "3d"), (f"{RAW}{f}/Default/3D/{s}_3d_default.png", "3d")]
        for url, kind in cands:
            r = _get(url)
            if r is None or not r.content.startswith(b"\x89PNG"): continue
            p = out / f"emoji_{s}{'_anim' if kind == 'animated' else ''}.png"
            p.write_bytes(r.content)
            items.append({"file": str(p), "kind": "sticker", "name": f"{vi} (emoji{' động' if kind == 'animated' else ''})",
                          "tags": tags + ["emoji", "fluent"] + (["động"] if kind == "animated" else []),
                          "license": "Fluent Emoji © Microsoft, MIT", "type": "image/png"})
            log(f"✓ {p.name} ({len(r.content) // 1024} KB)")
            break
        else:
            log(f"✗ không tải được emoji {folder}")
    return items


def music_beds(out: Path, dur: float = 40.0, log=print) -> list[dict]:
    from . import music as musicmod
    out.mkdir(parents=True, exist_ok=True)
    items = []
    for style, vi, tags in MUSIC:
        wav = out / f"music_{style}.wav"; mp3 = out / f"music_{style}.mp4"  # AAC trong vỏ mp4: kho asset không nhận .mp3
        try:
            musicmod.bed(style, dur, wav)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-af", "afade=t=out:st=%.1f:d=2" % (dur - 2),
                            "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(mp3)], check=True)
            wav.unlink(missing_ok=True)
        except Exception as e:  # noqa: BLE001
            log(f"✗ nhạc {style}: {e}"); continue
        items.append({"file": str(mp3), "kind": "music", "name": vi, "tags": tags + ["nhạc nền", style],
                      "license": "Tự sinh bằng vagent.music (FluidSynth + soundfont GM), dùng thương mại được", "type": "audio/mp4"})
        log(f"✓ {mp3.name}")
    return items


def external(out: Path, log=print) -> list[dict]:
    """Mixkit / Pexels: chỉ khi domain mở và có cấu hình. Danh sách id ở references/library_sources.yaml:
    mixkit_sfx: [{id: 2000, name: "...", tags: [...]}], pexels: [{query: "học sinh", n: 3}]."""
    items = []
    cfg_p = ROOT / "references" / "library_sources.yaml"
    cfg = {}
    if cfg_p.exists():
        import yaml
        cfg = yaml.safe_load(cfg_p.read_text(encoding="utf-8")) or {}
    if cfg.get("mixkit_sfx") and reachable("https://assets.mixkit.co/"):
        for it in cfg["mixkit_sfx"]:
            r = _get(f"https://assets.mixkit.co/active_storage/sfx/{it['id']}/{it['id']}-preview.mp3")
            if r is None: log(f"✗ mixkit {it['id']}"); continue
            m3 = out / f"mixkit_{it['id']}.mp3"; m3.write_bytes(r.content); p = m3.with_suffix(".mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(m3), "-c:a", "aac", "-b:a", "160k", str(p)], check=True); m3.unlink()
            items.append({"file": str(p), "kind": "sfx", "name": it.get("name", f"Mixkit {it['id']}"), "tags": it.get("tags", []) + ["mixkit"],
                          "license": "Mixkit Free License (mixkit.co/license)", "type": "audio/mp4"})
    elif cfg.get("mixkit_sfx"):
        log("· bỏ qua Mixkit: assets.mixkit.co chưa mở")
    key = os.environ.get("PEXELS_API_KEY")
    if cfg.get("pexels") and key and reachable("https://api.pexels.com/"):
        for q in cfg["pexels"]:
            try:
                r = requests.get("https://api.pexels.com/v1/search", params={"query": q["query"], "per_page": q.get("n", 3)},
                                 headers={"Authorization": key, **UA}, timeout=20).json()
            except Exception:  # noqa: BLE001
                continue
            for ph in r.get("photos", []):
                img = _get(ph["src"]["large"])
                if img is None: continue
                p = out / f"pexels_{ph['id']}.jpg"; p.write_bytes(img.content)
                items.append({"file": str(p), "kind": "image", "name": (ph.get("alt") or q["query"])[:80], "tags": [q["query"], "pexels"],
                              "license": f"Pexels License · {ph.get('photographer', '')} ({ph.get('url', '')})", "type": "image/jpeg"})
    elif cfg.get("pexels"):
        log("· bỏ qua Pexels: thiếu PEXELS_API_KEY hoặc api.pexels.com chưa mở")
    return items


def seed(out: Path, log=print) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    items = fluent_emoji(out / "emoji", log) + music_beds(out / "music", log=log) + external(out / "ext", log)
    man = out / "manifest.json"
    man.write_text(json.dumps({"at": int(time.time() * 1000), "items": items}, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"→ {man} ({len(items)} tư liệu)")
    return man


def check():
    for name, url in [("GitHub raw (emoji tĩnh)", RAW + "Fire/metadata.json"), ("GitHub LFS (emoji động)", "https://media.githubusercontent.com/"),
                      ("Mixkit", "https://assets.mixkit.co/"), ("Pexels API", "https://api.pexels.com/"), ("Pexels ảnh", "https://images.pexels.com/")]:
        print(f"{'✓' if reachable(url) else '✗'} {name}")
    print(f"{'✓' if os.environ.get('PEXELS_API_KEY') else '✗'} PEXELS_API_KEY")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vagent.library", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("seed"); s.add_argument("-o", "--out", default="dist/library")
    sp.add_parser("check")
    a = ap.parse_args(argv)
    if a.cmd == "seed": seed(Path(a.out))
    else: check()


if __name__ == "__main__":
    main()
