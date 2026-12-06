"""Phân tích ngược phong cách dựng từ 1–3 video mẫu → hồ sơ phong cách (số liệu thật, không đoán).

    python3 -m vagent.stylepack <video1> [video2 video3] -o styles/<key> [--name "Tên"] [--brand unigroup] [--thr 0.27]

Mỗi cú máy (shot) đo: thời điểm, độ dài, chuyển động camera (optical flow: tĩnh / lia trái-phải / tilt / đẩy vào-kéo ra /
rung tay / punch), cỡ cảnh theo khuôn mặt (cận / trung cận / trung / toàn / không người), độ sáng, tương phản, độ bão hoà,
3 màu chủ đạo (kèm màu brand gần nhất), kiểu chuyển cảnh (cắt / mờ dần / loé trắng / đen), có cắt đúng nhịp nhạc không.

Xuất ra thư mục -o:
  shots.csv     một dòng một cú máy (mở bằng Sheets/Excel)
  stats.json    số liệu tổng hợp (nhịp cắt, tỉ lệ chuyển động, tempo nhạc, % cắt theo nhịp, bảng màu…)
  refs/         ảnh giữa mỗi cú máy  (<video>_s03.jpg) — "thư mục ảnh mẫu" để đối chiếu khi dựng
  contact_<video>.jpg  bảng ảnh có nhãn từng cú máy
  guide.md      khung hướng dẫn phong cách: phần số liệu đã điền; phần định tính (kịch bản, hook, chữ, âm thanh)
                Claude điền sau khi xem refs/ (skill style-learn), rồi quy đổi sang preset trong styles/<key>.yaml
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import subprocess
from pathlib import Path

import numpy as np

from .common import ROOT

FACE = ROOT / "models" / "face_yunet.onnx"
AW = 320  # bề rộng khung phân tích


def _probe(v: Path):
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                         "stream=width,height,r_frame_rate:format=duration", "-of", "default=nw=1", str(v)],
                        capture_output=True, text=True).stdout
    w = int(re.search(r"width=(\d+)", pr).group(1)); h = int(re.search(r"height=(\d+)", pr).group(1))
    dur = float(re.search(r"duration=([\d.]+)", pr).group(1))
    return w, h, dur


def _frames(v: Path, fps: float, w: int, h: int):
    """khung xám/màu nhỏ (AW x ah) theo fps; trả (t, rgb uint8)."""
    ah = int(round(AW * h / w / 2)) * 2
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(v), "-an", "-vf", f"fps={fps},scale={AW}:{ah}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = AW * ah * 3; i = 0
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield i / fps, np.frombuffer(b, np.uint8).reshape(ah, AW, 3)
        i += 1
    p.wait()


def _cuts(v: Path, thr: float, dur: float, w: int, h: int) -> list[float]:
    """điểm cắt = cắt cảnh rõ (ffmpeg scene) + jump cut / punch-in cùng khung hình (gai đột biến của độ lệch khung so với lân cận)."""
    log = subprocess.run(["ffmpeg", "-i", str(v), "-an", "-vf", f"scale=320:-2,select='gt(scene,{thr})',showinfo", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    cand = [float(x) for x in re.findall(r"pts_time:([\d.]+)", log)]
    fps = 15.0; prev = None; ds, ts = [], []
    for t, rgb in _frames(v, fps, w, h):
        g = rgb.mean(axis=2).astype(np.float32)
        if prev is not None: ds.append(float(np.abs(g - prev).mean())); ts.append(t)
        prev = g
    ds = np.array(ds)
    for i in range(len(ds)):
        loc = np.concatenate([ds[max(0, i - 8):i], ds[i + 1:i + 9]])
        if len(loc) and ds[i] > 6 and ds[i] > 3.5 * (np.median(loc) + 0.8) and ds[i] == ds[max(0, i - 2):i + 3].max():
            cand.append(ts[i])
    pts = [0.0]
    for c in sorted(cand):
        if c - pts[-1] >= 0.25 and dur - c >= 0.25: pts.append(round(c, 3))
    return pts + [round(dur, 3)]


def _motion(flows: list[np.ndarray]) -> tuple[str, dict]:
    """phân loại chuyển động camera từ danh sách optical flow (dx, dy) của một cú máy."""
    if not flows: return "tĩnh", {}
    tx, ty, sc, jit = [], [], [], []
    for f in flows:
        h, w = f.shape[:2]
        fx, fy = f[..., 0], f[..., 1]
        tx.append(float(np.median(fx))); ty.append(float(np.median(fy)))
        ys, xs = np.mgrid[0:h, 0:w]
        rx, ry = xs - w / 2, ys - h / 2
        r2 = rx * rx + ry * ry + 1e-6
        sc.append(float(np.median((fx * rx + fy * ry) / r2)) * w)  # >0: phóng to (đẩy vào)
    tx, ty, sc = np.array(tx), np.array(ty), np.array(sc)
    m = {"pan": float(tx.mean()), "tilt": float(ty.mean()), "zoom": float(sc.mean()),
         "jitter": float(np.std(tx) + np.std(ty))}
    jit_ratio = m["jitter"] / (abs(m["pan"]) + abs(m["tilt"]) + 0.15)
    big = max(abs(m["pan"]), abs(m["tilt"]), abs(m["zoom"]) * 1.5)
    if big < 0.18:
        return ("rung tay" if m["jitter"] > 0.35 else "tĩnh"), m
    if abs(m["zoom"]) * 1.5 >= max(abs(m["pan"]), abs(m["tilt"])):
        if len(sc) >= 3 and sc[: max(1, len(sc) // 4)].mean() > 3 * max(abs(sc.mean()), 0.05):
            return "punch", m
        return ("đẩy vào" if m["zoom"] > 0 else "kéo ra"), m
    if jit_ratio > 2.2: return "rung tay", m
    if abs(m["pan"]) >= abs(m["tilt"]):
        return ("lia trái" if m["pan"] > 0 else "lia phải"), m  # nội dung trôi sang phải = máy lia trái
    return ("tilt lên" if m["tilt"] > 0 else "tilt xuống"), m


def _palette(img: np.ndarray, k: int = 3) -> list[str]:
    import cv2
    px = img.reshape(-1, 3).astype(np.float32)
    px = px[:: max(1, len(px) // 4000)]
    _, lab, cen = cv2.kmeans(px, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0), 3, cv2.KMEANS_PP_CENTERS)
    order = np.argsort(-np.bincount(lab.ravel(), minlength=k))
    return ["#%02X%02X%02X" % tuple(int(c) for c in cen[i]) for i in order]


def _nearest_brand(hexes: list[str], brand: str | None) -> list[str]:
    if not brand: return []
    try:
        from . import brand as B
        b = B.load(brand)
        pal = {k: v for k, v in b.data["palette"].items() if isinstance(v, str)}
        for k, lst in b.data["palette"].get("tints", {}).items():
            for i, c in enumerate(lst): pal[f"{k}_tint{i + 1}"] = c
    except Exception:
        return []
    def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
    out = []
    for h in hexes:
        name = min(pal, key=lambda n: float(np.sum((rgb(pal[n]) - rgb(h)) ** 2)))
        out.append(name)
    return out


_DET = {}


def _faces(img_bgr: np.ndarray):
    import cv2
    if not FACE.exists(): return None
    h, w = img_bgr.shape[:2]
    if (w, h) not in _DET:
        try: cv2.setLogLevel(0)
        except Exception: pass
        _DET[(w, h)] = cv2.FaceDetectorYN.create(str(FACE), "", (w, h), 0.7)
    _, f = _DET[(w, h)].detect(img_bgr)
    if f is None or not len(f): return 0.0
    return float(max(r[3] for r in f)) / h  # chiều cao mặt lớn nhất / chiều cao khung


def _shot_size(face_h):
    if face_h is None: return ""
    if face_h <= 0.0: return "không người"
    if face_h > 0.38: return "cận mặt"
    if face_h > 0.2: return "cận"
    if face_h > 0.11: return "trung cận"
    if face_h > 0.05: return "trung"
    return "toàn"


def _beats(v: Path):
    try:
        import librosa
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".wav") as tf:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(v), "-vn", "-ac", "1", "-ar", "22050", tf.name], check=True)
            y, sr = librosa.load(tf.name, sr=22050, mono=True)
        if len(y) < sr: return None, []
        tempo, bt = librosa.beat.beat_track(y=y, sr=sr, units="time")
        return float(np.atleast_1d(tempo)[0]), sorted(np.round(bt, 3).tolist())  # chỉ nhịp phách, không lấy onset lời nói
    except Exception:
        return None, []


def analyze(v: Path, out: Path, thr: float, brand: str | None) -> dict:
    import cv2
    w, h, dur = _probe(v)
    cuts = _cuts(v, thr, dur, w, h)
    tag = re.sub(r"[^a-z0-9]+", "-", v.stem.lower()).strip("-")[:24] or "video"
    refs = out / "refs"; refs.mkdir(parents=True, exist_ok=True)
    fps = 6.0
    shots = [{"i": i + 1, "start": a, "end": b, "flows": [], "lum": [], "frames": []} for i, (a, b) in enumerate(zip(cuts, cuts[1:]))]
    prev, si, near_cut = None, 0, {}
    for t, rgb in _frames(v, fps, w, h):
        while si < len(shots) - 1 and t >= shots[si]["end"]: si, prev = si + 1, None
        s = shots[si]
        g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        s["lum"].append(float(g.mean()))
        s["frames"].append((t, rgb))
        if prev is not None:
            s["flows"].append(cv2.calcOpticalFlowFarneback(prev, g, None, 0.5, 3, 15, 3, 5, 1.2, 0))
        prev = g
        for c in cuts[1:-1]:
            if abs(t - c) <= 0.5: near_cut.setdefault(c, []).append((t, float(g.mean())))
    tempo, beats = _beats(v)
    rows = []
    for k, s in enumerate(shots):
        d = s["end"] - s["start"]
        mid = min(s["frames"], key=lambda x: abs(x[0] - (s["start"] + s["end"]) / 2))[1] if s["frames"] else None
        mov, m = _motion(s["flows"])
        if d < 0.6 and mov not in ("tĩnh",): mov = "tĩnh"  # quá ngắn để kết luận
        # chuyển cảnh vào shot này
        trans = "mở đầu" if k == 0 else "cắt"
        if k > 0:
            lumc = near_cut.get(s["start"], [])
            if lumc:
                vals = [l for _, l in lumc]
                if max(vals) > 235: trans = "loé trắng"
                elif min(vals) < 12: trans = "qua đen"
                elif len(vals) >= 5 and np.all(np.abs(np.diff(vals)) < 6) and abs(vals[-1] - vals[0]) > 25: trans = "mờ dần"
        on_beat = ""
        if k > 0 and beats:
            on_beat = "có" if min(abs(b - s["start"]) for b in beats) <= 0.08 else "không"
        row = {"video": tag, "shot": s["i"], "bat_dau": round(s["start"], 2), "ket_thuc": round(s["end"], 2), "do_dai": round(d, 2),
               "chuyen_dong": mov, "chuyen_canh_vao": trans, "cat_theo_nhip": on_beat}
        if mid is not None:
            bgr = cv2.cvtColor(mid, cv2.COLOR_RGB2BGR)
            hsv = cv2.cvtColor(mid, cv2.COLOR_RGB2HSV)
            g = cv2.cvtColor(mid, cv2.COLOR_RGB2GRAY)
            pal = _palette(mid)
            row.update({"co_canh": _shot_size(_faces(cv2.resize(bgr, (AW * 2, int(AW * 2 * h / w))))),
                        "do_sang": round(float(g.mean()) / 255, 2), "tuong_phan": round(float(g.std()) / 128, 2),
                        "bao_hoa": round(float(hsv[..., 1].mean()) / 255, 2), "mau": " ".join(pal),
                        "mau_brand_gan_nhat": " ".join(_nearest_brand(pal, brand))})
            # ảnh mẫu khổ lớn hơn từ video gốc
            ref = refs / f"{tag}_s{s['i']:02d}.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{(s['start'] + s['end']) / 2:.3f}", "-i", str(v), "-frames:v", "1",
                            "-vf", "scale='min(720,iw)':-2", "-q:v", "4", str(ref)])
            row["anh"] = f"refs/{ref.name}"
        rows.append(row)
    _contact(rows, out, tag)
    lens = np.array([r["do_dai"] for r in rows])
    moves = {}
    for r in rows: moves[r["chuyen_dong"]] = moves.get(r["chuyen_dong"], 0) + 1
    trans = {}
    for r in rows[1:]: trans[r["chuyen_canh_vao"]] = trans.get(r["chuyen_canh_vao"], 0) + 1
    sizes = {}
    for r in rows: sizes[r.get("co_canh", "")] = sizes.get(r.get("co_canh", ""), 0) + 1
    ob = [r["cat_theo_nhip"] for r in rows[1:] if r["cat_theo_nhip"]]
    stats = {"video": v.name, "tag": tag, "w": w, "h": h, "ty_le": f"{w}:{h}", "thoi_luong": round(dur, 2), "so_cu_may": len(rows),
             "do_dai_tb": round(float(lens.mean()), 2), "do_dai_trung_vi": round(float(np.median(lens)), 2),
             "cu_may_ngan_nhat": round(float(lens.min()), 2), "cu_may_dai_nhat": round(float(lens.max()), 2),
             "cat_moi_phut": round(60 * (len(rows) - 1) / max(dur, 1), 1), "chuyen_dong": moves, "chuyen_canh": trans, "co_canh": sizes,
             "tempo_bpm": round(tempo, 1) if tempo else None,
             "ty_le_cat_theo_nhip": round(ob.count("có") / len(ob), 2) if ob else None,
             # xác suất trúng nhịp nếu cắt ngẫu nhiên (cửa sổ ±80 ms / khoảng cách phách) — so với tỉ lệ trên mới biết có cố ý không
             "ngau_nhien_trung_nhip": round(min(1.0, 0.16 * (tempo or 0) / 60), 2) if tempo else None,
             "do_sang_tb": round(float(np.mean([r.get("do_sang", 0) for r in rows])), 2),
             "bao_hoa_tb": round(float(np.mean([r.get("bao_hoa", 0) for r in rows])), 2)}
    return {"rows": rows, "stats": stats}


def _contact(rows, out: Path, tag: str):
    from PIL import Image, ImageDraw, ImageFont
    ims = [(r, out / r["anh"]) for r in rows if r.get("anh") and (out / r["anh"]).exists()]
    if not ims: return
    tw = 220; im0 = Image.open(ims[0][1]); th = int(tw * im0.height / im0.width)
    cols = 6 if th <= tw else 8; rows_n = math.ceil(len(ims) / cols)
    try: f = ImageFont.truetype(str(ROOT / "brands/unigroup/fonts/Montserrat-Bold.ttf"), 13)
    except Exception: f = ImageFont.load_default()
    sheet = Image.new("RGB", (cols * tw, rows_n * (th + 36)), "white"); d = ImageDraw.Draw(sheet)
    for i, (r, p) in enumerate(ims):
        x, y = (i % cols) * tw, (i // cols) * (th + 36)
        sheet.paste(Image.open(p).convert("RGB").resize((tw, th)), (x, y + 36))
        d.text((x + 4, y + 2), f"#{r['shot']} {r['bat_dau']}s · {r['do_dai']}s", font=f, fill=(0, 0, 0))
        d.text((x + 4, y + 18), f"{r['chuyen_dong']} · {r.get('co_canh', '')}", font=f, fill=(183, 25, 47))
    sheet.save(out / f"contact_{tag}.jpg", quality=82)


CAM = {"đẩy vào": "push_in", "kéo ra": "pull_out", "lia trái": "pan_left", "lia phải": "pan_right", "tilt lên": "tilt_up",
       "rung tay": "handheld", "punch": "punch", "tĩnh": "drift"}
TRANS = {"cắt": "(cắt thẳng)", "mờ dần": "fade", "loé trắng": "flash", "qua đen": "fade"}


def guide(out: Path, name: str, allstats: list[dict], sources: list[str]):
    agg_moves, agg_trans, agg_sizes = {}, {}, {}
    for s in allstats:
        for k, n in s["chuyen_dong"].items(): agg_moves[k] = agg_moves.get(k, 0) + n
        for k, n in s["chuyen_canh"].items(): agg_trans[k] = agg_trans.get(k, 0) + n
        for k, n in s["co_canh"].items(): agg_sizes[k] = agg_sizes.get(k, 0) + n
    tot = sum(agg_moves.values()) or 1
    def pct(dct): return ", ".join(f"{k} {round(100 * n / max(sum(dct.values()), 1))}%" for k, n in sorted(dct.items(), key=lambda x: -x[1]) if k)
    cams = [CAM[k] for k, _ in sorted(agg_moves.items(), key=lambda x: -x[1]) if k in CAM and agg_moves[k] / tot >= 0.1][:3]
    trs = [TRANS[k] for k, _ in sorted(agg_trans.items(), key=lambda x: -x[1]) if k in TRANS][:2]
    avg = np.mean([s["do_dai_tb"] for s in allstats])
    beat = [s["ty_le_cat_theo_nhip"] for s in allstats if s["ty_le_cat_theo_nhip"] is not None]
    base = [s["ngau_nhien_trung_nhip"] for s in allstats if s.get("ngau_nhien_trung_nhip") is not None]
    on_beat = bool(beat and base and np.mean(beat) >= 0.6 and np.mean(beat) >= 1.8 * np.mean(base))
    lines = [f"# Phong cách: {name}", "",
             "Nguồn: " + " · ".join(sources), "",
             "> Lấy **cách dựng**, không lấy tài sản (nhạc, hình, nhân vật, logo, chữ) của video mẫu. Màu và font luôn quy về brand kit.", "",
             "## 1. Số liệu đo được (vagent.stylepack)", "",
             "| Video | Khung | Thời lượng | Số cú máy | Dài TB | Trung vị | Cắt/phút | Tempo | Cắt trúng nhịp (ngẫu nhiên) |",
             "|---|---|---|---|---|---|---|---|---|"]
    for s in allstats:
        lines.append(f"| {s['video']} | {s['ty_le']} | {s['thoi_luong']}s | {s['so_cu_may']} | {s['do_dai_tb']}s | {s['do_dai_trung_vi']}s | "
                     f"{s['cat_moi_phut']} | {s['tempo_bpm'] or '—'} | {'—' if s['ty_le_cat_theo_nhip'] is None else str(round(100 * s['ty_le_cat_theo_nhip'])) + '% (' + str(round(100 * (s.get('ngau_nhien_trung_nhip') or 0))) + '%)'} |")
    lines += ["", f"- Chuyển động máy: {pct(agg_moves)}", f"- Chuyển cảnh: {pct(agg_trans)}", f"- Cỡ cảnh: {pct(agg_sizes)}",
              f"- Độ sáng TB: {np.mean([s['do_sang_tb'] for s in allstats]):.2f} · bão hoà TB: {np.mean([s['bao_hoa_tb'] for s in allstats]):.2f}",
              f"- Chi tiết từng cú máy: `shots.csv` · ảnh mẫu: `refs/` · bảng ảnh: `contact_*.jpg`", "",
              "## 2. Gợi ý quy đổi sang preset (máy tính, cần Claude duyệt lại)", "", "```yaml",
              f"pacing: {{avg_shot_s: {avg:.2f}, cuts_per_min: {np.mean([s['cat_moi_phut'] for s in allstats]):.1f}}}",
              f"defaults:", f"  camera: [{', '.join(cams) or 'drift'}]", f"  transition: [{', '.join(t for t in trs if not t.startswith('(')) or 'cut'}]",
              f"  cut_on_beat: {str(on_beat).lower()}   # cắt trúng nhịp {round(100 * np.mean(beat)) if beat else '—'}% so với ngẫu nhiên {round(100 * np.mean(base)) if base else '—'}%", "```", "",
              "## 3. Phân tích định tính (Claude điền sau khi xem refs/ + contact)", "",
              "- **Hook 3 giây đầu**: …", "- **Cấu trúc kịch bản** (mở – thân – CTA, độ dài từng phần): …",
              "- **Chữ trên hình** (font kiểu gì, cỡ, vị trí, cách xuất hiện → typo preset): …",
              "- **Đồ hoạ / B-roll** (loại nào, bao lâu một lần → composition / beat / HyperFrames): …",
              "- **Ánh sáng & màu** (tông, tương phản → look preset; màu → vai trò màu brand): …",
              "- **Âm thanh** (nhạc nền, SFX ở điểm nào, nhịp nói): …",
              "- **Điều làm nên chất riêng** (2–3 ý, cái phải giữ khi làm demo): …", "",
              "## 4. Checklist khi dựng demo (10–15 giây) theo phong cách này", "",
              "- [ ] Độ dài cú máy gần mức trung vị đo được; cú máy đầu ≤ hook", "- [ ] Chuyển động máy và chuyển cảnh theo tỉ lệ ở mục 1",
              "- [ ] Chữ/đồ hoạ đúng vị trí và nhịp như refs/", "- [ ] Màu chỉ trong brand kit; font brand",
              "- [ ] So từng khung demo với ảnh cùng vị trí trong refs/ trước khi giao"]
    (out / "guide.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Phân tích ngược phong cách dựng từ video mẫu")
    ap.add_argument("videos", nargs="+")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--name", default="")
    ap.add_argument("--brand", default="unigroup")
    ap.add_argument("--thr", type=float, default=0.27, help="ngưỡng dò điểm cắt (thấp = nhạy hơn)")
    ap.add_argument("--source", action="append", default=[], help="link gốc của video mẫu (ghi vào guide.md)")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    allrows, allstats = [], []
    for v in a.videos:
        print(f"phân tích {v} …", flush=True)
        r = analyze(Path(v), out, a.thr, a.brand)
        allrows += r["rows"]; allstats.append(r["stats"])
        s = r["stats"]
        print(f"  {s['so_cu_may']} cú máy · TB {s['do_dai_tb']}s · {s['cat_moi_phut']} cắt/phút · tempo {s['tempo_bpm']} · "
              f"cắt theo nhịp {s['ty_le_cat_theo_nhip']} · {s['chuyen_dong']}", flush=True)
    keys = ["video", "shot", "bat_dau", "ket_thuc", "do_dai", "chuyen_dong", "co_canh", "chuyen_canh_vao", "cat_theo_nhip",
            "do_sang", "tuong_phan", "bao_hoa", "mau", "mau_brand_gan_nhat", "anh"]
    with open(out / "shots.csv", "w", newline="", encoding="utf-8-sig") as f:
        wtr = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore"); wtr.writeheader(); wtr.writerows(allrows)
    (out / "stats.json").write_text(json.dumps(allstats, ensure_ascii=False, indent=1), encoding="utf-8")
    guide(out, a.name or out.name, allstats, a.source or [Path(v).name for v in a.videos])
    print(f"xong → {out}/guide.md · shots.csv ({len(allrows)} cú máy) · refs/ · contact_*.jpg")


if __name__ == "__main__":
    main()
