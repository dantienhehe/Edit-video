"""Build a whole video from a project.yaml.

  python -m vagent.build projects/demo/project.yaml            # full render
  python -m vagent.build projects/demo/project.yaml --only s2  # re-render one scene, reuse the rest
  VAGENT_TTS=piper VAGENT_MANIM_Q=l python -m vagent.build ...  # fast offline draft

Pipeline per scene:  narration -> TTS wav -> duration -> visuals rendered to that duration
Then:  concat scenes (-c copy) -> narration track -> music (generated or file) duck + SFX + loudnorm -> mux
       -> brand logo watermark + captions (one encode) -> QC

Brand:  `brand: unigroup` (+ optional `sub_brand: uniwrite`) applies brands/<brand>/brand.yaml:
        theme colours + font to every Manim/Remotion scene, sub-brand logo, mascot shorthand, caption colours,
        TTS pronunciations. Only palette colours are allowed; the build warns about any other hex colour.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import yaml

from . import audio, brand as brandmod, captions, qc
from .common import ACODEC, FORMATS, ROOT, TEMPLATES, ffmpeg, frame_align, probe_duration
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


def brand_scene_params(b, typ: str, p: dict) -> dict:
    """Inject brand theme / logo / mascot paths into a scene's params."""
    if not b:
        return p
    if typ == "manim":
        p["theme"] = {**b.theme, **p.get("theme", {})}
    if typ == "remotion":
        props = p.setdefault("props", {})
        props["theme"] = {**b.theme, **props.get("theme", {})}
        if b.logo and "logo" not in props:
            props["logo"] = f"brands/{b.key}/{b.logo.relative_to(b.dir).as_posix()}"
        for k in ("mascot", "presenter"):
            v = props.get(k)
            if v and "/" not in v:  # shorthand: "thinking" -> brands/unigroup/mascot/thinking_question.png
                props[k] = f"brands/{b.key}/{b.mascot(v).relative_to(b.dir).as_posix()}"
        if props.get("photo") == "key_visual":
            props["photo"] = f"brands/{b.key}/{b.data['people']['key_visual']}"
        for k in ("contact",):
            if props.get(k) == "auto":
                props[k] = b.sub_data.get("contact", "")
    return p


def load_env() -> None:
    """Read KEY=VALUE lines from .env at the repo root (API keys for ElevenLabs / FPT.AI / OpenAI)."""
    import os
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                if v.strip():
                    os.environ.setdefault(k.strip(), v.strip().strip('"'))


