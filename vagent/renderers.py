"""Scene renderers. Each returns a silent, house-format .mp4 of exactly `dur` seconds.

Scene types:
  manim     params.scene = TitleCard|Bullets|Formula|Process|BarChart_|Compare|Quote  (templates/manim/lecture_kit.py)
            or params.file + params.scene for your own Manim file
  remotion  params.composition = KineticTitle|StatReveal|LowerThirdDemo (templates/remotion), params.props
  image     params.path, params.motion = zoom_in|zoom_out|pan_left|pan_right|none   (Ken Burns)
  video     params.path, params.start, params.end?, params.fit = cover|contain  (footage clip)
  color     params.color  (plain background)
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from .common import FPS, TEMPLATES, VCODEC, atomic_out, commit, ffmpeg, normalize_video, run

CHROME_CANDIDATES = [
    os.environ.get("REMOTION_BROWSER", ""),
    "/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell",
]


def render_manim(p: dict, dur: float, w: int, h: int, out: Path, work: Path) -> Path:
    file = Path(p.get("file") or TEMPLATES / "manim" / "lecture_kit.py").resolve()
    scene = p.get("scene", "TitleCard")
    env = {**os.environ, "VAGENT_PARAMS": json.dumps(p, ensure_ascii=False), "VAGENT_DURATION": f"{dur:.3f}"}
    mdir = work / "manim"
    from .common import QUALITY, quality_key
    q = p.get("quality") or os.environ.get("VAGENT_MANIM_Q") or QUALITY[quality_key(None)]["manim"]  # l=nháp, m=720p, h=1080p, k=4K
    # Always pass the target aspect ratio; only the 'l' draft renders at half size for speed.
    rw, rh = (w // 2 // 2 * 2, h // 2 // 2 * 2) if q == "l" else (w, h)
    cmd = ["manim", "render", f"-q{q}", "-r", f"{rw},{rh}", "--fps", str(FPS), "--media_dir", str(mdir),
           "-o", out.stem, "--disable_caching", str(file), scene]
    import subprocess
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("Manim failed:\n" + "\n".join(r.stderr.splitlines()[-30:]))
    produced = sorted(mdir.rglob(out.stem + ".mp4"), key=lambda x: x.stat().st_mtime)[-1]
    return normalize_video(produced, out, w, h, dur)


def _chrome() -> str | None:
    import glob
    for c in CHROME_CANDIDATES + sorted(glob.glob("/opt/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell")):
        if c and Path(c).exists():
            return c
    return None


def render_remotion(p: dict, dur: float, w: int, h: int, out: Path, work: Path) -> Path:
    proj = Path(p.get("project") or TEMPLATES / "remotion").resolve()
    if not (proj / "node_modules").exists():
        run(["npm", "install", "--silent"], cwd=proj)
    # Bố cục Remotion thiết kế theo khung 1080p → giữ props theo khung gốc, đổi độ phân giải bằng --scale
    bw, bh = p.get("_base") or (w, h)
    scale = w / bw
    props = {**p.get("props", {}), "durationInFrames": round(dur * FPS), "width": bw, "height": bh}
    if p.get("voice_wav") and (props.get("presenter") or props.get("mascot")):
        props["voiceEnv"] = voice_envelope(Path(p["voice_wav"]), round(dur * FPS))
    if p.get("composition") == "UniScene":  # mascot Uni diễn: dựng trước từng khung nhân vật (vagent/uni)
        from .uni.scene import prepare
        env = voice_envelope(Path(p["voice_wav"]), round(dur * FPS)) if p.get("_text") and p.get("voice_wav") else None
        props = prepare(props, dur, bw, bh, p.get("_text", ""), p.get("_lead", .35), p.get("_speech", 0), env)
    pf = work / f"{out.stem}.props.json"
    pf.write_text(json.dumps(props, ensure_ascii=False))
    raw = work / f"{out.stem}.remotion.mp4"
    cmd = ["npx", "remotion", "render", "src/index.ts", p.get("composition", "KineticTitle"), str(raw),
           f"--props={pf}", "--log=error", "--concurrency=2"]
    if abs(scale - 1) > 1e-3:
        cmd.append(f"--scale={scale!r}")  # đủ chữ số để width×scale ra số nguyên
    if (c := _chrome()):
        cmd.append(f"--browser-executable={c}")
    run(cmd, cwd=proj)
    return normalize_video(raw, out, w, h, dur)


def voice_envelope(wav: Path, frames: int) -> list[float]:
    """Narration loudness per video frame (0..1), used to make the mascot 'talk'."""
    import numpy as np
    import soundfile as sf

    a, sr = sf.read(str(wav), dtype="float32")
    if a.ndim > 1:
        a = a.mean(axis=1)
    hop = sr / FPS
    env = np.array([np.sqrt(np.mean(a[int(i * hop):int((i + 1) * hop)] ** 2) + 1e-12) for i in range(frames)])
    if env.max() > 0:
        env = env / np.percentile(env[env > 0], 95)
    env = np.clip(env, 0, 1)
    return [round(float(x), 3) for x in env]


def render_image(p: dict, dur: float, w: int, h: int, out: Path, work: Path) -> Path:
    src = Path(p["path"])
    n = max(int(round(dur * FPS)), 1)
    motion = p.get("motion", "zoom_in")
    z = {"zoom_in": f"1+0.12*on/{n}", "zoom_out": f"1.12-0.12*on/{n}"}.get(motion, "1.08")
    x = {"pan_left": f"(iw-iw/zoom)*(1-on/{n})", "pan_right": f"(iw-iw/zoom)*on/{n}"}.get(motion, "iw/2-(iw/zoom/2)")
    y = "ih/2-(ih/zoom/2)"
    if motion == "none":
        vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},format=yuv420p,loop=-1:1,trim=duration={dur:.3f}"
    else:  # upscale first so zoompan doesn't jitter
        vf = (f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,crop={w*2}:{h*2},"
              f"zoompan=z='{z}':x='{x}':y='{y}':d={n}:s={w}x{h}:fps={FPS},format=yuv420p")
    tmp = atomic_out(out)
    ffmpeg("-framerate", str(FPS), "-i", str(src), "-vf", vf, "-frames:v", str(n), *VCODEC, str(tmp))
    return commit(tmp, out)


def render_video(p: dict, dur: float, w: int, h: int, out: Path, work: Path) -> Path:
    clip = work / f"{out.stem}.cut.mp4"
    args = ["-ss", str(p.get("start", 0)), "-i", str(p["path"]), "-t", f"{dur:.3f}", "-an", *VCODEC, str(clip)]
    ffmpeg(*args)
    return normalize_video(clip, out, w, h, dur, fit=p.get("fit", "cover"))


def render_color(p: dict, dur: float, w: int, h: int, out: Path, work: Path) -> Path:
    tmp = atomic_out(out)
    ffmpeg("-f", "lavfi", "-i", f"color=c={p.get('color', '0x0F172A')}:s={w}x{h}:r={FPS}", "-t", f"{dur:.3f}", *VCODEC, str(tmp))
    return commit(tmp, out)


RENDERERS = {"manim": render_manim, "remotion": render_remotion, "image": render_image,
             "video": render_video, "color": render_color}


def has_tool(t: str) -> bool:
    return shutil.which(t) is not None
