"""Long videos (5–20 min) assembled from chapters.

  python3 -m vagent.longform projects/<slug>/video.yaml [--only c03] [--force]

video.yaml:
  title: "..."
  output: my_video
  recipe: explainer-long          # / style, brand, voice, format… — inherited by every chapter
  brand: unigroup/unitutor
  music: { style: curious, gain: -26 }   # ONE continuous bed under the whole video (chapters get none)
  chapters:
    - { id: c01, title: "Vì sao ...", file: chapters/c01.yaml }
    - { id: c02, title: "...",        file: chapters/c02.yaml }

Each chapter file is a normal project (scenes: ...). Output: output/<name>.mp4, .srt, chapters.txt (YouTube timestamps).
Chapters re-use the scene cache, so fixing chapter 3 re-renders only chapter 3's changed scenes.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

from . import audio, qc
from .brand import deep_merge
from .build import build, load_env, log
from .common import ACODEC, ffmpeg, probe_duration

INHERIT = ("recipe", "style", "brand", "sub_brand", "voice", "format", "theme", "transition", "captions", "caption_style",
           "pronunciations", "lead", "tail", "lufs", "watermark", "caption_mode")


def _ts(t: float) -> str:
    m, s = divmod(int(t), 60)
    h, m = divmod(m, 60)
    return f"{h:d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def run(video_path: Path, only: set[str] | None = None, force: bool = False) -> Path:
    load_env()
    v = yaml.safe_load(video_path.read_text(encoding="utf-8"))
    base = video_path.parent
    shared = {k: v[k] for k in INHERIT if k in v}
    outs = []
    for ch in v["chapters"]:
        cfile = (base / ch["file"]).resolve()
        spec = yaml.safe_load(cfile.read_text(encoding="utf-8"))
        merged = deep_merge(shared, spec)
        merged.update({"music": None, "output": ch["id"], "title": ch.get("title", ch["id"])})
        mpath = cfile.with_name(f".{cfile.stem}.merged.yaml")
        mpath.write_text(yaml.safe_dump(merged, allow_unicode=True, sort_keys=False), encoding="utf-8")
        out = cfile.parent / "output" / f"{ch['id']}.mp4"
        if only and ch["id"] not in only and out.exists() and not force:
            log(f"{ch['id']}: kept")
        else:
            log(f"=== chapter {ch['id']}: {ch.get('title', '')}")
            out = build(mpath, force=force)
        outs.append((ch, out))

    work = base / "build"
    work.mkdir(exist_ok=True)
    lst = work / "chapters.txt"
    lst.write_text("".join(f"file '{o.resolve()}'\n" for _, o in outs))
    joined = work / "joined.mp4"
    ffmpeg("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined))
    total = probe_duration(joined)

    # one continuous music bed, ducked under everything (voice + SFX already mixed per chapter)
    final_dir = base / "output"
    final_dir.mkdir(exist_ok=True)
    name = v.get("output", "final")
    final = final_dir / f"{name}.mp4"
    mus = v.get("music")
    if mus and (mus.get("style") or mus.get("path")):
        speech = work / "joined.wav"
        ffmpeg("-i", str(joined), "-vn", "-ar", "48000", "-ac", "2", str(speech))
        if mus.get("style"):
            from .music import bed
            mfile = work / f"music_{mus['style']}.wav"
            if not mfile.exists() or probe_duration(mfile) < total:
                bed(mus["style"], total + 3, mfile, seed=mus.get("seed", 7))
        else:
            mfile = (base / mus["path"]).resolve()
        mix = audio.final_mix(speech, work / "mix.wav", music=mfile, music_db=mus.get("gain", -26), lufs=v.get("lufs", -16))
        ffmpeg("-i", str(joined), "-i", str(mix), "-map", "0:v", "-map", "1:a", "-c:v", "copy", *ACODEC,
               "-movflags", "+faststart", str(final))
    else:
        joined.replace(final)

    # merged subtitles + YouTube chapters
    t, srt_lines, chapters, k = 0.0, [], [], 1
    for ch, o in outs:
        chapters.append(f"{_ts(t)} {ch.get('title', ch['id'])}")
        srt = o.with_suffix(".srt")
        if srt.exists():
            import pysubs2  # type: ignore
            for e in pysubs2.load(str(srt)):
                a, b = e.start / 1000 + t, e.end / 1000 + t
                f = lambda x: f"{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{int(x % 60):02d},{int(round(x % 1 * 1000)) % 1000:03d}"  # noqa: E731
                srt_lines.append(f"{k}\n{f(a)} --> {f(b)}\n{e.plaintext}\n")
                k += 1
        t += probe_duration(o)
    (final_dir / f"{name}.srt").write_text("\n".join(srt_lines), encoding="utf-8")
    (final_dir / "chapters.txt").write_text("\n".join(chapters) + "\n", encoding="utf-8")
    (work / "longform.json").write_text(json.dumps([{"id": c["id"], "file": str(o)} for c, o in outs], ensure_ascii=False, indent=2))
    log(f"LONGFORM DONE -> {final}  {qc.check(final, final_dir / f'{name}_contact.jpg')}")
    return final


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--only", help="comma-separated chapter ids to rebuild")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    run(Path(a.video).resolve(), set(a.only.split(",")) if a.only else None, a.force)


if __name__ == "__main__":
    main()
