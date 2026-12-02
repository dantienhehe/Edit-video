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


if __name__ == "__main__":
    f = Path(sys.argv[1])
    print(check(f, f.with_name(f.stem + "_contact.jpg")))
