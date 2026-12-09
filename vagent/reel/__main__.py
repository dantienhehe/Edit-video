"""python -m vagent.reel <lệnh>

  words  <video> [--brand unigroup]          transcript từng từ (đã sửa tên riêng) — đọc để viết reel.yaml
  draft  <video...> -o reel.yaml [--brand ..] tạo reel.yaml khởi đầu (hook từ câu đầu, outro, phụ đề, nhạc)
  sheet  <reel.yaml>                          contact sheet các mốc đồ hoạ (nhanh, để duyệt bố cục)
  build  <reel.yaml> [--quality preview|720p|1080p|4k]  dựng video hoàn chỉnh → output/<tên>.mp4 + .srt + transcript (+ timeline.json, proxy.mp4)
  editor <reel.yaml>                          chỉ dữ liệu Bàn dựng: output/<tên>.timeline.json + .proxy.mp4 (nhanh, chưa đồ hoạ)
  (chỉnh sửa từ Bàn dựng: edits.json cạnh reel.yaml hoặc khoá `edits:` — xem docs/REEL.md)
"""
from __future__ import annotations

import argparse
from pathlib import Path

import yaml


def scenes(video: Path, thr: float = 0.3, min_len: float = 1.5) -> tuple[list[float], float, int, int]:
    """điểm cắt cảnh (giây) bằng ffmpeg scene detection; gộp cảnh ngắn hơn min_len."""
    import re
    import subprocess
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                         "-of", "default=nw=1", str(video)], capture_output=True, text=True).stdout
    w = int(re.search(r"width=(\d+)", pr).group(1)); h = int(re.search(r"height=(\d+)", pr).group(1))
    dur = float(re.search(r"duration=([\d.]+)", pr).group(1))
    rot = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream_side_data=rotation",
                          "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout.strip()
    if rot and abs(int(float(rot.splitlines()[0] or 0))) in (90, 270): w, h = h, w
    log = subprocess.run(["ffmpeg", "-i", str(video), "-an", "-vf", f"scale=320:-2,select='gt(scene,{thr})',showinfo", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    cuts = [float(x) for x in re.findall(r"pts_time:([\d.]+)", log)]
    pts = [0.0]
    for c in cuts:
        if c - pts[-1] >= min_len and dur - c >= min_len: pts.append(round(c, 3))
    return pts + [round(dur, 3)], dur, w, h


def wrap_cmd(a):
    from . import words as W
    """video đã dựng → reel.yaml chế độ wrap: mỗi cảnh 1 clip giữ nguyên (raw), không cắt, không phụ đề mới (đã có trong hình),
    không look/logo/nhạc mới, tiếng gốc giữ nguyên. Bàn dựng sửa được: zoom/crop/lật/bỏ từng cảnh + thêm đồ hoạ lên trên."""
    from .. import brand as brandmod
    v = Path(a.video).resolve(); out = Path(a.out)
    pts, dur, w, h = scenes(v, min_len=a.min_scene)
    # đoạn dài > 9 s → chia thêm ở chỗ ngắt hơi giữa 2 câu (mỗi đoạn ~4–8 s) để bỏ/zoom từng câu được
    try:
        from .. import brand as _b
        ws = W.get(v, out.resolve().parent / ".reel-cache", _b.load(a.brand, a.sub, a.title))
        gaps = [(ws[i]["t1"], ws[i + 1]["t0"]) for i in range(len(ws) - 1) if ws[i + 1]["t0"] - ws[i]["t1"] >= 0.1]
        extra = []
        for x, y in zip(pts, pts[1:]):
            t = x
            while y - t > 9:
                cand = [(g0 + g1) / 2 for g0, g1 in gaps if t + 3 <= (g0 + g1) / 2 <= min(t + 9, y - 2.5)]
                if cand:
                    c = max(cand, key=lambda m: next(g1 - g0 for g0, g1 in gaps if (g0 + g1) / 2 == m))  # ngắt hơi dài nhất
                else:  # có nhạc nền nên không thấy khoảng lặng → cắt giữa 2 từ gần mốc +6 s nhất
                    wb = [w_["t0"] - 0.02 for w_ in ws if t + 3 <= w_["t0"] <= min(t + 9, y - 2.5)]
                    if not wb: break
                    c = min(wb, key=lambda m: abs(m - (t + 6)))
                extra.append(round(c, 3)); t = c
        pts = sorted(set(pts + extra))
    except Exception as e:  # noqa: BLE001
        print(f"(không chia theo lời được: {e})")
    # khung xuất theo video gốc (giữ tỉ lệ, cạnh dài tối đa 1920)
    k = 1920 / max(w, h) if max(w, h) > 1920 else 1.0
    W, H = int(w * k) // 2 * 2, int(h * k) // 2 * 2
    fmt = {(1080, 1920): "vertical", (1920, 1080): "horizontal", (1080, 1080): "square", (1080, 1350): "portrait"}.get((W, H), f"{W}x{H}")
    b = brandmod.load(a.brand, a.sub, a.title)
    try: src = str(v.relative_to(out.resolve().parent))
    except ValueError: src = str(v)
    d = {"name": out.stem, "title": a.title or v.stem, "mode": "wrap", "brand": a.brand, "sub_brand": (b.sub if b else a.sub), "format": fmt,
         "sources": {"v": src},
         "clips": [{"src": "v", "from": round(x, 3), "to": round(y, 3), "raw": True, "transition": "cut"} for x, y in zip(pts, pts[1:])],
         "camera": {"auto": False, "shake": 0}, "captions": {"style": "none"}, "music": None, "audio": {"passthrough": True},
         "look": {"grade": False, "vignette": False, "grain": False}, "watermark": False, "beats": []}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=200), encoding="utf-8")
    print(f"→ {out}: {len(pts) - 1} cảnh, {dur:.1f}s, {W}x{H}")


