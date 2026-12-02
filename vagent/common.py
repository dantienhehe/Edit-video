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

# Every scene file is encoded with exactly these settings so concat -c copy works.
VCODEC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS)]
ACODEC = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]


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
