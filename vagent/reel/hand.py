"""Bám tay người nói (MediaPipe HandLandmarker, CPU) → điểm neo từng frame cho hiệu ứng "chữ theo tay" (`follow: hand`).

Tính ~15 fps rồi nội suy và làm mượt; lưu .npy float32 (n, 3) = (x, y, độ tin cậy) trong toạ độ khung đã crop
về W x H giống engine.Reader. Model: models/hand_landmarker.task (setup/download_models.sh).
follow: hand (tay rõ nhất, bám liên tục) · hand_l / hand_r (tay bên trái / phải khung hình).
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

MODEL = Path(__file__).resolve().parents[2] / "models" / "hand_landmarker.task"
_det = None


def available() -> bool:
    if not MODEL.exists(): return False
    try:
        import mediapipe  # noqa: F401
        return True
    except ImportError:
        return False


def _detector():
    global _det
    if _det is None:
        import mediapipe as mp  # type: ignore
        from mediapipe.tasks.python import BaseOptions, vision  # type: ignore
        _det = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(MODEL)), running_mode=vision.RunningMode.IMAGE,
            num_hands=2, min_hand_detection_confidence=0.35, min_hand_presence_confidence=0.35))
        _det._mp = mp
        import atexit
        atexit.register(_close)
    return _det


def _close():
    """đóng detector trước khi Python dọn dẹp (tránh lỗi rác 'NoneType' từ __del__ của MediaPipe lúc thoát)."""
    global _det
    if _det is not None:
        try: _det.close()
        except Exception: pass
        try: type(_det).__del__ = lambda self: None  # đã đóng; bỏ lần đóng thứ hai lúc dọn dẹp
        except Exception: pass
        _det = None


def _palm(lms) -> tuple[float, float]:
    """tâm bàn tay = trung bình cổ tay + gốc 4 ngón (0, 5, 9, 13, 17), tỉ lệ 0..1."""
    idx = (0, 5, 9, 13, 17)
    return float(np.mean([lms[i].x for i in idx])), float(np.mean([lms[i].y for i in idx]))


def run(video: Path, out: Path, t0: float, t1: float, w: int, h: int, fps: int = 30, step: int = 2, side: str = "") -> Path:
    if out.exists(): return out
    det = _detector(); mp = det._mp
    sw, sh = w // 2, h // 2
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-i", str(video), "-an", "-t", f"{t1 - t0 + 0.1:.3f}",
                          "-vf", f"scale={sw}:{sh}:force_original_aspect_ratio=increase,crop={sw}:{sh},fps={fps}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = int(round((t1 - t0) * fps)) + 1
    keys: dict[int, tuple[float, float, float]] = {}
    prev, prev_i = None, -999
    for i in range(n):
        b = p.stdout.read(sw * sh * 3)
        if len(b) < sw * sh * 3: break
        if i % step and i != n - 1: continue
        img = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.frombuffer(b, np.uint8).reshape(sh, sw, 3).copy())
        res = det.detect(img)
        cands = []
        for lms, hd in zip(res.hand_landmarks, res.handedness):
            x, y = _palm(lms)
            if side == "l" and x > 0.55: continue
            if side == "r" and x < 0.45: continue
            score = hd[0].score
            if prev is not None:  # ưu tiên tay đang bám (liên tục), tránh nhảy qua lại giữa hai tay
                score -= 2.5 * float(np.hypot(x - prev[0], y - prev[1]))
            cands.append((score, x, y, hd[0].score))
        if cands:
            _, x, y, c = max(cands)
            # tay đang bám vừa khuất (< 0,6 s) mà chỉ thấy tay kia ở xa → giữ chỗ cũ, không nhảy sang
            if prev is not None and np.hypot(x - prev[0], y - prev[1]) > 0.14 and i - prev_i < 0.6 * fps: continue
            keys[i] = (x * w, y * h, c); prev, prev_i = (x, y), i
    p.kill()
    res = np.zeros((n, 3), np.float32)
    if keys:
        ks = sorted(keys)
        arr = np.array([keys[k] for k in ks], np.float32)
        for j in range(3):
            res[:, j] = np.interp(np.arange(n), ks, arr[:, j])
        # khoảng mất dấu dài (> 0,4 s) → độ tin cậy 0 để engine giữ vị trí cũ
        for a, b in zip(ks, ks[1:]):
            if b - a > 0.4 * fps: res[a + 1:b, 2] = 0
        res[:ks[0], 2] = 0; res[ks[-1] + 1:, 2] = 0
        # làm mượt 2 chiều (bỏ rung tay nhỏ, giữ nhịp cử chỉ)
        k = max(3, fps // 6) | 1
        ker = np.hanning(k + 2)[1:-1]; ker /= ker.sum()
        for j in (0, 1):
            pad = np.pad(res[:, j], (k // 2, k // 2), mode="edge")
            res[:, j] = np.convolve(pad, ker, mode="valid")
    out.parent.mkdir(parents=True, exist_ok=True)
    np.save(out, res)
    return out