def suggest_cmd(spec: Path, write: bool):
    import json
    from .build import build
    from .suggest import describe, suggest
    d = yaml.safe_load(spec.read_text(encoding="utf-8")) or {}
    name = d.get("name") or spec.stem
    build(spec, transcript_only=True)
    out = spec.resolve().parent / "output"
    ws = json.loads((out / f"{name}.words.json").read_text(encoding="utf-8"))
    total = ws[-1]["t1"] if ws else 0
    kws = (d.get("captions") or {}).get("keywords") or []
    beats = suggest(ws, total, d.get("hook") or "", d.get("speaker"), kws)
    print(describe(beats))
    if write:
        manual = [b for b in (d.get("beats") or []) if not b.get("auto")]
        hook_manual = any(b.get("do") == "hook" for b in manual)
        auto = [{k: v for k, v in b.items() if k != "t"} for b in beats if not (hook_manual and b["do"] == "hook")]
        d["beats"] = manual + auto
        spec.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=200), encoding="utf-8")
        print(f"→ ghi {len(auto)} beat tự động vào {spec}")
    return beats


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vagent.reel")
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("words"); s.add_argument("video"); s.add_argument("--brand")
    s = sp.add_parser("draft"); s.add_argument("videos", nargs="+"); s.add_argument("-o", "--out", default="reel.yaml")
    s.add_argument("--brand", default="unigroup"); s.add_argument("--sub"); s.add_argument("--format", default="vertical")
    s.add_argument("--title", default="")
    s = sp.add_parser("sheet"); s.add_argument("spec"); s.add_argument("--out")
    s = sp.add_parser("build"); s.add_argument("spec"); s.add_argument("--out")
    s.add_argument("--quality", help="preview (720p nhẹ, để duyệt) · 720p · 1080p (mặc định) · 4k")
    s = sp.add_parser("editor"); s.add_argument("spec"); s.add_argument("--out")
    s = sp.add_parser("transcript"); s.add_argument("spec")
    s = sp.add_parser("wrap", help="biến 1 video đã dựng xong thành dự án Bàn dựng (chia cảnh, giữ tiếng gốc)")
    s.add_argument("video"); s.add_argument("-o", "--out", required=True); s.add_argument("--brand", default="unigroup")
    s.add_argument("--sub"); s.add_argument("--title", default=""); s.add_argument("--min-scene", type=float, default=1.5)
    s = sp.add_parser("suggest", help="đề xuất beats theo sổ tay editor (docs/EDITOR.md)"); s.add_argument("spec")
    s.add_argument("--write", action="store_true", help="ghi vào reel.yaml (thay các beat auto cũ, giữ beat tay)")
    a = ap.parse_args(argv)
    from . import words as W
    if a.cmd == "words":
        from .. import brand as brandmod
        b = brandmod.load(a.brand) if a.brand else None
        ws = W.get(Path(a.video), Path(a.video).parent / ".reel-cache", b)
        print(W.pretty(ws))
        return
    if a.cmd == "wrap":
        wrap_cmd(a); return
    if a.cmd == "draft":
        from .. import brand as brandmod
        out = Path(a.out)
        b = brandmod.load(a.brand, a.sub, a.title)
        srcs = {f"c{i + 1}": str(Path(v).resolve()) for i, v in enumerate(a.videos)}
        first = W.get(Path(a.videos[0]), Path(a.videos[0]).parent / ".reel-cache", b)
        sents = W.sentences(first)
        hook = " ".join(first[i]["w"] for i in sents[0][:7]) if sents else a.title
        d = {"name": out.stem, "title": a.title or hook, "brand": a.brand, "sub_brand": (b.sub if b else a.sub), "format": a.format,
             "sources": srcs, "clips": [{"src": k} for k in srcs],
             "cut": {"silence": 0.35, "fillers": True, "retakes": True},
             "camera": {"auto": True, "shake": 0.8},
             "beats": [{"at": "start+0.15", "do": "hook", "text": (a.title or hook).upper(), "until": "+2.4"}],
             "captions": {"style": "box", "keywords": []},
             "music": {"style": "upbeat", "gain": -21},
             "outro": {"headline": a.title or "", "cta": "Inbox ngay", "contact": "auto", "dur": 4}}
        d["beats"] = []
        if a.title: d["hook"] = a.title
        out.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=200), encoding="utf-8")
        suggest_cmd(out, True)
        print(f"→ {out}")
        return
    from .build import build
    if a.cmd == "suggest":
        suggest_cmd(Path(a.spec), a.write); return
    if a.cmd == "transcript":
        build(Path(a.spec), transcript_only=True); return
    build(Path(a.spec), Path(a.out) if getattr(a, "out", None) else None, sheet_only=(a.cmd == "sheet"), editor_only=(a.cmd == "editor"),
          quality=getattr(a, "quality", None))


if __name__ == "__main__":
    main()
