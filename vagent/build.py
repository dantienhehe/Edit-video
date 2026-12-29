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
from .common import ACODEC, FORMATS, ROOT, TEMPLATES, ffmpeg, frame_align, probe_duration, scaled, set_quality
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


STYLES = ROOT / "styles"
RECIPES = ROOT / "recipes"
CACHE = ROOT / ".cache"


def _hash(*parts) -> str:
    import hashlib
    h = hashlib.sha256()
    for x in parts:
        h.update(json.dumps(x, sort_keys=True, ensure_ascii=False, default=str).encode())
    return h.hexdigest()[:16]


def _tree_hash(*dirs: Path) -> str:
    """Hash of template sources, so editing a composition re-renders the scenes that use it."""
    import hashlib
    h = hashlib.sha256()
    for d in dirs:
        for f in sorted(Path(d).rglob("*")):
            if f.is_file() and f.suffix in (".tsx", ".ts", ".py") and "node_modules" not in f.parts:
                h.update(f.read_bytes())
    return h.hexdigest()[:16]


def load_spec(spec_path: Path) -> dict:
    """project.yaml merged over its recipe and style:  style.defaults < recipe.defaults < project.yaml."""
    from .brand import deep_merge
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    recipe = {}
    if spec.get("recipe"):
        recipe = yaml.safe_load((RECIPES / f"{spec['recipe']}.yaml").read_text(encoding="utf-8"))
    style_name = spec.get("style") or recipe.get("style")
    style = yaml.safe_load((STYLES / f"{style_name}.yaml").read_text(encoding="utf-8")) if style_name else {}
    merged = deep_merge(deep_merge(style.get("defaults", {}), recipe.get("defaults", {})), spec)
    if not merged.get("brand") and recipe.get("brand"):
        merged["brand"] = recipe["brand"]
    merged["_style_theme"] = style.get("theme", {})
    merged["_recipe"] = recipe
    return merged


def check_todo(spec: dict) -> None:
    left = [sc.get("id", "?") for sc in spec["scenes"] if "TODO" in json.dumps(sc, ensure_ascii=False)]
    if left:
        raise SystemExit(f"Còn TODO trong các cảnh: {', '.join(left)} — điền lời dẫn/props trước khi build.")


TRANSITION_SFX = {"wipe": "swoosh_fast", "slide": "swoosh_fast", "whip": "whoosh", "zoom": "whoosh_low",
                  "flash": "impact", "glitch": "click", "iris": "whoosh_low", "fade": "page_turn"}


def scene_transition(spec: dict, i: int) -> str | None:
    """Transition OUT of scene i (into i+1): the scene's own `transition`, else the project default."""
    sc = spec["scenes"][i]
    t = sc.get("transition", spec.get("transition"))
    if not t or t == "none":
        return None
    return t if isinstance(t, str) else "wipe"


def resolve_theme(brand_theme: dict, *layers: dict) -> dict:
    """Merge theme layers; values like '$bg_warm' point at the brand theme's roles (styles never carry hex)."""
    t = dict(brand_theme)
    for layer in layers:
        for k, v in (layer or {}).items():
            t[k] = brand_theme.get(v[1:], v) if isinstance(v, str) and v.startswith("$") else v
    return t


