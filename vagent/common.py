"""Shared helpers: paths, formats, ffmpeg wrappers, encoder settings."""
from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = ASSETS / "fonts"
TEMPLATES = ROOT / "templates"

FPS = 30
FORMATS = {
    "landscape": (1920, 1080),  # YouTube, bài giảng
    "vertical": (1080, 1920),   # TikTok, Reels, Shorts
    "square": (1080, 1080),     # Feed
    "portrait": (1080, 1350),   # 4:5 Facebook/Instagram
}

# Chất lượng xuất (cạnh ngắn của khung; FORMATS là mức 1080p gốc).
#   preview: 720p, mã hoá nhanh, file nhẹ — để duyệt trước, KHÔNG giao khách
#   720p   : bản nháp gửi duyệt nhanh · 1080p (mặc định): đăng MXH, quảng cáo · 4k: khi thật sự cần (lâu, nặng)
QUALITY = {
    "preview": {"short": 720, "crf": "26", "preset": "veryfast", "manim": "m", "suffix": "_preview"},
    "720p": {"short": 720, "crf": "20", "preset": "veryfast", "manim": "m", "suffix": "_720p"},
    "1080p": {"short": 1080, "crf": "18", "preset": "veryfast", "manim": "h", "suffix": ""},
    "4k": {"short": 2160, "crf": "18", "preset": "veryfast", "manim": "k", "suffix": "_4k"},
}
QUALITY_ALIASES = {"xem": "preview", "xemtruoc": "preview", "720": "720p", "1080": "1080p", "fhd": "1080p",
                   "2160p": "4k", "4K": "4k", "uhd": "4k"}

# Every scene file is encoded with exactly these settings so concat -c copy works.
# (set_quality() đổi tại chỗ để các module đã import VCODEC dùng đúng mức)
VCODEC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS)]
ACODEC = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]


def quality_key(q: str | None) -> str:
    q = str(q or os.environ.get("VAGENT_QUALITY") or "1080p").strip()
    q = QUALITY_ALIASES.get(q, QUALITY_ALIASES.get(q.lower(), q.lower()))
    if q not in QUALITY:
        raise SystemExit(f"Chất lượng '{q}' không có. Chọn: {', '.join(QUALITY)}")
    return q


def set_quality(q: str | None) -> dict:
    """Đặt mức mã hoá cho cả tiến trình (VCODEC đổi tại chỗ). Trả về cấu hình mức đó."""
    k = quality_key(q)
    c = QUALITY[k]
    VCODEC[:] = ["-c:v", "libx264", "-preset", c["preset"], "-crf", c["crf"], "-pix_fmt", "yuv420p", "-r", str(FPS)]
    os.environ["VAGENT_QUALITY"] = k
    os.environ["VAGENT_CRF"], os.environ["VAGENT_PRESET"] = c["crf"], c["preset"]
    return {"key": k, **c}


def scaled(w: int, h: int, q: str | None) -> tuple[int, int]:
    """Khung 1080p gốc → khung của mức chất lượng (giữ tỉ lệ, số chẵn)."""
    k = QUALITY[quality_key(q)]["short"] / min(w, h)
    return int(round(w * k / 2)) * 2, int(round(h * k / 2)) * 2


def run(cmd: list[str], cwd: str | Path | None = None, quiet: bool = True) -> subprocess.CompletedProcess:
    """Run a command; raise with stderr tail on failure."""
    p = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True)
    if p.returncode != 0:
        tail = "\n".join((p.stderr or p.stdout).splitlines()[-25:])
        raise RuntimeError(f"Command failed ({p.returncode}): {' '.join(map(str, cmd))[:300]}\n{tail}")
    if not quiet:
        print(p.stdout)
    return p


def ffmpeg(*args: str) -> None:
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args])


def probe_duration(path: str | Path) -> float:
    p = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)])
    return float(json.loads(p.stdout)["format"]["duration"])


def frame_align(seconds: float) -> float:
    """Round a duration up to a whole number of frames."""
    return math.ceil(seconds * FPS - 1e-6) / FPS


def atomic_out(final: Path) -> Path:
    """Temporary path that still ends in .mp4 (renamed after success)."""
    return final.with_name(final.stem + ".tmp" + final.suffix)


def commit(tmp: Path, final: Path) -> Path:
    os.replace(tmp, final)
    return final


def normalize_video(src: Path, dst: Path, w: int, h: int, duration: float, fit: str = "cover") -> Path:
    """Re-encode any clip to the house format, exact duration (freezes last frame if short)."""
    if fit == "cover":
        vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
    else:  # contain with dark pad
        vf = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x0f172a"
    vf += f",fps={FPS},setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration={duration + 1:.3f}"
    tmp = atomic_out(dst)
    ffmpeg("-i", str(src), "-vf", vf, "-t", f"{duration:.3f}", "-an", *VCODEC, str(tmp))
    return commit(tmp, dst)


def which(name: str) -> bool:
    return shutil.which(name) is not None
