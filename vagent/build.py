"""Build a whole video from a project.yaml.

  python -m vagent.build projects/demo/project.yaml            # full render
  python -m vagent.build projects/demo/project.yaml --only s2  # re-render one scene, reuse the rest
  VAGENT_TTS=espeak VAGENT_MANIM_Q=l python -m vagent.build ...  # fast offline draft

Pipeline per scene:  narration -> TTS wav -> duration -> visuals rendered to that duration
Then:  concat scenes (-c copy) -> narration track -> music duck + SFX + loudnorm -> mux -> captions -> QC
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import yaml

from . import audio, captions, qc
from .common import ACODEC, FORMATS, ROOT, ffmpeg, frame_align, probe_duration
from .renderers import RENDERERS
from .tts import synthesize


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def resolve(base: Path, p: str | None) -> Path | None:
    if not p:
        return None
    q = Path(p)
    for cand in (q, base / q, ROOT / q):
        if cand.exists():
            return cand.resolve()
    return q


def build(spec_path: Path, only: set[str] | None = None) -> Path:
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    base = spec_path.parent
    w, h = FORMATS[spec.get("format", "landscape")]
    work = base / "build"
    work.mkdir(exist_ok=True)
    voice = spec.get("voice", {})
    lead, tail = spec.get("lead", 0.35), spec.get("tail", 0.6)

    scene_files, wavs, cues, sfx = [], [], [], []
    t0 = 0.0
    manifest = []
    for i, sc in enumerate(spec["scenes"]):
        sid = sc.get("id", f"s{i+1:02d}")
        typ = sc.get("type", "manim")
        p = dict(sc.get("params", {}))
        for k in ("path", "file", "project"):
            if k in p:
                p[k] = str(resolve(base, p[k]))
        text = (sc.get("narration") or "").strip()
        raw_wav = work / f"{sid}.voice.wav"
        seg_wav = work / f"{sid}.seg.wav"
        vid = work / f"{sid}.mp4"
        redo = only is None or sid in only

        # 1) audio + duration
        if text:
            if redo or not raw_wav.exists():
                if sc.get("audio"):
                    synthesize(text, raw_wav, {"engine": "file", "path": str(resolve(base, sc["audio"]))})
                    eng = "file"
                else:
                    eng = synthesize(text, raw_wav, {**voice, **sc.get("voice", {})})
                log(f"{sid}: voice ({eng}) {probe_duration(raw_wav):.2f}s")
            speech = probe_duration(raw_wav)
            dur = frame_align(max(sc.get("min_duration", 0), lead + speech + tail))
            audio.pad_to(raw_wav, seg_wav, lead, dur)
        elif typ == "video" and p.get("keep_audio"):
            d = sc.get("duration") or (p.get("end", 0) - p.get("start", 0))
            dur = frame_align(d)
            ffmpeg("-ss", str(p.get("start", 0)), "-i", p["path"], "-t", f"{dur:.3f}", "-vn",
                   "-af", "apad", "-ar", "48000", "-ac", "2", str(seg_wav))
            speech = 0
        else:
            dur = frame_align(sc.get("duration", 3))
            audio.silence(seg_wav, dur)
            speech = 0

        # 2) visuals
        if redo or not vid.exists():
            log(f"{sid}: render {typ} {dur:.2f}s")
            RENDERERS[typ](p, dur, w, h, vid, work)
        scene_files.append(vid)
        wavs.append(seg_wav)

        # 3) captions
        if text and spec.get("captions", True):
            if spec.get("caption_mode", "auto") in ("auto", "whisper"):
                try:
                    cues += captions.whisper_cues(raw_wav, offset=t0 + lead, lang=voice.get("lang", "vi"))
                except Exception as e:  # noqa: BLE001
                    if spec.get("caption_mode") == "whisper":
                        raise
                    log(f"{sid}: whisper unavailable ({str(e)[:60]}...), using text-timed captions")
                    spec["caption_mode"] = "text"
                    cues += captions.proportional_cues(text, t0 + lead, t0 + lead + speech)
            else:
                cues += captions.proportional_cues(text, t0 + lead, t0 + lead + speech)

        # 4) sfx cues
        for s in sc.get("sfx", []):
            f = resolve(base, s["file"]) if "/" in s["file"] else ROOT / "assets" / "sfx" / f"{s['file']}.mp3"
            sfx.append((t0 + s.get("at", 0), f, s.get("gain", 0)))
        manifest.append({"id": sid, "type": typ, "start": round(t0, 3), "duration": dur})
        t0 += dur

    # concat video
    lst = work / "scenes.txt"
    lst.write_text("".join(f"file '{f.resolve()}'\n" for f in scene_files))
    picture = work / "picture.mp4"
    ffmpeg("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(picture))
    log(f"picture: {probe_duration(picture):.2f}s")

    # audio
    narr = audio.concat_wavs(wavs, work / "narration.wav")
    mus = spec.get("music")
    mix = audio.final_mix(narr, work / "mix.wav",
                          music=resolve(base, mus["path"]) if mus else None,
                          music_db=(mus or {}).get("gain", -20), sfx=sfx, lufs=spec.get("lufs", -16))

    out_dir = base / "output"
    out_dir.mkdir(exist_ok=True)
    name = spec.get("output", "final")
    muxed = work / "muxed.mp4"
    ffmpeg("-i", str(picture), "-i", str(mix), "-map", "0:v", "-map", "1:a", "-c:v", "copy", *ACODEC,
           "-shortest", "-movflags", "+faststart", str(muxed))

    final = out_dir / f"{name}.mp4"
    if cues:
        captions.write_srt(cues, out_dir / f"{name}.srt")
        ass = captions.write_ass(cues, work / "captions.ass", w, h, spec.get("caption_style", "clean"))
        if spec.get("burn_captions", True):
            tmp = out_dir / f"{name}.tmp.mp4"
            captions.burn(muxed, ass, tmp)
            tmp.replace(final)
        else:
            muxed.replace(final)
    else:
        muxed.replace(final)

    (work / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    report = qc.check(final, out_dir / f"{name}_contact.jpg")
    log(f"DONE -> {final}  {report}")
    return final


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--only", help="comma-separated scene ids to re-render")
    a = ap.parse_args(argv)
    build(Path(a.spec).resolve(), set(a.only.split(",")) if a.only else None)


if __name__ == "__main__":
    sys.exit(main())