def build(spec_path: Path, only: set[str] | None = None, force: bool = False, jobs: int | None = None,
          quality: str | None = None) -> Path:
    import os
    from concurrent.futures import ThreadPoolExecutor

    load_env()
    spec = load_spec(spec_path)
    check_todo(spec)
    base = spec_path.parent
    qc_ = set_quality(quality or spec.get("quality"))
    bw, bh = FORMATS[spec.get("format", "landscape")]
    w, h = scaled(bw, bh, qc_["key"])
    # mỗi mức chất lượng một thư mục cảnh riêng (1080p giữ "build/" như cũ để archive/restore không đổi);
    # giọng + phụ đề dùng chung cache → bản xem trước và bản cuối khớp từng khung thời gian
    work = base / ("build" if qc_["key"] == "1080p" else f"build-{qc_['key']}")
    work.mkdir(exist_ok=True)
    (CACHE / "tts").mkdir(parents=True, exist_ok=True)
    lead, tail = spec.get("lead", 0.35), spec.get("tail", 0.6)

    narr_all = " ".join(s.get("narration", "") or "" for s in spec["scenes"])
    b = brandmod.load(spec.get("brand"), spec.get("sub_brand"), spec.get("title", ""), narr_all)
    sv = spec.get("voice") or {}
    if isinstance(sv, str):
        sv = {"preset": sv}
    if sv.get("preset"):  # thư viện giọng: voices/<key>.yaml
        vp = Path(__file__).resolve().parent.parent / "voices" / f"{sv['preset']}.yaml"
        if not vp.exists():
            raise SystemExit(f"Không có giọng '{sv['preset']}' trong voices/")
        lib = yaml.safe_load(vp.read_text()) or {}
        lib.pop("name", None); lib.pop("script_tips", None)
        sv = {**lib, **{k: v for k, v in sv.items() if k != "preset"}}
    voice = {**brandmod.brand_voice(b), **sv}
    if b:
        log(f"brand: {b.data['name']} / {b.sub}  logo={b.logo.name if b.logo else '-'}  style={spec.get('style') or spec['_recipe'].get('style', '-')}")
        brandmod.sync_to_remotion(b, TEMPLATES / "remotion")
        brandmod.install_fonts(b)
        off = b.check_colors(spec_path.read_text(encoding="utf-8"))
        if off:
            log(f"WARNING: colours outside the brand palette in project.yaml: {', '.join(off)}")
        b.theme = resolve_theme(b.theme, spec["_style_theme"], spec.get("theme", {}))
    pron = {**(b.pronunciations if b else {}), **(spec.get("pronunciations") or {})}
    transition = spec.get("transition")
    tpl_hash = {"remotion": _tree_hash(TEMPLATES / "remotion" / "src"), "manim": _tree_hash(TEMPLATES / "manim")}

    # ---- phase A (sequential): voice, durations, scene params ----
    plan, wavs, cues, sfx = [], [], [], []
    tts_keys: dict[str, str] = {}
    t0 = 0.0
    cap_mode = spec.get("caption_mode", "auto")
    n = len(spec["scenes"])
    for i, sc in enumerate(spec["scenes"]):
        sid = sc.get("id", f"s{i+1:02d}")
        typ = sc.get("type", "manim")
        p = dict(sc.get("params", {}))
        for k in ("path", "file", "project"):
            if k in p:
                p[k] = str(resolve(base, p[k]))
        p = brand_scene_params(b, typ, p)
        if typ == "remotion":
            cine = {}
            outk, ink = scene_transition(spec, i), (scene_transition(spec, i - 1) if i > 0 else None)
            if outk or ink:
                cine["transition"] = f"{ink or 'none'}>{(outk if i < n - 1 else None) or 'none'}"
            for k in ("camera", "look", "typo"):   # cinematic layer: project default, scene override
                v = sc.get(k, spec.get(k))
                if v:
                    cine[k] = v
            if cine:
                p["props"]["theme"] = {**p["props"].get("theme", {}), **cine}
        text = (sc.get("narration") or "").strip()
        raw_wav, seg_wav, vid = work / f"{sid}.voice.wav", work / f"{sid}.seg.wav", work / f"{sid}.mp4"

        speech = 0.0
        if text:
            v = {**voice, **sc.get("voice", {})}
            vdir = (base / v["dir"]) if v.get("engine") == "files" else None
            vfile = next((f for f in (vdir.glob(f"{sid}.*") if vdir and vdir.exists() else [])
                          if f.suffix in (".mp3", ".wav", ".m4a", ".ogg")), None)
            src = sc.get("audio") and resolve(base, sc["audio"]) or vfile
            key = _hash("tts", text, v, pron, str(src) if src else None,
                        src.stat().st_mtime if src else None, os.environ.get("VAGENT_TTS"))
            cached = CACHE / "tts" / f"{key}.wav"
            tts_keys[sid] = key
            if cached.exists() and not force and not (only and sid in only):
                import shutil
                shutil.copy(cached, raw_wav)
            else:
                if src:
                    eng = synthesize(text, raw_wav, {"engine": "file", "path": str(src)})
                elif v.get("engine") == "files":
                    raise SystemExit(f"Thiếu file giọng cho cảnh '{sid}': đặt {v['dir']}/{sid}.mp3 (xem script_for_voice.txt)")
                else:
                    eng = synthesize(text, raw_wav, v, pronunciations=pron)
                import shutil
                shutil.copy(raw_wav, cached)
                log(f"{sid}: voice ({eng}) {probe_duration(raw_wav):.2f}s")
            speech = probe_duration(raw_wav)
            dur = frame_align(max(sc.get("min_duration", 0), lead + speech + tail))
            audio.pad_to(raw_wav, seg_wav, lead, dur)
        elif typ == "video" and p.get("keep_audio"):
            dur = frame_align(sc.get("duration") or (p.get("end", 0) - p.get("start", 0)))
            ffmpeg("-ss", str(p.get("start", 0)), "-i", p["path"], "-t", f"{dur:.3f}", "-vn",
                   "-af", "apad", "-ar", "48000", "-ac", "2", str(seg_wav))
        else:
            dur = frame_align(sc.get("duration", 3))
            audio.silence(seg_wav, dur)

        if typ == "remotion":
            p["voice_wav"] = str(seg_wav)
            p["_base"] = [bw, bh]
            if p.get("composition") == "UniScene":
                p.update(_text=text, _lead=lead, _speech=round(speech, 3))
        scene_key = _hash("scene", typ, {k: v for k, v in p.items() if k != "voice_wav"}, dur, w, h,
                          tpl_hash.get(typ), open(seg_wav, "rb").read() if typ == "remotion" else None)
        stale = force or (only is not None and sid in only) or not vid.exists() or \
            (work / f"{sid}.key").read_text() != scene_key if (work / f"{sid}.key").exists() else True
        plan.append({"sid": sid, "typ": typ, "p": p, "dur": dur, "vid": vid, "key": scene_key, "stale": stale})
        wavs.append(seg_wav)

        if text and spec.get("captions", True):
            got = None
            ck = CACHE / "cues" / f"{_hash('cues', text, open(raw_wav, 'rb').read(), lead)}.json"
            if ck.exists() and not force:
                got = [(a + t0, b_ + t0, c) for a, b_, c in json.loads(ck.read_text())]
            if got is None and cap_mode in ("auto", "asr") and captions.ASR_DIR.exists():
                try:
                    got = captions.aligned_cues(text, raw_wav, t0 + lead, speech)
                except Exception as e:  # noqa: BLE001
                    log(f"{sid}: ASR alignment failed ({str(e)[:60]})")
            if got is None and cap_mode in ("auto", "whisper"):
                try:
                    got = captions.whisper_cues(raw_wav, offset=t0 + lead, lang=voice.get("lang", "vi"))
                except Exception:  # noqa: BLE001
                    cap_mode = "text" if cap_mode == "auto" else cap_mode
            got = got or captions.proportional_cues(text, t0 + lead, t0 + lead + speech)
            ck.parent.mkdir(parents=True, exist_ok=True)
            ck.write_text(json.dumps([(a - t0, b_ - t0, c) for a, b_, c in got], ensure_ascii=False))
            cues += got

        for s in sc.get("sfx", []):
            f = resolve(base, s["file"]) if "/" in s["file"] else ROOT / "assets" / "sfx" / f"{s['file']}.mp3"
            sfx.append((t0 + s.get("at", 0), f, s.get("gain", 0)))
        outk = scene_transition(spec, i)
        if outk and i < n - 1:
            sfx.append((t0 + dur - 0.3, ROOT / "assets" / "sfx" / f"{spec.get('transition_sfx') or TRANSITION_SFX.get(outk, 'swoosh_fast')}.mp3",
                        spec.get("transition_gain", -6)))
        t0 += dur

    # ---- phase B (parallel): render only scenes whose inputs changed ----
    todo = [x for x in plan if x["stale"]]
    log(f"render {len(todo)}/{len(plan)} scene(s) (cached: {len(plan) - len(todo)})")

    def _render(x):
        RENDERERS[x["typ"]](x["p"], x["dur"], w, h, x["vid"], work)
        (work / f"{x['sid']}.key").write_text(x["key"])
        log(f"{x['sid']}: rendered {x['typ']}/{x['p'].get('composition') or x['p'].get('scene') or ''} {x['dur']:.2f}s")

    with ThreadPoolExecutor(max_workers=jobs or int(os.environ.get("VAGENT_JOBS", "2"))) as ex:
        for fut in [ex.submit(_render, x) for x in todo]:
            fut.result()

    scene_files = [x["vid"] for x in plan]
    manifest = [{"id": x["sid"], "type": x["typ"], "duration": x["dur"]} for x in plan]
    acc = 0.0
    for m in manifest:
        m["start"] = round(acc, 3)
        acc += m["duration"]

    # concat video
    lst = work / "scenes.txt"
    lst.write_text("".join(f"file '{f.resolve()}'\n" for f in scene_files))
    picture = work / "picture.mp4"
    ffmpeg("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(picture))
    log(f"picture: {probe_duration(picture):.2f}s")

    narr = audio.concat_wavs(wavs, work / "narration.wav")
    mus = spec.get("music")
    music_file = None
    if mus and mus.get("style"):
        from .music import bed
        music_file = CACHE / f"music_{mus['style']}_{mus.get('seed', 7)}_{int(t0 // 30 + 1) * 30}.wav"
        if not music_file.exists():
            bed(mus["style"], (int(t0 // 30) + 1) * 30 + 3, music_file, seed=mus.get("seed", 7))
            log(f"music: generated '{mus['style']}' {probe_duration(music_file):.1f}s")
    elif mus and mus.get("path"):
        music_file = resolve(base, mus["path"])
    mix = audio.final_mix(narr, work / "mix.wav", music=music_file, music_db=(mus or {}).get("gain", -20),
                          sfx=sfx, lufs=spec.get("lufs", -16))

    out_dir = base / "output"
    out_dir.mkdir(exist_ok=True)
    name = spec.get("output", "final") + qc_["suffix"]
    muxed = work / "muxed.mp4"
    ffmpeg("-i", str(picture), "-i", str(mix), "-map", "0:v", "-map", "1:a", "-c:v", "copy", *ACODEC,
           "-shortest", "-movflags", "+faststart", str(muxed))

    final = out_dir / f"{name}.mp4"
    ass = None
    if cues:
        captions.write_srt(cues, out_dir / f"{name}.srt")
        ass = captions.write_ass(cues, work / "captions.ass", w, h, spec.get("caption_style", "brand" if b else "clean"),
                                 font=(b.font if b else "Be Vietnam Pro"), colors=(b.data.get("captions") if b else None))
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

    for m, sc in zip(manifest, spec["scenes"]):  # cho bản xem trước / góp ý theo cảnh
        m["narration"] = (sc.get("narration") or "").strip()
        m["label"] = sc.get("label") or (sc.get("params") or {}).get("composition") or (sc.get("params") or {}).get("scene") or m["type"]
    (work / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    (out_dir / f"{name}.scenes.json").write_text(json.dumps({"quality": qc_["key"], "w": w, "h": h, "scenes": manifest},
                                                             indent=1, ensure_ascii=False))
    (work / "tts_keys.json").write_text(json.dumps(tts_keys, indent=2))
    report = qc.check(final, out_dir / f"{name}_contact.jpg")
    log(f"DONE -> {final}  {w}x{h} ({qc_['key']})  {report}")
    if qc_["key"] == "preview":  # bản xem trước: người duyệt xem bằng mắt, không soi lỗi tự động/không gọi critic
        return final
    try:  # trợ lý soi lỗi: kỹ thuật, khung đen/đứng hình, im lặng, âm lượng (+ so phong cách nếu project có style pack)
        sty = ROOT / "styles" / str(spec.get("style", "")) if spec.get("style") else None
        rep = qc.audit(final, None, sty if sty and (sty / "stats.json").exists() else None, faces=False)
        (out_dir / f"{name}_qc.md").write_text(qc.report_md(rep), encoding="utf-8")
        log(f"SOI LỖI: {rep['loi']} lỗi, {rep['canh_bao']} cảnh báo → {name}_qc.md")
    except Exception as e:  # noqa: BLE001
        log(f"⚠ soi lỗi: {e}")
    return final


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--only", help="comma-separated scene ids to force re-render")
    ap.add_argument("--force", action="store_true", help="ignore all caches")
    ap.add_argument("--jobs", type=int, help="scenes rendered in parallel (default 2)")
    ap.add_argument("--quality", help="preview (720p nhẹ, để duyệt) · 720p · 1080p (mặc định) · 4k")
    a = ap.parse_args(argv)
    build(Path(a.spec).resolve(), set(a.only.split(",")) if a.only else None, a.force, a.jobs, a.quality)


if __name__ == "__main__":
    sys.exit(main())
