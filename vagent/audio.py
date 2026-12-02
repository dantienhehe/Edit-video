"""Audio: pad/concat narration, duck music under voice, place SFX, loudness-normalise."""
from __future__ import annotations

from pathlib import Path

from .common import ffmpeg, probe_duration


def pad_to(src: Path, dst: Path, lead: float, total: float) -> Path:
    """Delay narration by `lead` seconds and pad/trim to exactly `total` seconds."""
    ms = int(lead * 1000)
    ffmpeg("-i", str(src), "-af", f"adelay={ms}|{ms},apad", "-t", f"{total:.3f}", "-ar", "48000", "-ac", "2", str(dst))
    return dst


def silence(dst: Path, total: float) -> Path:
    ffmpeg("-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{total:.3f}", str(dst))
    return dst


def concat_wavs(wavs: list[Path], dst: Path) -> Path:
    lst = dst.with_suffix(".txt")
    lst.write_text("".join(f"file '{w.resolve()}'\n" for w in wavs))
    ffmpeg("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(dst))
    return dst


def final_mix(voice: Path, dst: Path, music: Path | None = None, music_db: float = -20,
              sfx: list[tuple[float, Path, float]] | None = None, lufs: float = -16) -> Path:
    """voice + (looped, ducked) music + sfx [(time, file, gain_db)] -> loudness-normalised AAC/WAV."""
    dur = probe_duration(voice)
    inputs = ["-i", str(voice)]
    graph, mix = [], ["[v0]"]
    graph.append("[0:a]asplit=2[v0][vkey]")
    idx = 1
    if music:
        inputs += ["-stream_loop", "-1", "-i", str(music)]
        graph.append(f"[{idx}:a]volume={music_db}dB,atrim=0:{dur:.3f},afade=t=in:d=1.5,afade=t=out:st={max(dur-2.5,0):.3f}:d=2.5[m]")
        graph.append("[m][vkey]sidechaincompress=threshold=0.03:ratio=6:attack=30:release=600[mduck]")
        mix.append("[mduck]")
        idx += 1
    else:
        graph.append("[vkey]anullsink")
    for t, f, gain in sfx or []:
        inputs += ["-i", str(f)]
        ms = int(t * 1000)
        graph.append(f"[{idx}:a]volume={gain}dB,adelay={ms}|{ms}[s{idx}]")
        mix.append(f"[s{idx}]")
        idx += 1
    graph.append(f"{''.join(mix)}amix=inputs={len(mix)}:duration=first:normalize=0,"
                 f"loudnorm=I={lufs}:TP=-1.5:LRA=11,aresample=48000[out]")
    ffmpeg(*inputs, "-filter_complex", ";".join(graph), "-map", "[out]", "-ac", "2", "-t", f"{dur:.3f}", str(dst))
    return dst
