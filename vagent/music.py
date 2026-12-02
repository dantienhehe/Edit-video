"""Royalty-free music beds and SFX rendered from MIDI with real instrument samples (FluidSynth + GM soundfont).

  python -m vagent.music bed curious 90 out.wav       # style, seconds
  python -m vagent.music sfx assets/sfx               # (re)build the SFX library
  python -m vagent.music list

Styles: curious (pizzicato + marimba, like YouTube explainers), lofi (Rhodes + soft drums, study/lecture),
        upbeat (piano pop + claps, shorts/ads), calm (strings + piano arpeggio, emotional/intro), corporate (bright piano + bells)
Everything is generated here, so it is free to use commercially. For licensed tracks see references/resources.md.
"""
from __future__ import annotations

import random
import subprocess
import sys
import tempfile
from pathlib import Path

from midiutil import MIDIFile

SOUNDFONTS = ["/usr/share/sounds/sf2/FluidR3_GM.sf2", "/usr/share/soundfonts/FluidR3_GM.sf2",
              "/opt/homebrew/share/soundfonts/FluidR3_GM.sf2", str(Path(__file__).resolve().parent.parent / "models" / "FluidR3_GM.sf2")]

# GM programs (0-based)
P = dict(piano=0, bright=1, rhodes=4, celesta=8, glock=9, vibes=11, marimba=12, xylo=13, nylon=24, bass_finger=33,
         bass_acoustic=32, strings=48, slow_strings=49, pizz=45, choir=52, synth_pad=89, warm_pad=89, flute=73,
         orch_hit=55, timpani=47, taiko=116, woodblock=115, rev_cymbal=119, brass=61)
DRUM = 9  # channel 10
KICK, SNARE, RIM, CLAP, HAT, OHAT, SHAKER, TRIANGLE, CRASH, TAMB = 36, 38, 37, 39, 42, 46, 70, 81, 49, 54

# Progressions as (root midi, chord intervals)
MAJ, MIN, MAJ7, MIN7, DOM7 = (0, 4, 7), (0, 3, 7), (0, 4, 7, 11), (0, 3, 7, 10), (0, 4, 7, 10)
PROG = {
    "pop": [(60, MAJ), (67, MAJ), (69, MIN), (65, MAJ)],             # C G Am F
    "jazzy": [(62, MIN7), (67, DOM7), (60, MAJ7), (69, MIN7)],       # Dm7 G7 Cmaj7 Am7
    "curious": [(60, MAJ), (69, MIN), (65, MAJ), (67, MAJ)],         # C Am F G
    "calm": [(65, MAJ7), (60, MAJ), (69, MIN7), (67, MAJ)],          # Fmaj7 C Am7 G
}
STYLES = {
    "curious": dict(tempo=104, prog="curious"),
    "lofi": dict(tempo=78, prog="jazzy"),
    "upbeat": dict(tempo=118, prog="pop"),
    "calm": dict(tempo=70, prog="calm"),
    "corporate": dict(tempo=110, prog="pop"),
}


def soundfont() -> str:
    for s in SOUNDFONTS:
        if Path(s).exists():
            return s
    raise FileNotFoundError("GM soundfont not found. Ubuntu: apt install fluid-soundfont-gm ; macOS: brew install fluid-synth + download FluidR3_GM.sf2 into models/")


def _render(mid: MIDIFile, out: Path, gain: float = 0.6, tail_reverb: bool = True) -> Path:
    with tempfile.TemporaryDirectory() as td:
        m = Path(td) / "x.mid"
        with open(m, "wb") as f:
            mid.writeFile(f)
        raw = Path(td) / "raw.wav"
        subprocess.run(["fluidsynth", "-ni", "-g", str(gain), "-r", "48000", "-F", str(raw), soundfont(), str(m)],
                       check=True, capture_output=True)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw), "-af",
                        "silenceremove=stop_periods=-1:stop_duration=1.5:stop_threshold=-70dB,loudnorm=I=-18:TP=-2:LRA=9",
                        "-ar", "48000", "-ac", "2", str(out)], check=True)
    return out