def build(spec_path: Path, only: set[str] | None = None) -> Path:
    load_env()
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    base = spec_path.parent
    w, h = FORMATS[spec.get("format", "landscape")]
    work = base / "build"
    work.mkdir(exist_ok=True)
    voice = spec.get("voice", {})
    lead, tail = spec.get("lead", 0.35), spec.get("tail", 0.6)

    narr_all = " ".join(s.get("narration", "") or "" for s in spec["scenes"])
    b = brandmod.load(spec.get("brand"), spec.get("sub_brand"), spec.get("title", ""), narr_all)
    if b:
        log(f"brand: {b.data['name']} / {b.sub}  logo={b.logo.name if b.logo else '-'}")
        brandmod.sync_to_remotion(b, TEMPLATES / "remotion")
        brandmod.install_fonts(b)
        off = b.check_colors(spec_path.read_text(encoding="utf-8"))
        if off:
            log(f"WARNING: colours outside the brand palette in project.yaml: {', '.join(off)}")
    pron = {**(b.pronunciations if b else {}), **(spec.get("pronunciations") or {})}
    if b:
        b.theme.update(spec.get("theme", {}))
    transition = spec.get("transition")  # "wipe": brand-stripe wipe between Remotion scenes + auto whoosh

    scene_files, wavs, cues, sfx = [], [], [], []
    t0 = 0.0
    manifest = []
    cap_mode = spec.get("caption_mode", "auto")
    for i, sc in enumerate(spec["scenes"]):
        sid = sc.get("id", f"s{i+1:02d}")
        typ = sc.get("type", "manim")
        p = dict(sc.get("params", {}))
        for k in ("path", "file", "project"):
            if k in p:
                p[k] = str(resolve(base, p[k]))
        p = brand_scene_params(b, typ, p)
        if typ == "remotion" and transition:
            n = len(spec["scenes"])
            mode = "wipe" if 0 < i < n - 1 else ("wipe-out" if i == 0 else "wipe-in")
            p["props"]["theme"] = {**p["props"].get("theme", {}), "transition": mode}
        text = (sc.get("narration") or "").strip()
        raw_wav = work / f"{sid}.voice.wav"
        seg_wav = work / f"{sid}.seg.wav"
        vid = work / f"{sid}.mp4"
        redo = only is None or sid in only

        # 1) audio + duration
        speech = 0.0
        if text:
            if redo or not raw_wav.exists():
                vdir = (base / voice["dir"]) if voice.get("engine") == "files" else None
                vfile = next((f for f in (vdir.glob(f"{sid}.*") if vdir and vdir.exists() else []) if f.suffix in (".mp3", ".wav", ".m4a", ".ogg")), None)
                if sc.get("audio"):
                    eng = synthesize(text, raw_wav, {"engine": "file", "path": str(resolve(base, sc["audio"]))})
                elif vfile:
                    eng = synthesize(text, raw_wav, {"engine": "file", "path": str(vfile)})
                elif voice.get("engine") == "files":
                    raise SystemExit(f"Thiếu file giọng cho cảnh '{sid}': đặt {voice['dir']}/{sid}.mp3 (xem script_for_voice.txt)")
                else:
                    eng = synthesize(text, raw_wav, {**voice, **sc.get("voice", {})}, pronunciations=pron)
                log(f"{sid}: voice ({eng}) {probe_duration(raw_wav):.2f}s")
            speech = probe_duration(raw_wav)
            dur = frame_align(max(sc.get("min_duration", 0), lead + speech + tail))
            audio.pad_to(raw_wav, seg_wav, lead, dur)
        elif typ == "video" and p.get("keep_audio"):
            d = sc.get("duration") or (p.get("end", 0) - p.get("start", 0))
            dur = frame_align(d)
            ffmpeg("-ss", str(p.get("start", 0)), "-i", p["path"], "-t", f"{dur:.3f}", "-vn",
                   "-af", "apad", "-ar", "48000", "-ac", "2", str(seg_wav))
        else:
            dur = frame_align(sc.get("duration", 3))
            audio.silence(seg_wav, dur)

        # 2) visuals
        if typ == "remotion":
            p["voice_wav"] = str(seg_wav)
        if redo or not vid.exists():
            log(f"{sid}: render {typ}{'/' + str(p.get('composition') or p.get('scene') or '') } {dur:.2f}s")
            RENDERERS[typ](p, dur, w, h, vid, work)
        scene_files.append(vid)
        wavs.append(seg_wav)

        # 3) captions: offline ASR alignment -> Whisper -> text-proportional
        if text and spec.get("captions", True):
            got = None
            if cap_mode in ("auto", "asr") and captions.ASR_DIR.exists():
                try:
                    got = captions.aligned_cues(text, raw_wav, t0 + lead, speech)
                except Exception as e:  # noqa: BLE001
                    log(f"{sid}: ASR alignment failed ({str(e)[:60]})")
            if got is None and cap_mode in ("auto", "whisper"):
                try:
                    got = captions.whisper_cues(raw_wav, offset=t0 + lead, lang=voice.get("lang", "vi"))
                except Exception:  # noqa: BLE001
                    cap_mode = "text" if cap_mode == "auto" else cap_mode
            cues += got or captions.proportional_cues(text, t0 + lead, t0 + lead + speech)

        # 4) sfx cues (name from assets/sfx, or a path)
        for s in sc.get("sfx", []):
            f = resolve(base, s["file"]) if "/" in s["file"] else ROOT / "assets" / "sfx" / f"{s['file']}.mp3"
            sfx.append((t0 + s.get("at", 0), f, s.get("gain", 0)))
        if transition and i < len(spec["scenes"]) - 1:
            sfx.append((t0 + dur - 0.45, ROOT / "assets" / "sfx" / f"{spec.get('transition_sfx', 'swoosh_fast')}.mp3", spec.get("transition_gain", -6)))
        manifest.append({"id": sid, "type": typ, "start": round(t0, 3), "duration": dur})
        t0 += dur

    # concat video
    lst = work / "scenes.txt"
    lst.write_text("".join(f"file '{f.resolve()}'\n" for f in scene_files))
    picture = work / "picture.mp4"
    ffmpeg("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(picture))
    log(f"picture: {probe_duration(picture):.2f}s")

    # audio: music bed generated to length (style) or from a file (path)
    narr = audio.concat_wavs(wavs, work / "narration.wav")
    mus = spec.get("music")
    music_file = None
    if mus and mus.get("style"):
        from .music import bed
        music_file = work / f"music_{mus['style']}.wav"
        if not music_file.exists() or probe_duration(music_file) < t0:
            bed(mus["style"], t0 + 3, music_file, seed=mus.get("seed", 7))
            log(f"music: generated '{mus['style']}' {probe_duration(music_file):.1f}s")
    elif mus and mus.get("path"):
        music_file = resolve(base, mus["path"])
    mix = audio.final_mix(narr, work / "mix.wav", music=music_file, music_db=(mus or {}).get("gain", -20),
                          sfx=sfx, lufs=spec.get("lufs", -16))

    out_dir = base / "output"
    out_dir.mkdir(exist_ok=True)
    name = spec.get("output", "final")
    muxed = work / "muxed.mp4"
    ffmpeg("-i", str(picture), "-i", str(mix), "-map", "0:v", "-map", "1:a", "-c:v", "copy", *ACODEC,
           "-shortest", "-movflags", "+faststart", str(muxed))

    final = out_dir / f"{name}.mp4"
    ass = None
    if cues:
        captions.write_srt(cues, out_dir / f"{name}.srt")
        cap_colors = b.data.get("captions") if b else None
        ass = captions.write_ass(cues, work / "captions.ass", w, h, spec.get("caption_style", "brand" if b else "clean"),
                                 font=(b.font if b else "Be Vietnam Pro"), colors=cap_colors)
        if not spec.get("burn_captions", True):
            ass = None
    wm = (b.data.get("watermark", {}) if b else {})
    logo = b.logo if (b and wm.get("enabled", True) and spec.get("watermark", True)) else None
    if ass or logo:
        tmp = out_dir / f"{name}.tmp.mp4"
        captions.burn(muxed, ass, tmp, fonts_dirs=[b.fonts_dir] if b else None, logo=logo,
                      logo_pos=wm.get("position", "tr"), logo_ratio=wm.get("width_ratio", 0.09),
                      logo_opacity=wm.get("opacity", 0.9))
        tmp.replace(final)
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
