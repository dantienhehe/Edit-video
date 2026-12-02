"""Tools for editing EXISTING footage (lecture recordings, talking heads, screen captures).

  python -m vagent.footage auto raw.mp4 out/ --brand unigroup/unitutor [--vertical] [--no-cut]   # all-in-one
  python -m vagent.footage cut-silence in.mp4 out.mp4 [--margin 0.2]     # remove dead air (auto-editor)
  python -m vagent.footage trim in.mp4 out.mp4 --start 12.5 --end 95
  python -m vagent.footage concat out.mp4 a.mp4 b.mp4 c.mp4              # re-encodes to house format
  python -m vagent.footage clean-audio in.mp4 out.mp4                     # denoise + EQ + loudnorm
  python -m vagent.footage transcribe in.mp4 out.srt [--model small]     # Whisper subtitles
  python -m vagent.footage burn-subs in.mp4 subs.srt out.mp4 [--style box]
  python -m vagent.footage scenes in.mp4                                  # list shot changes (PySceneDetect)
  python -m vagent.footage vertical in.mp4 out.mp4                        # 16:9 -> 9:16 blurred-background
  python -m vagent.footage pip main.mp4 cam.mp4 out.mp4                   # webcam picture-in-picture
  python -m vagent.footage logo in.mp4 logo.png out.mp4 [--pos tr]
"""
from __future__ import annotations

import argparse
from pathlib import Path

from . import captions
from .common import ACODEC, FPS, VCODEC, ffmpeg, run


def cut_silence(a):
    run(["auto-editor", a.inp, "--margin", f"{a.margin}sec", "-o", a.out, "--no-open"])


def trim(a):
    ffmpeg("-ss", str(a.start), "-to", str(a.end), "-i", a.inp, *VCODEC, *ACODEC, a.out)


def concat(a):
    n = len(a.inputs)
    ins = sum((["-i", f] for f in a.inputs), [])
    parts = "".join(f"[{i}:v]scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,"
                    f"setsar=1,fps={FPS}[v{i}];[{i}:a]aresample=48000[a{i}];" for i in range(n))
    parts += "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]"
    ffmpeg(*ins, "-filter_complex", parts, "-map", "[v]", "-map", "[a]", *VCODEC, *ACODEC, a.out)


def clean_audio(a):
    af = "highpass=f=80,lowpass=f=12000,afftdn=nf=-25,equalizer=f=3000:t=q:w=1:g=2,acompressor=threshold=-20dB:ratio=3,loudnorm=I=-16:TP=-1.5:LRA=11"
    ffmpeg("-i", a.inp, "-af", af, "-c:v", "copy", *ACODEC, a.out)


def asr_cues(path: Path) -> list:
    """Offline Vietnamese ASR (sherpa-onnx) -> caption cues, when Whisper is unavailable."""
    words = captions.asr_word_times(path)
    from .common import probe_duration
    end = probe_duration(path)
    cues, buf = [], []
    for i, (w, t) in enumerate(words):
        buf.append((w.lower(), t))
        nxt = words[i + 1][1] if i + 1 < len(words) else end
        if len(buf) >= captions.MAX_WORDS or nxt - t > 0.7 or i == len(words) - 1:
            txt = " ".join(x for x, _ in buf)
            cues.append((buf[0][1], min(nxt, t + 0.8), txt[:1].upper() + txt[1:]))
            buf = []
    return cues


def transcribe_any(path: Path, lang: str = "vi", model: str = "small") -> list:
    try:
        return captions.whisper_cues(path, lang=lang, model=model)
    except Exception:  # noqa: BLE001  (no Whisper model / no network) -> offline ASR
        return asr_cues(path)


def transcribe(a):
    cues = transcribe_any(Path(a.inp), a.lang, a.model)
    captions.write_srt(cues, Path(a.out))


def burn_subs(a):
    import pysubs2  # type: ignore
    subs = pysubs2.load(a.srt)
    cues = [(e.start / 1000, e.end / 1000, e.plaintext) for e in subs]
    import json
    probe = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", a.inp])
    st = json.loads(probe.stdout)["streams"][0]
    w, h = int(st["width"]), int(st["height"])
    ass = captions.write_ass(cues, Path(a.out).with_suffix(".ass"), w, h, a.style)
    captions.burn(Path(a.inp), ass, Path(a.out))


def scenes(a):
    run(["scenedetect", "-i", a.inp, "detect-adaptive", "list-scenes", "-n"], quiet=False)


def vertical(a):
    vf = ("[0:v]split[bg][fg];[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:5[b];"
          "[fg]scale=1080:-2[f];[b][f]overlay=(W-w)/2:(H-h)/2,setsar=1")
    ffmpeg("-i", a.inp, "-filter_complex", vf, *VCODEC, *ACODEC, a.out)


