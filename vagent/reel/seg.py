"""Tách người khỏi nền (u2net_human_seg, ONNX, CPU) → mask từng frame cho hiệu ứng "chữ sau người".
Tính ở ~10 fps rồi nội suy; lưu .npy uint8 (H/4 x W/4). Model: models/u2net_human_seg.onnx (setup/download_models.sh).
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

MODEL = Path(__file__).resolve().parents[2] / "models" / "u2net_human_seg.onnx"
_sess = None


def available() -> bool:
    return MODEL.exists()


def _model():
    global _sess
    if _sess is None:
        import onnxruntime as ort  # type: ignore
        o = ort.SessionOptions(); o.intra_op_num_threads = 2
        _sess = ort.InferenceSession(str(MODEL), o, providers=["CPUExecutionProvider"])
    return _sess


def mask_of(rgb: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    x = cv2.resize(rgb, (320, 320), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    x = ((x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]).transpose(2, 0, 1)[None].astype(np.float32)
    s = _model()
    out = s.run(None, {s.get_inputs()[0].name: x})[0][0, 0]
    out = (out - out.min()) / (out.max() - out.min() + 1e-6)
    return cv2.resize(out, size, interpolation=cv2.INTER_LINEAR)


def run(video: Path, out: Path, t0: float, t1: float, w: int, h: int, fps: int = 30, step: int = 3) -> Path:
    """mask cho đoạn nguồn [t0, t1] (giây), khung đã crop về w x h giống engine.Reader."""
    if out.exists(): return out
    import subprocess
    mw, mh = w // 4, h // 4
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-i", str(video), "-an", "-t", f"{t1 - t0 + 0.1:.3f}",
                          "-vf", f"scale={mw * 2}:{mh * 2}:force_original_aspect_ratio=increase,crop={mw * 2}:{mh * 2},fps={fps}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = int(round((t1 - t0) * fps)) + 1
    keys: dict = {}
    i = 0
    while i < n:
        b = p.stdout.read(mw * mh * 12)
        if len(b) < mw * mh * 12: break
        if i % step == 0 or i == n - 1:
            keys[i] = mask_of(np.frombuffer(b, np.uint8).reshape(mh * 2, mw * 2, 3), (mw, mh))
        i += 1
    p.kill()
    if not keys: raise RuntimeError(f"không đọc được frame {video} {t0}-{t1}")
    ks = sorted(keys)
    res = np.zeros((ks[-1] + 1, mh, mw), np.uint8)
    for a, b in zip(ks, ks[1:] + [ks[-1]]):
        for j in range(a, b + 1 if b == ks[-1] else b):
            k = 0 if b == a else (j - a) / (b - a)
            res[j] = np.clip((keys[a] * (1 - k) + keys[b] * k) * 255, 0, 255).astype(np.uint8)
    np.save(out, res)
    return out


def face_box(video: Path, ts: list[float], w: int, h: int, mirror: bool = False):
    """dò mặt (OpenCV YuNet, models/face_yunet.onnx) ở vài thời điểm, khung đã crop như engine → (cx, cy, fw, fh) tương đối, hoặc None."""
    import subprocess
    fm = MODEL.parent / "face_yunet.onnx"
    if not fm.exists(): return None
    sw, sh = w // 2, h // 2
    det = cv2.FaceDetectorYN.create(str(fm), "", (sw, sh), 0.7)
    boxes = []
    for t in ts:
        vf = f"scale={sw}:{sh}:force_original_aspect_ratio=increase,crop={sw}:{sh}" + (",hflip" if mirror else "")
        b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", str(video), "-frames:v", "1", "-vf", vf,
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        if len(b) < sw * sh * 3: continue
        g = np.frombuffer(b, np.uint8).reshape(sh, sw, 3)
        _, f = det.detect(cv2.cvtColor(g, cv2.COLOR_RGB2BGR))
        if f is not None and len(f):
            x, y, fw, fh = max(f, key=lambda r: r[2] * r[3])[:4]
            boxes.append(((x + fw / 2) / sw, (y + fh / 2) / sh, fw / sw, fh / sh))
    if not boxes: return None
    a = np.median(np.array(boxes), 0)
    return tuple(round(float(v), 3) for v in a)


def face_anchor(video: Path, t: float, w: int, h: int) -> tuple[float, float, float]:
    """-> (ax, ay, top) tương đối khung: tâm đầu người (để zoom/punch neo vào mặt) và mép trên của người."""
    import subprocess
    mw, mh = w // 4, h // 4
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1",
                        "-vf", f"scale={mw * 2}:{mh * 2}:force_original_aspect_ratio=increase,crop={mw * 2}:{mh * 2}",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    m = mask_of(np.frombuffer(b, np.uint8).reshape(mh * 2, mw * 2, 3), (mw, mh)) > 0.5
    if m.sum() < 50: return 0.5, 0.38, 0.2
    ys, xs = np.nonzero(m)
    top = ys.min() / mh
    head = m[: int(ys.min() + 0.16 * mh)]
    hy, hx = np.nonzero(head)
    ax = float(hx.mean() / mw) if len(hx) else float(xs.mean() / mw)
    ay = min(0.6, top + 0.09)
    return round(ax, 3), round(ay, 3), round(float(top), 3)
