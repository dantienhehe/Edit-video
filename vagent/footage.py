"""Tools for editing EXISTING footage (lecture recordings, talking heads, screen captures).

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


def transcribe(a):
    cues = captions.whisper_cues(Path(a.inp), lang=a.lang, model=a.model)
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
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
