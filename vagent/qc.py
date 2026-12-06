"""Quality checks: stream info, loudness, black/frozen frames, contact sheet for visual review."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from .common import ffmpeg, probe_duration, run


def streams(path: Path) -> dict:
    p = run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)])
    return json.loads(p.stdout)


def loudness(path: Path) -> float | None:
    p = run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128", "-f", "null", "-"])
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", p.stderr)
    return float(m[-1]) if m else None


def black_segments(path: Path) -> int:
    p = run(["ffmpeg", "-hide_banner", "-i", str(path), "-vf", "blackdetect=d=0.5:pix_th=0.05", "-an", "-f", "null", "-"])
    return p.stderr.count("black_start")


def contact_sheet(path: Path, out: Path, n: int = 12, cols: int = 4) -> Path:
    d = probe_duration(path)
    rows = (n + cols - 1) // cols
    ffmpeg("-i", str(path), "-vf", f"fps={n}/{d:.3f},scale=480:-1,tile={cols}x{rows}:padding=6:color=white",
           "-frames:v", "1", "-q:v", "3", str(out))
    return out


def frame_at(path: Path, t: float, out: Path) -> Path:
    ffmpeg("-ss", f"{t:.3f}", "-i", str(path), "-frames:v", "1", "-q:v", "2", str(out))
    return out


def check(path: Path, sheet: Path | None = None) -> str:
    info = streams(path)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = [s for s in info["streams"] if s["codec_type"] == "audio"]
    d = float(info["format"]["duration"])
    lu = loudness(path) if a else None
    blacks = black_segments(path)
    if sheet:
        contact_sheet(path, sheet)
    return (f"{v['width']}x{v['height']} {v['r_frame_rate']} {d:.1f}s, audio={'yes' if a else 'NO'}, "
            f"loudness={lu} LUFS, black_segments={blacks}")


# ───────────────────────── Trợ lý soi lỗi (audit) ─────────────────────────
# python3 -m vagent.qc audit <video.mp4> [--timeline x.timeline.json] [--style styles/<key>] [--out report.md]
# Soi từng khung/đoạn như khán giả khó tính: kỹ thuật, khung đen/đứng hình, im lặng, âm lượng; với video vagent.reel
# (timeline.json) thì soi từng lớp đồ hoạ: tràn khung, đè nhau, che mặt, đọc không kịp, đè phụ đề; so nhịp với hồ sơ
# phong cách (vagent.stylepack). Mỗi lỗi: mức · thời điểm · vấn đề · cách sửa (khoá trong reel.yaml / project.yaml).

def _ff(args):
    return run(["ffmpeg", "-hide_banner", *args, "-f", "null", "-"]).stderr


def _ts(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def _face_box(path: Path, t: float, W: int, H: int):
    import numpy as np
    from .common import ROOT
    fm = ROOT / "models" / "face_yunet.onnx"
    if not fm.exists(): return None
    import cv2
    sw = 480; sh = int(round(sw * H / W))
    import subprocess
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(path), "-frames:v", "1", "-vf", f"scale={sw}:{sh}",
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True)
    if len(p.stdout) < sw * sh * 3: return None
    img = np.frombuffer(p.stdout[: sw * sh * 3], np.uint8).reshape(sh, sw, 3)
    try: cv2.setLogLevel(0)
    except Exception: pass
    det = cv2.FaceDetectorYN.create(str(fm), "", (sw, sh), 0.7)
    _, f = det.detect(img)
    if f is None or not len(f): return None
    x, y, w, h = max(f, key=lambda r: r[2] * r[3])[:4]
    k = W / sw
    return (x * k, y * k, (x + w) * k, (y + h) * k)


def _inter(a, b):
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    return max(0.0, x1 - x0) * max(0.0, y1 - y0)


def audit(path: Path, timeline: Path | None = None, style: Path | None = None, faces: bool = True) -> dict:
    issues = []
    def add(level, t, what, fix=""):
        issues.append({"muc": level, "t": None if t is None else round(float(t), 2), "loi": what, "sua": fix})
    info = streams(path)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = [s for s in info["streams"] if s["codec_type"] == "audio"]
    W, H = int(v["width"]), int(v["height"]); dur = float(info["format"]["duration"])
    num, den = (int(x) for x in v["r_frame_rate"].split("/"))
    fps = num / max(den, 1)
    if abs(fps - 30) > 0.1: add("lỗi", None, f"fps = {fps:.2f}, chuẩn 30", "normalize_video / -r 30")
    if v.get("pix_fmt") != "yuv420p": add("lỗi", None, f"pix_fmt {v.get('pix_fmt')} (cần yuv420p, nhiều app không phát được)", "-pix_fmt yuv420p")
    if not a: add("lỗi", None, "video không có tiếng", "")
    # âm lượng
    if a:
        e = _ff(["-i", str(path), "-af", "ebur128=peak=true", "-vn"])
        m = re.findall(r"I:\s+(-?[\d.]+) LUFS", e); pk = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)
        if m:
            lu = float(m[-1])
            if abs(lu + 16) > 1.5: add("cảnh báo", None, f"âm lượng tổng {lu:.1f} LUFS (chuẩn −16 ±1,5)", "chuẩn hoá loudnorm I=-16")
        if pk and float(pk[-1]) > -1.0: add("cảnh báo", None, f"đỉnh âm {float(pk[-1]):.1f} dBTP (nên ≤ −1,5)", "loudnorm TP=-1.5")
        sil = _ff(["-i", str(path), "-af", "silencedetect=n=-42dB:d=1.2", "-vn"])
        for st, en in zip(re.findall(r"silence_start: ([\d.]+)", sil), re.findall(r"silence_end: ([\d.]+)", sil)):
            st, en = float(st), float(en)
            if st > 0.5 and en < dur - 1.0: add("cảnh báo", st, f"im lặng {en - st:.1f}s ({_ts(st)}–{_ts(en)})", "cắt bớt khoảng lặng / thêm nhạc nền")
    # khung đen, đứng hình
    e = _ff(["-i", str(path), "-an", "-vf", "scale=320:-2,blackdetect=d=0.25:pix_th=0.06,freezedetect=n=0.002:d=1.6"])
    for st, en in zip(re.findall(r"black_start:([\d.]+)", e), re.findall(r"black_end:([\d.]+)", e)):
        add("lỗi", float(st), f"khung đen {float(en) - float(st):.1f}s", "kiểm tra cảnh render lỗi / ghép thiếu")
    for st, du in zip(re.findall(r"freeze_start: ([\d.]+)", e), re.findall(r"freeze_duration: ([\d.]+)", e)):
        if float(du) >= 1.6: add("cảnh báo", float(st), f"hình đứng yên {float(du):.1f}s", "thêm camera drift/punch hoặc đồ hoạ; cảnh đồ hoạ tĩnh cố ý thì bỏ qua")
    # đồ hoạ theo timeline (vagent.reel)
    if timeline and timeline.exists():
        tl = json.loads(timeline.read_text(encoding="utf-8"))
        tW, tH = tl.get("W", W), tl.get("H", H); sx, sy = W / tW, H / tH
        cap = tl.get("captions") or {}
        cap_on = cap.get("style", "none") != "none"
        cy0 = cap.get("y", 0.75) * H - 1.2 * cap.get("size", 60) * sy; cy1 = cap.get("y", 0.75) * H + 1.2 * cap.get("size", 60) * sy
        boxes = []
        for o in tl.get("overlays", []):
            if o.get("kind") in ("punch", "flash", "leak", "sfx", "timer_bg"): continue
            w, h = o.get("w", 0) * sx, o.get("h", 0) * sy
            cx, cy = o.get("cx", o.get("x", 0.5)) * W, o.get("cy", o.get("y", 0.5)) * H
            b = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
            o["_box"] = b; boxes.append(o)
            name = f"{o.get('kind')} “{(o.get('text') or ' · '.join(map(str, o.get('items') or [])) or o.get('keyword') or o.get('name') or '')[:28]}”"
            if o.get("follow"):
                add("xem", o["t0"], f"{name} đi theo tay: vị trí thay đổi, kiểm tra bằng mắt 2–3 khung", ""); continue
            m = 0.02 * min(W, H)
            if not o.get("behind") and (b[0] < -2 or b[1] < -2 or b[2] > W + 2 or b[3] > H + 2):
                add("lỗi", o["t0"], f"{name} tràn ra ngoài khung", f"beat #{o.get('beat')}: giảm chữ / đặt x,y vào trong (lề ≥ {int(m)} px)")
            elif not o.get("behind") and (b[0] < m or b[2] > W - m):
                add("cảnh báo", o["t0"], f"{name} sát mép trái/phải", f"beat #{o.get('beat')}: chừa lề ≥ 2% khung")
            words = len((o.get("text") or "").split())
            if words >= 4 and (o["t1"] - o["t0"]) < 0.5 + words / 3.0:
                add("cảnh báo", o["t0"], f"{name} hiện {o['t1'] - o['t0']:.1f}s, đọc không kịp ({words} từ)", f"beat #{o.get('beat')}: until dài hơn (≥ {0.5 + words / 3:.1f}s) hoặc rút chữ")
            if cap_on and not o.get("behind") and o.get("kind") not in ("question", "comment_cta", "board", "image", "video") and b[3] > cy0 and b[1] < cy1:
                add("cảnh báo", o["t0"], f"{name} có thể đè phụ đề", f"beat #{o.get('beat')}: đặt y ≤ {cy0 / H:.2f}")
        for i, p in enumerate(boxes):
            for q in boxes[i + 1:]:
                if p.get("beat") == q.get("beat") or p.get("behind") or q.get("behind"): continue
                if min(p["t1"], q["t1"]) - max(p["t0"], q["t0"]) <= 0.15: continue
                ar = min((p["_box"][2] - p["_box"][0]) * (p["_box"][3] - p["_box"][1]), (q["_box"][2] - q["_box"][0]) * (q["_box"][3] - q["_box"][1]))
                if ar > 0 and _inter(p["_box"], q["_box"]) / ar > 0.15:
                    add("lỗi", max(p["t0"], q["t0"]), f"{p.get('kind')} và {q.get('kind')} đè lên nhau", f"beat #{p.get('beat')} / #{q.get('beat')}: lệch thời điểm hoặc đổi vị trí")
        if faces:
            for o in boxes:
                if o.get("behind") or o.get("follow") or o.get("kind") in ("image", "video", "board"): continue
                t = (o["t0"] + o["t1"]) / 2
                fb = _face_box(path, t, W, H)
                if fb and _inter(o["_box"], fb) / max(1.0, (fb[2] - fb[0]) * (fb[3] - fb[1])) > 0.12:
                    add("lỗi", t, f"{o.get('kind')} “{(o.get('text') or '')[:28]}” che mặt người nói", f"beat #{o.get('beat')}: đặt x/y tránh mặt (mặt ở y≈{(fb[1] + fb[3]) / 2 / H:.2f})")
        if tl.get("total") and abs(tl["total"] - dur) > 0.5:
            add("cảnh báo", None, f"thời lượng video {dur:.1f}s khác timeline {tl['total']:.1f}s", "dựng lại cho khớp")
    # so với hồ sơ phong cách
    if style:
        st = style / "stats.json"
        if st.exists():
            import tempfile
            from . import stylepack
            ref = json.loads(st.read_text(encoding="utf-8"))
            with tempfile.TemporaryDirectory() as td:
                me = stylepack.analyze(path, Path(td), 0.27, None)["stats"]
            rv = sum(r["do_dai_trung_vi"] for r in ref) / len(ref)
            if me["do_dai_trung_vi"] > 1.6 * rv or me["do_dai_trung_vi"] < 0.55 * rv:
                add("cảnh báo", None, f"nhịp cắt lệch mẫu: cú máy trung vị {me['do_dai_trung_vi']}s, mẫu {rv:.1f}s", "thêm/bớt điểm cắt, punch hoặc đồ hoạ cho gần nhịp mẫu")
            rb = sum(r["do_sang_tb"] for r in ref) / len(ref)
            if abs(me["do_sang_tb"] - rb) > 0.15: add("cảnh báo", None, f"độ sáng TB {me['do_sang_tb']} khác mẫu {rb:.2f}", "chỉnh look/grade")
            rs = sum(r["bao_hoa_tb"] for r in ref) / len(ref)
            if abs(me["bao_hoa_tb"] - rs) > 0.15: add("cảnh báo", None, f"độ bão hoà TB {me['bao_hoa_tb']} khác mẫu {rs:.2f}", "chỉnh look/grade")
    issues.sort(key=lambda x: (x["muc"] != "lỗi", x["t"] if x["t"] is not None else -1))
    return {"video": str(path), "W": W, "H": H, "dur": round(dur, 2), "loi": sum(i["muc"] == "lỗi" for i in issues),
            "canh_bao": sum(i["muc"] != "lỗi" for i in issues), "issues": issues}


def report_md(r: dict) -> str:
    L = [f"# Soi lỗi: {Path(r['video']).name}", "", f"{r['W']}x{r['H']} · {r['dur']}s · **{r['loi']} lỗi**, {r['canh_bao']} cảnh báo", ""]
    if not r["issues"]: L.append("Không thấy lỗi tự động. Vẫn xem contact sheet + 2–3 khung nhiều chữ nhất.")
    for i in r["issues"]:
        L.append(f"- [{i['muc']}] {'' if i['t'] is None else _ts(i['t']) + ' · '}{i['loi']}" + (f" → {i['sua']}" if i["sua"] else ""))
    return "\n".join(L) + "\n"


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "audit":
        import argparse
        ap = argparse.ArgumentParser(prog="vagent.qc audit")
        ap.add_argument("video"); ap.add_argument("--timeline"); ap.add_argument("--style"); ap.add_argument("--out")
        ap.add_argument("--no-faces", action="store_true")
        x = ap.parse_args(sys.argv[2:])
        v = Path(x.video)
        tl = Path(x.timeline) if x.timeline else v.with_suffix(".timeline.json")
        r = audit(v, tl if tl.exists() else None, Path(x.style) if x.style else None, not x.no_faces)
        md = report_md(r)
        out = Path(x.out) if x.out else v.with_name(v.stem + "_qc.md")
        out.write_text(md, encoding="utf-8"); v.with_name(v.stem + "_qc.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        print(md); sys.exit(1 if r["loi"] else 0)
    f = Path(sys.argv[1])
    print(check(f, f.with_name(f.stem + "_contact.jpg")))


if __name__ == "__main__":
    main()
