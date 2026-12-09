"""Mix nhạc nền + SFX cho video NCKH bản final (HyperFrames render câm) → final.mp4, -16 LUFS."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = Path(__file__).resolve().parent
A = P / "hf/assets/audio"
S = ROOT / "assets/sfx"
K = ROOT / ".claude/skills/ext-Barty-Bart-sound-effects/sfx"

SENT = K / "ui-blip/kenney-digital-twotone1.ogg"
RECV = S / "notification.mp3"
TYPE = K / "typing/fs-447909-keyboard-typing.ogg"

# (file, time, gain dB, max seconds)
cues = [
    (S / "pop.mp3", 0.05, -6, 1),
    (SENT, 0.7, -8, 1), (SENT, 1.8, -8, 1),
    (RECV, 3.4, -6, 1.2), (RECV, 4.7, -5, 0.6), (S / "impact.mp3", 4.7, -16, 0.6),
    (RECV, 5.35, -4, 0.6), (S / "impact.mp3", 5.35, -13, 0.6),
    (RECV, 6.0, -3, 1.0), (S / "impact.mp3", 6.0, -10, 1.0),
    (S / "whoosh.mp3", 7.95, -6, 1), (S / "swoosh_fast.mp3", 9.3, -8, 1),
    (SENT, 9.9, -8, 1), (RECV, 11.2, -6, 1.2), (SENT, 12.5, -8, 1),
    (S / "impact.mp3", 12.75, -8, 0.8), (A / "sad_trombone.wav", 12.85, -4, 3.2), (S / "pop_high.mp3", 12.8, -10, 0.5),
    (S / "whoosh_low.mp3", 13.95, -6, 1.2), (TYPE, 14.3, -10, 0.75), (S / "swoosh_fast.mp3", 15.5, -8, 1),
    (SENT, 15.9, -8, 1), (S / "page_turn.mp3", 16.55, -8, 0.6), (SENT, 17.6, -8, 1), (RECV, 19.2, -6, 1.2),
    (A / "seen.wav", 21.0, -6, 1.9),
    (S / "page_turn.mp3", 22.9, -8, 0.6),
] + [(S / "tick.mp3", 23.3 + i * 0.22, -10, 0.3) for i in range(7)] + [
    (S / "impact.mp3", 25.0, -6, 1.2), (S / "pop.mp3", 25.0, -8, 0.6),
    (S / "riser.mp3", 25.6, -10, 0.7), (S / "whoosh.mp3", 26.1, -6, 1), (S / "sparkle.mp3", 26.45, -12, 1.2),
    (TYPE, 28.05, -9, 2.15), (S / "click.mp3", 30.25, -6, 0.5), (SENT, 30.45, -8, 1),
    (RECV, 31.8, -6, 1.2), (RECV, 33.2, -5, 1.2), (S / "pop_high.mp3", 33.6, -8, 0.6),
    (S / "whoosh.mp3", 35.15, -6, 1), (S / "page_turn.mp3", 35.75, -8, 0.6),
    (S / "pop.mp3", 36.45, -6, 0.6), (S / "pop.mp3", 37.2, -6, 0.6), (S / "ding.mp3", 37.95, -9, 1.2),
    (S / "swoosh_fast.mp3", 39.35, -8, 1), (S / "sparkle.mp3", 39.8, -10, 1.2),
    (S / "pop_high.mp3", 40.3, -10, 0.4), (S / "pop_high.mp3", 40.48, -10, 0.4), (S / "pop_high.mp3", 40.66, -10, 0.4),
    (S / "whoosh.mp3", 42.75, -6, 1), (S / "sparkle.mp3", 42.95, -10, 1.2), (S / "pop.mp3", 43.7, -6, 0.6),
    (S / "click.mp3", 44.95, -4, 0.5), (S / "success.mp3", 45.05, -8, 1.6), (S / "pop_high.mp3", 45.25, -10, 0.5),
]

# music: (file, start, offset in file, length, gain dB, fade in, fade out)
music = [
    (A / "bed_curious.wav", 0.0, 0.0, 14.3, -14, 0.0, 0.4),
    (A / "bed_calm.wav", 14.1, 0.0, 8.9, -18, 0.4, 0.6),
    (A / "bed_curious.wav", 22.9, 4.0, 3.4, -15, 0.3, 0.4),
    (A / "bed_upbeat.wav", 26.3, 0.0, 21.2, -13, 0.2, 1.2),
]


def main():
    video = P / "hf/out/video_silent.mp4"
    out = P / "output/nckh-ban-final.mp4"
    out.parent.mkdir(exist_ok=True)
    inputs, chains, labels = [], [], []
    n = 1
    for f, t0, off, ln, g, fi, fo in music:
        inputs += ["-i", str(f)]
        chains.append(f"[{n}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim={off}:{off + ln},asetpts=PTS-STARTPTS,"
                      f"afade=t=in:d={max(fi, 0.01)},afade=t=out:st={ln - fo:.2f}:d={fo},volume={g}dB,adelay={int(t0 * 1000)}:all=1[m{n}]")
        labels.append(f"[m{n}]"); n += 1
    for f, t0, g, mx in cues:
        inputs += ["-i", str(f)]
        chains.append(f"[{n}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:{mx},afade=t=out:st={max(mx - 0.15, 0):.2f}:d=0.15,"
                      f"volume={g}dB,adelay={int(t0 * 1000)}:all=1[s{n}]")
        labels.append(f"[s{n}]"); n += 1
    fc = ";".join(chains) + ";" + "".join(labels) + f"amix=inputs={len(labels)}:normalize=0,atrim=0:47.5,loudnorm=I=-16:TP=-1.5:LRA=11[a]"
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(video)] + inputs + ["-filter_complex", fc, "-map", "0:v", "-map", "[a]",
           "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
           "-ar", "48000", "-movflags", "+faststart", "-shortest", str(out.with_suffix(".tmp.mp4"))]
    subprocess.run(cmd, check=True)
    out.with_suffix(".tmp.mp4").rename(out)
    print(out)


if __name__ == "__main__":
    main()