def bed(style: str, seconds: float, out: Path, seed: int = 7) -> Path:
    """Compose a loopable background track of roughly `seconds` length."""
    rnd = random.Random(seed)
    st = STYLES[style]
    tempo, prog = st["tempo"], PROG[st["prog"]]
    beats_total = int(seconds * tempo / 60) + 4
    bars = max(4, beats_total // 4)
    mid = MIDIFile(6, deinterleave=False)
    for t in range(6):
        mid.addTempo(t, 0, tempo)

    def prog_at(bar):
        return prog[bar % len(prog)]

    def inst(track, ch, prog_name):
        mid.addProgramChange(track, ch, 0, P[prog_name])

    if style == "curious":
        inst(0, 0, "pizz"); inst(1, 1, "marimba"); inst(2, 2, "bass_acoustic"); inst(3, 3, "glock")
        for b in range(bars):
            root, ch = prog_at(b); t0 = b * 4
            pattern = [0, 1, 1.5, 2, 3, 3.5]
            for i, off in enumerate(pattern):  # pizzicato bouncy chord tones
                n = root + ch[i % len(ch)] - (12 if i % 2 else 0)
                mid.addNote(0, 0, n, t0 + off, 0.4, 70 + rnd.randint(-8, 8))
            if b % 2 == 1 or b >= 4:  # marimba melody from bar 2
                for off in (0, 0.75, 1.5, 2.5, 3):
                    n = root + 12 + rnd.choice(ch) + rnd.choice([0, 0, 12])
                    mid.addNote(1, 1, n, t0 + off, 0.5, 58 + rnd.randint(-6, 6))
            mid.addNote(2, 2, root - 24, t0, 1.5, 78); mid.addNote(2, 2, root - 24 + 7, t0 + 2, 1.5, 70)
            if b % 4 == 3:
                mid.addNote(3, 3, root + 24 + ch[-1], t0 + 3.5, 0.5, 45)
            for off in (1, 3):  # light shaker + rim
                mid.addNote(4, DRUM, SHAKER, t0 + off - 0.5, 0.25, 40)
                if b >= 2:
                    mid.addNote(4, DRUM, RIM, t0 + off, 0.25, 45)
    elif style == "lofi":
        inst(0, 0, "rhodes"); inst(1, 1, "bass_finger"); inst(2, 2, "vibes")
        for b in range(bars):
            root, ch = prog_at(b); t0 = b * 4
            for n in ch:
                mid.addNote(0, 0, root + n, t0 + rnd.choice([0, 0.05]), 3.6, 55)
            mid.addNote(1, 1, root - 24, t0, 1.8, 72); mid.addNote(1, 1, root - 24 + 7, t0 + 2.5, 1.2, 62)
            if b % 2:
                for off in (0.5, 1.5, 2.25):
                    mid.addNote(2, 2, root + 12 + rnd.choice(ch), t0 + off, 0.6, 42)
            for beat in range(4):  # swung boom-bap, quiet
                if beat in (0, 2):
                    mid.addNote(3, DRUM, KICK, t0 + beat + (0.5 if beat == 2 and b % 2 else 0), 0.3, 62)
                if beat in (1, 3):
                    mid.addNote(3, DRUM, SNARE, t0 + beat, 0.3, 42)
                for s in (0, 0.66):
                    mid.addNote(3, DRUM, HAT, t0 + beat + s, 0.2, 30 + rnd.randint(0, 10))
    elif style in ("upbeat", "corporate"):
        inst(0, 0, "bright" if style == "corporate" else "piano"); inst(1, 1, "bass_finger"); inst(2, 2, "glock" if style == "corporate" else "pizz")
        for b in range(bars):
            root, ch = prog_at(b); t0 = b * 4
            for off in (0, 1, 1.5, 2.5, 3):  # syncopated piano stabs
                for n in ch:
                    mid.addNote(0, 0, root + n, t0 + off, 0.45, 64)
            for off in range(8):
                mid.addNote(1, 1, root - 24 + (12 if off % 4 == 3 else 0), t0 + off * 0.5, 0.4, 74)
            if b >= 2:
                for off in (0, 0.5, 1, 2, 3):
                    mid.addNote(2, 2, root + 12 + rnd.choice(ch), t0 + off, 0.3, 48)
            for beat in range(4):
                mid.addNote(3, DRUM, KICK, t0 + beat, 0.3, 78)
                if beat in (1, 3):
                    mid.addNote(3, DRUM, CLAP, t0 + beat, 0.3, 66)
                mid.addNote(3, DRUM, HAT, t0 + beat + 0.5, 0.2, 44)
            if b % 8 == 0:
                mid.addNote(3, DRUM, CRASH, t0, 1, 50)
    elif style == "calm":
        inst(0, 0, "slow_strings"); inst(1, 1, "piano"); inst(2, 2, "celesta")
        for b in range(bars):
            root, ch = prog_at(b); t0 = b * 4
            for n in ch:
                mid.addNote(0, 0, root + n - 12, t0, 4, 48)
            arp = [root + n for n in ch] + [root + ch[1] + 12]
            for i in range(8):
                mid.addNote(1, 1, arp[i % len(arp)], t0 + i * 0.5, 0.9, 50 + (8 if i == 0 else 0))
            if b % 4 == 3:
                mid.addNote(2, 2, root + 24, t0 + 2, 1.5, 38)
    # final ringing chord
    root, ch = prog[0]
    end = bars * 4
    for n in ch:
        mid.addNote(0, 0, root + n, end, 4, 55)
    return _render(mid, out)


def _one(out: Path, notes, program=None, drum=False, gain=0.8, tempo=120):
    mid = MIDIFile(1)
    mid.addTempo(0, 0, tempo)
    ch = DRUM if drum else 0
    if program is not None and not drum:
        mid.addProgramChange(0, 0, 0, P[program] if isinstance(program, str) else program)
    for pitch, start, dur, vel in notes:
        mid.addNote(0, ch, pitch, start, dur, vel)
    return _render(mid, out, gain=gain)


def sfx_library(dst: Path) -> list[Path]:
    """Build a named SFX set from real instrument samples + filtered noise."""
    dst.mkdir(parents=True, exist_ok=True)
    made = []

    def mk(name, *a, **k):
        w = dst / f"{name}.wav"
        _one(w, *a, **k)
        mp3 = dst / f"{name}.mp3"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(w), "-af", "atrim=0:4,afade=t=out:st=3.4:d=0.6,loudnorm=I=-16:TP=-1",
                        "-b:a", "192k", str(mp3)], check=True)
        w.unlink()
        made.append(mp3)

    mk("pop", [(84, 0, 0.15, 100)], "marimba")                                     # element appears
    mk("pop_high", [(91, 0, 0.12, 100)], "xylo")
    mk("ding", [(84, 0, 1, 100), (88, 0, 1, 90)], "glock")                         # correct / key point
    mk("sparkle", [(84 + i * 3, i * 0.06, 0.6, 80) for i in range(6)], "celesta", tempo=120)  # reveal / magic
    mk("success", [(72, 0, .3, 95), (76, .15, .3, 95), (79, .3, .3, 95), (84, .45, .8, 105)], "marimba")
    mk("error", [(52, 0, .5, 100), (47, .3, .9, 100)], "brass")                    # wrong answer
    mk("tick", [(76, 0, .1, 100)], drum=True)                                      # counter / clock (hi wood block)
    mk("click", [(37, 0, .1, 90)], drum=True)                                      # UI click (side stick)
    mk("clap", [(39, 0, .2, 110)], drum=True)
    mk("impact", [(36, 0, .5, 127), (49, 0, 1.5, 90)], drum=True)                  # big reveal
    mk("taiko", [(40, 0, 1, 127)], "taiko")
    mk("orchestra_hit", [(60, 0, 1, 115), (67, 0, 1, 110)], "orch_hit")
    mk("riser", [(60, 0, 2.2, 110)], "rev_cymbal", tempo=60)                       # build-up into a reveal
    mk("question", [(79, 0, .2, 90), (83, .2, .5, 95)], "vibes")                   # "?" moment
    mk("notification", [(88, 0, .2, 90), (93, .15, .6, 90)], "vibes")
    mk("page_turn", [(70, 0, .3, 70)], drum=True)                                  # shaker as paper flick
    # noise-based whooshes (sox) for transitions
    for name, band, dur in (("whoosh", "1200 1500", 0.6), ("swoosh_fast", "2500 2000", 0.35), ("whoosh_low", "500 600", 0.9)):
        mp3 = dst / f"{name}.mp3"
        subprocess.run(f"sox -n -r 48000 -c 2 -t wav - synth {dur} pinknoise band -n {band} fade q {dur*0.45:.2f} {dur} {dur*0.5:.2f} "
                       f"gain -4 | ffmpeg -loglevel error -y -i - -af loudnorm=I=-18 -b:a 192k {mp3}", shell=True, check=True)
        made.append(mp3)
    return made


def main(argv=None):
    a = argv or sys.argv[1:]
    if not a or a[0] == "list":
        print("styles:", ", ".join(STYLES))
        return
    if a[0] == "bed":
        print(bed(a[1], float(a[2]), Path(a[3])))
    elif a[0] == "sfx":
        for p in sfx_library(Path(a[1])):
            print(p)


if __name__ == "__main__":
    main()
