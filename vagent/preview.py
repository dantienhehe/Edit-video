"""Bản xem trước (720p nhẹ) để người duyệt trên trang studio TRƯỚC khi render bản cuối — tiết kiệm token và thời gian.

Quy tắc tiết kiệm: render bản cuối MỘT lần, sau khi bản xem trước đã được duyệt. Claude không tự soi khung hình
bản xem trước (người duyệt xem bằng mắt); góp ý gắn theo mốc giây → biết ngay cảnh nào, chỉ dựng lại cảnh đó.

    python3 -m vagent.preview make  <project.yaml|reel.yaml>          → output/preview/ (preview.mp4 ≤ 19 MB, board.json, sprite.jpg)
    python3 -m vagent.preview record <board.json> <id video> <id board> <id sprite>  → JSON ghi vào jobs/<id>.preview
    python3 -m vagent.preview notes <project.yaml|reel.yaml> <edits.json|->  → góp ý gom theo cảnh + lệnh --only cần chạy
    python3 -m vagent.preview final <project.yaml|reel.yaml> --quality 720p|1080p|4k  → render bản cuối đúng một lần
    python3 -m vagent.preview from-video <video.mp4> [--spec reel.yaml|project.yaml] [-o thư_mục] [--title ..]
        → video ĐÃ DỰNG XONG quay lại bước xem trước: chỉ nén 720p + chia cảnh, KHÔNG render lại (vài chục giây, 0 token)

board.json: {kind, title, dur, w, h, quality, scenes:[{id, start, dur, label, text}], sprite:{cols, tw, th}}
Ghi chú (edits) từ trang: [{t, at, by, ts (giây trong bản xem trước, tuỳ chọn), scene (id cảnh, tuỳ chọn)}].
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import yaml

LIMIT_MB = 19.0
TW = 240  # bề ngang ảnh nhỏ mỗi cảnh trong sprite


def _kind(spec: Path) -> str:
    d = yaml.safe_load(spec.read_text(encoding="utf-8")) or {}
    return "reel" if ("sources" in d or "clips" in d) else "project"


def _dur(p: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def _wh(p: Path) -> tuple[int, int]:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0:s=x", str(p)], capture_output=True, text=True)
    w, h = r.stdout.strip().split("x")[:2]
    return int(w), int(h)


def _fit(src: Path, dst: Path, limit_mb: float = LIMIT_MB) -> Path:
    """bản xem trước phải là MỘT asset (≤ 19 MB) để trang phát thẳng; lớn hơn → nén lại theo bitrate."""
    if src.stat().st_size <= limit_mb * 1048576:
        if src != dst:
            dst.write_bytes(src.read_bytes())
        return dst
    d = _dur(src)
    kbps = max(250, int(limit_mb * 8192 * 0.92 / max(d, 1)) - 96)
    tmp = dst.with_name(dst.stem + ".tmp.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-c:v", "libx264", "-preset", "veryfast", "-b:v", f"{kbps}k",
                    "-maxrate", f"{int(kbps * 1.3)}k", "-bufsize", f"{kbps * 2}k", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(tmp)], check=True)
    tmp.replace(dst)
    return dst


def _scenes_project(spec: Path, out_dir: Path, name: str) -> list[dict]:
    f = out_dir / f"{name}.scenes.json"
    data = json.loads(f.read_text(encoding="utf-8"))
    return [{"id": s["id"], "start": s["start"], "dur": round(s["duration"], 3), "label": str(s.get("label", s["type"])),
             "text": (s.get("narration") or "")[:220]} for s in data["scenes"]]


def _scenes_reel(timeline: Path) -> list[dict]:
    """reel: mỗi "cảnh" = một cụm câu ~3–7 s (theo phụ đề), để ghim góp ý đủ chi tiết; kèm số đoạn cắt (seg) chứa nó."""
    tl = json.loads(timeline.read_text(encoding="utf-8"))
    segs = tl.get("segs") or []
    def seg_at(t):
        return next((sg.get("i", i) for i, sg in enumerate(segs) if sg["out0"] <= t < sg["out0"] + sg["dur"]), None)
    out, cur = [], None
    for c in tl.get("cues") or []:
        words = " ".join(w[0] for w in c["words"])
        ends = cur and cur["text"].rstrip().endswith((".", "?", "!"))
        if cur and (c["t0"] - cur["start"] < 3.0 or (c["t1"] - cur["start"] <= 7.0 and not ends)):
            cur["text"] += " " + words; cur["end"] = c["t1"]
        else:
            if cur: out.append(cur)
            cur = {"start": c["t0"], "end": c["t1"], "text": words}
    if cur: out.append(cur)
    if len(out) > 1 and out[-1]["end"] - out[-1]["start"] < 1.5:  # câu cuối quá ngắn → gộp vào cụm trước
        out[-2]["text"] += " " + out[-1]["text"]; out[-2]["end"] = out[-1]["end"]; out.pop()
    total = float(tl.get("total") or (out[-1]["end"] if out else 0))
    res = []
    for i, x in enumerate(out):
        a = 0.0 if i == 0 else x["start"]
        b = out[i + 1]["start"] if i + 1 < len(out) else (tl["outro"]["t0"] if tl.get("outro") else total)
        res.append({"id": f"c{i + 1:02d}", "seg": seg_at(x["start"] + 0.01), "start": round(a, 3), "dur": round(max(b - a, 0.1), 3),
                    "label": f"câu {i + 1}", "text": x["text"][:220]})
    if tl.get("outro"):
        o = tl["outro"]
        res.append({"id": "outro", "seg": None, "start": o["t0"], "dur": round(o["t1"] - o["t0"], 3), "label": "outro",
                    "text": f"{o.get('headline', '')} · {o.get('cta', '')}"})
    if not res:
        res = [{"id": f"d{i + 1:02d}", "seg": sg.get("i", i), "start": sg["out0"], "dur": sg["dur"], "label": f"đoạn {i + 1}", "text": ""}
               for i, sg in enumerate(segs)]
    return res


def _rel(p: Path) -> str:
    from .common import ROOT
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return p.name


def _sprite(video: Path, scenes: list[dict], dst: Path) -> dict:
    """một ảnh nhỏ giữa mỗi cảnh, ghép thành 1 sprite (1 asset thay vì N)."""
    w, h = _wh(video)
    th = int(round(TW * h / w / 2)) * 2
    tmpd = dst.parent / "_thumbs"
    tmpd.mkdir(exist_ok=True)
    for f in tmpd.glob("*.jpg"):
        f.unlink()
    for i, s in enumerate(scenes):
        t = s["start"] + min(s["dur"] * 0.5, max(s["dur"] - 0.1, 0))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1",
                        "-vf", f"scale={TW}:{th}", "-q:v", "5", str(tmpd / f"t{i:03d}.jpg")], check=True)
    cols = min(10, max(1, len(scenes)))
    rows = math.ceil(len(scenes) / cols)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-pattern_type", "glob", "-i", str(tmpd / "t*.jpg"),
                    "-vf", f"tile={cols}x{rows}", "-frames:v", "1", "-q:v", "5", str(dst)], check=True)
    return {"cols": cols, "rows": rows, "tw": TW, "th": th}


def make(spec: Path) -> Path:
    spec = spec.resolve()
    kind = _kind(spec)
    t0 = time.time()
    if kind == "reel":
        from .reel.build import build as rbuild
        video = rbuild(spec, quality="preview")
        d = yaml.safe_load(spec.read_text(encoding="utf-8")) or {}
        name = d.get("name") or spec.stem
        out_dir = video.parent
        scenes = _scenes_reel(out_dir / f"{name}.timeline.json")
        title = d.get("title", "")
    else:
        from .build import build as pbuild
        video = pbuild(spec, quality="preview")
        d = yaml.safe_load(spec.read_text(encoding="utf-8")) or {}
        out_dir = video.parent
        scenes = _scenes_project(spec, out_dir, video.stem)
        title = d.get("title", "")
    pdir = out_dir / "preview"
    pdir.mkdir(exist_ok=True)
    pv = _fit(video, pdir / "preview.mp4")
    w, h = _wh(pv)
    sprite = _sprite(pv, scenes, pdir / "sprite.jpg")
    board = {"kind": kind, "title": title, "spec": _rel(spec),
             "dur": round(_dur(pv), 2), "w": w, "h": h, "quality": "720p", "scenes": scenes, "sprite": sprite,
             "built": int(time.time() * 1000)}
    (pdir / "board.json").write_text(json.dumps(board, ensure_ascii=False), encoding="utf-8")
    mb = pv.stat().st_size / 1048576
    print(f"XEM TRƯỚC → {pdir}  ({w}x{h}, {board['dur']:.0f}s, {mb:.1f} MB, {len(scenes)} cảnh, {time.time() - t0:.0f}s)")
    print("Tải lên trang studio (asset): preview.mp4, board.json, sprite.jpg → vagent.preview record … → jobs/<id>.preview, status \"xem\"")
    return pdir


def _transcode720(src: Path, dst: Path) -> Path:
    w, h = _wh(src)
    k = 720 / min(w, h)
    tw, th = int(round(w * k / 2)) * 2, int(round(h * k / 2)) * 2
    tmp = dst.with_name(dst.stem + ".720.tmp.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", f"scale={tw}:{th}", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "26", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(tmp)], check=True)
    _fit(tmp, dst)
    tmp.unlink(missing_ok=True)
    return dst


def from_video(video: Path, spec: Path | None = None, out: Path | None = None, title: str = "") -> Path:
    """video đã dựng xong → gói xem trước, không render lại. Cảnh lấy từ spec (manifest project / clips của reel wrap)
    hoặc dò điểm cắt cảnh bằng ffmpeg."""
    video = video.resolve()
    pdir = Path(out or video.parent / "preview")
    pdir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    pv = _transcode720(video, pdir / "preview.mp4")
    dur = _dur(pv)
    scenes = []
    d = yaml.safe_load(spec.read_text(encoding="utf-8")) if spec and spec.exists() else {}
    if d and ("clips" in d):  # reel wrap: clips from/to trên video gốc
        t = 0.0
        for i, c in enumerate(d["clips"]):
            if c.get("from") is None or c.get("to") is None:
                scenes = []
                break
            ln = float(c["to"]) - float(c["from"])
            scenes.append({"id": f"c{i + 1:02d}", "seg": i, "start": round(t, 3), "dur": round(ln, 3), "label": f"cảnh {i + 1}", "text": ""})
            t += ln
    elif d and "scenes" in d:  # project.yaml: lấy manifest đã dựng nếu có
        mf = spec.parent / "build" / "manifest.json"
        if mf.exists():
            for m in json.loads(mf.read_text(encoding="utf-8")):
                sc = next((x for x in d["scenes"] if x.get("id") == m["id"]), {})
                scenes.append({"id": m["id"], "start": m["start"], "dur": round(m["duration"], 3), "label": m["type"],
                               "text": (sc.get("narration") or "")[:220]})
    if not scenes:
        from .reel.__main__ import scenes as detect
        pts, _, _, _ = detect(video, min_len=2.0)
        scenes = [{"id": f"c{i + 1:02d}", "seg": i, "start": a, "dur": round(b - a, 3), "label": f"cảnh {i + 1}", "text": ""}
                  for i, (a, b) in enumerate(zip(pts, pts[1:]))]
    srt = next(iter(sorted(video.parent.glob(video.stem + "*.srt"))), None)
    if srt:  # có phụ đề sẵn → gắn lời vào từng cảnh (không cần ASR)
        import re
        cues = []
        for blk in re.split(r"\n\s*\n", srt.read_text(encoding="utf-8", errors="ignore")):
            m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->", blk)
            if m:
                ts = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) + int(m[4]) / 1000
                cues.append((ts, " ".join(blk.split("\n")[2:]).strip()))
        for s in scenes:
            if not s["text"]:
                s["text"] = " ".join(c for ts, c in cues if s["start"] <= ts < s["start"] + s["dur"])[:220]
    w, h = _wh(pv)
    sprite = _sprite(pv, scenes, pdir / "sprite.jpg")
    board = {"kind": "reel" if d and "clips" in d else "project", "title": title or d.get("title", "") or video.stem,
             "spec": _rel(spec.resolve()) if spec else "", "source": video.name, "dur": round(dur, 2), "w": w, "h": h,
             "quality": "720p", "scenes": scenes, "sprite": sprite, "built": int(time.time() * 1000), "from_video": True}
    (pdir / "board.json").write_text(json.dumps(board, ensure_ascii=False), encoding="utf-8")
    print(f"XEM TRƯỚC (từ video có sẵn, không render lại) → {pdir}  ({w}x{h}, {dur:.0f}s, "
          f"{pv.stat().st_size / 1048576:.1f} MB, {len(scenes)} cảnh, {time.time() - t0:.0f}s)")
    return pdir


def record(board: Path, vid: str, bid: str, sid: str) -> dict:
    b = json.loads(Path(board).read_text(encoding="utf-8"))
    return {"video": vid, "board": bid, "sprite": sid, "dur": b["dur"], "w": b["w"], "h": b["h"],
            "scenes": len(b["scenes"]), "quality": "720p", "at": int(time.time() * 1000)}


def _fmt(t: float) -> str:
    return f"{int(t // 60)}:{int(t % 60):02d}"


def notes(spec: Path, edits: list[dict]) -> str:
    """góp ý → gom theo cảnh (ts → cảnh), kèm lời của cảnh đó. Đây là thứ DUY NHẤT Claude cần đọc để sửa."""
    spec = spec.resolve()
    pdir = spec.parent / "output" / "preview"
    board = json.loads((pdir / "board.json").read_text(encoding="utf-8")) if (pdir / "board.json").exists() else None
    scenes = board["scenes"] if board else []
    by: dict[str, list] = {}
    general = []
    for e in edits:
        sid = e.get("scene")
        if not sid and e.get("ts") is not None and scenes:
            ts = float(e["ts"])
            sid = next((s["id"] for s in scenes if s["start"] <= ts < s["start"] + s["dur"]), scenes[-1]["id"])
        (by.setdefault(sid, []) if sid else general).append(e)
    L = [f"# Góp ý bản xem trước — {board['title'] if board else spec.parent.name}", ""]
    for s in scenes:
        if s["id"] not in by:
            continue
        L.append(f"## {s['id']} · {_fmt(s['start'])}–{_fmt(s['start'] + s['dur'])} · {s['label']}")
        if s["text"]:
            L.append(f"> {s['text'][:160]}")
        for e in by[s["id"]]:
            L.append(f"- {('@' + _fmt(float(e['ts'])) + ' ') if e.get('ts') is not None else ''}{e.get('t', '').strip()}"
                     + (f" — {e['by']}" if e.get("by") else ""))
        L.append("")
    if general:
        L.append("## Chung (không gắn mốc)")
        L += [f"- {e.get('t', '').strip()}" for e in general]
        L.append("")
    ids = [s["id"] for s in scenes if s["id"] in by]
    if board and board["kind"] == "project":
        L.append(f"Sửa trong {spec.name}: cảnh {', '.join(ids) or '—'}" + (" + phần chung" if general else "")
                 + f" → python3 -m vagent.preview make {spec.name} (cache tự giữ các cảnh không đổi)")
    elif board:
        segs = sorted({str(s.get("seg")) for s in scenes if s["id"] in by and s.get("seg") is not None})
        L.append(f"Đoạn reel cần sửa (segs trong edits.json): {', '.join(segs) or '—'} → python3 -m vagent.preview make {spec.name}")
    return "\n".join(L)


def final(spec: Path, quality: str) -> Path:
    spec = spec.resolve()
    if quality in ("preview", "xem"):
        raise SystemExit("Bản cuối chọn 720p, 1080p hoặc 4k.")
    if _kind(spec) == "reel":
        from .reel.build import build as rbuild
        return rbuild(spec, quality=quality)
    from .build import build as pbuild
    return pbuild(spec, quality=quality)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vagent.preview", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("make"); s.add_argument("spec")
    s = sp.add_parser("record"); s.add_argument("board"); s.add_argument("video"); s.add_argument("board_id"); s.add_argument("sprite")
    s = sp.add_parser("notes"); s.add_argument("spec"); s.add_argument("edits", help="file JSON danh sách góp ý, hoặc - (stdin)")
    s = sp.add_parser("final"); s.add_argument("spec"); s.add_argument("--quality", default="1080p")
    s = sp.add_parser("from-video"); s.add_argument("video"); s.add_argument("--spec"); s.add_argument("-o", "--out"); s.add_argument("--title", default="")
    a = ap.parse_args(argv)
    if a.cmd == "make":
        make(Path(a.spec))
    elif a.cmd == "record":
        print(json.dumps(record(Path(a.board), a.video, a.board_id, a.sprite), ensure_ascii=False))
    elif a.cmd == "notes":
        raw = sys.stdin.read() if a.edits == "-" else Path(a.edits).read_text(encoding="utf-8")
        e = json.loads(raw)
        print(notes(Path(a.spec), e if isinstance(e, list) else e.get("edits", [])))
    elif a.cmd == "from-video":
        from_video(Path(a.video), Path(a.spec) if a.spec else None, Path(a.out) if a.out else None, a.title)
    else:
        print(final(Path(a.spec), a.quality))


if __name__ == "__main__":
    main()