def pip(a):
    vf = "[1:v]scale=iw*0.25:-2,format=yuva420p[c];[0:v][c]overlay=W-w-40:H-h-40"
    ffmpeg("-i", a.main, "-i", a.cam, "-filter_complex", vf, "-map", "0:a?", *VCODEC, *ACODEC, a.out)


def logo(a):
    pos = {"tr": "W-w-40:40", "tl": "40:40", "br": "W-w-40:H-h-40", "bl": "40:H-h-40"}[a.pos]
    ffmpeg("-i", a.inp, "-i", a.logo, "-filter_complex", f"[1:v]scale=180:-1,format=rgba,colorchannelmixer=aa=0.85[l];[0:v][l]overlay={pos}",
           *VCODEC, "-c:a", "copy", a.out)


def auto(a):
    """One command for recorded footage: clean audio -> cut silence -> transcript -> brand captions + logo (-> vertical)."""
    from . import brand as brandmod
    from .common import probe_duration
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    stem = Path(a.inp).stem
    b = brandmod.load(a.brand) if a.brand else None
    step = Path(a.inp)
    clean = out / f"{stem}.1clean.mp4"; clean_audio(argparse.Namespace(inp=str(step), out=str(clean))); step = clean
    print("clean-audio ok")
    if not a.no_cut:
        cut = out / f"{stem}.2cut.mp4"; cut_silence(argparse.Namespace(inp=str(step), out=str(cut), margin=a.margin)); step = cut
        print(f"cut-silence ok: {probe_duration(clean):.1f}s -> {probe_duration(cut):.1f}s")
    if a.vertical:
        vert = out / f"{stem}.3vertical.mp4"; vertical(argparse.Namespace(inp=str(step), out=str(vert))); step = vert
    cues = transcribe_any(step)
    srt = out / f"{stem}.srt"; captions.write_srt(cues, srt)
    print(f"transcript ok: {len(cues)} cues -> {srt} (sửa chính tả trong file này rồi chạy lại với --srt)")
    if a.srt:
        import pysubs2  # type: ignore
        cues = [(e.start / 1000, e.end / 1000, e.plaintext) for e in pysubs2.load(a.srt)]
    import json
    st = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", str(step)]).stdout)["streams"][0]
    style = "tiktok" if a.vertical else ("brand" if b else "box")
    ass = captions.write_ass(cues, out / f"{stem}.ass", int(st["width"]), int(st["height"]), style,
                             font=(b.font if b else "Be Vietnam Pro"), colors=(b.data.get("captions") if b else None))
    final = out / f"{stem}_final.mp4"
    wm = b.data.get("watermark", {}) if b else {}
    captions.burn(step, ass, final, fonts_dirs=[b.fonts_dir] if b else None, logo=(b.logo if b else None),
                  logo_pos=wm.get("position", "tr"), logo_ratio=wm.get("width_ratio", 0.09))
    print(f"DONE -> {final}")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("cut-silence"); s.add_argument("inp"); s.add_argument("out"); s.add_argument("--margin", type=float, default=0.2); s.set_defaults(f=cut_silence)
    s = sp.add_parser("trim"); s.add_argument("inp"); s.add_argument("out"); s.add_argument("--start", type=float, default=0); s.add_argument("--end", type=float, required=True); s.set_defaults(f=trim)
    s = sp.add_parser("concat"); s.add_argument("out"); s.add_argument("inputs", nargs="+"); s.set_defaults(f=concat)
    s = sp.add_parser("clean-audio"); s.add_argument("inp"); s.add_argument("out"); s.set_defaults(f=clean_audio)
    s = sp.add_parser("transcribe"); s.add_argument("inp"); s.add_argument("out"); s.add_argument("--model", default="small"); s.add_argument("--lang", default="vi"); s.set_defaults(f=transcribe)
    s = sp.add_parser("burn-subs"); s.add_argument("inp"); s.add_argument("srt"); s.add_argument("out"); s.add_argument("--style", default="box"); s.set_defaults(f=burn_subs)
    s = sp.add_parser("scenes"); s.add_argument("inp"); s.set_defaults(f=scenes)
    s = sp.add_parser("vertical"); s.add_argument("inp"); s.add_argument("out"); s.set_defaults(f=vertical)
    s = sp.add_parser("pip"); s.add_argument("main"); s.add_argument("cam"); s.add_argument("out"); s.set_defaults(f=pip)
    s = sp.add_parser("logo"); s.add_argument("inp"); s.add_argument("logo"); s.add_argument("out"); s.add_argument("--pos", default="tr"); s.set_defaults(f=logo)
    s = sp.add_parser("auto", help="clean + cut + transcript + brand captions/logo in one go")
    s.add_argument("inp"); s.add_argument("out_dir"); s.add_argument("--brand"); s.add_argument("--margin", type=float, default=0.25)
    s.add_argument("--no-cut", action="store_true"); s.add_argument("--vertical", action="store_true"); s.add_argument("--srt", help="corrected .srt to use")
    s.set_defaults(f=auto)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
