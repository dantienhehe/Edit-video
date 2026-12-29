"""UniScene: turn a scene's `acts` into character frames + timings for the Remotion composition of the same name.

`at` anywhere in the props may be a number (seconds from the scene start), "40%", or words of the narration ("tự tin" = when they are said).
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import unicodedata
from multiprocessing import Pool
from pathlib import Path

from ..common import FPS, ROOT, TEMPLATES

SC, CW, CH, OX, OY = .62, 1500, 1700, 750, 1560   # rig canvas (source px), feet at OX,OY
VERSION = 1
_rig = None


def _norm(t: str) -> str:
    return re.sub(r"[^\w\s]", "", unicodedata.normalize("NFC", t.lower())).strip()


def viseme(w: str):
    w = unicodedata.normalize("NFC", re.sub("[\u0300\u0301\u0303\u0309\u0323]", "", unicodedata.normalize("NFD", w.lower())))
    for ch, v in (("aăâ", (1., .95)), ("oôơ", (.85, .68)), ("uư", (.5, .55)), ("eê", (.65, 1.)), ("iy", (.42, 1.05))):
        if any(c in w for c in ch):
            return v
    return .3, .8


def word_times(text: str, a: float, b: float) -> list[list]:
    """One Vietnamese word = one syllable, so length-weighted timing is close enough; punctuation adds a pause."""
    ws = text.split()
    wt = [2 + min(len(w), 6) * .35 + (2.6 if w[-1] in ".,?!:…" else 0) for w in ws]
    out, k = [], (b - a) / max(sum(wt), 1e-6)
    for w, x in zip(ws, wt):
        out.append([w, a, a + x * k]); a += x * k
    return out


def _at(v, words, dur: float) -> float:
    if isinstance(v, (int, float)):
        return float(v)
    if v.endswith("%"):
        return float(v[:-1]) / 100 * dur
    want, have = _norm(v).split(), [_norm(w[0]) for w in words]
    for i in range(len(have) - len(want) + 1):
        if want and have[i:i + len(want)] == want:
            return words[i][1]
    raise ValueError(f"UniScene: không thấy \"{v}\" trong lời dẫn của cảnh")


def _plan(props: dict, words, dur: float, w: int, h: int):
    """acts -> pose keys [frame, pose, face, letter] and path keys [frame, x, y, size]."""
    from .acting import EX, POSE
    size, y = props.get("size", .5), props.get("ground", .7) * h
    acts = sorted(({**a, "at": _at(a.get("at", 0), words, dur)} for a in props.get("acts") or [{"do": "chao", "face": "cuoi"}]), key=lambda a: a["at"])
    keys, path, x = [], [], acts[0].get("from", acts[0].get("x", .5))
    for a in acts:
        a["do"] = VI.get(a["do"], a["do"])
        if a["do"] not in POSE:
            raise ValueError(f"UniScene: không có dáng '{a['do']}'. Có: {', '.join(VI)}")
        if a.get("face", "vui") not in EX:
            raise ValueError(f"UniScene: không có nét mặt '{a['face']}'. Có: {', '.join(EX)}")
        f, to = round(a["at"] * FPS), a.get("x", x)
        if not path:
            path.append([f if f else 0, x * w, y, size]); f = 0 if not keys else f
        if abs(to - x) > .04:                                  # changing place = running there first
            n = round((.22 + .75 * abs(to - x)) * FPS)
            keys.append([f, "run+" if to > x else "run-", "hao", bool(a.get("letter"))])
            path += [[f, x * w, y, size], [f + n, to * w, y, size]]
            f, x = f + n, to
        keys.append([f, a["do"], a.get("face", "vui"), bool(a.get("letter"))])
    return keys, path


VI = dict(dung="idle", chao="wave", me="cheeks", choang="panic", nghi="think", an_mung="cheer", gong="flex", nhun_vai="shrug",
          chi_phai="pointR", chi_trai="pointL", van="turn", a_ha="aha", buon="droop", thoi_bay="blown", like="like", dua="show", nhan="grab")


def _pose(k, F, t, letter):
    from .acting import A, pose_at, run
    if k in ("run+", "run-"):
        return run(F, 1 if k == "run+" else -1, letter)
    p, dy = pose_at(k, F, t)
    if letter and p["aR"]["k"] != "hip":
        p["aR"] = {**p["aR"], "letter": 1, "hand": "fist"}
    return p, dy


def _frame(job):
    global _rig
    import skia
    from PIL import Image

    from .acting import EX, Rig, lerp
    F, keys, path, words, env, cap, logo, out = job
    if _rig is None:
        _rig = Rig(logo)
    i = max((n for n, k in enumerate(keys) if k[0] <= F), default=0)
    st, k, face, letter = keys[i]
    t = max(0, F - st)
    p, dy = _pose(k, F, t, letter)
    if i and t < 14:                                           # overshoot from the previous pose
        q, dq = _pose(keys[i - 1][1], st, st - keys[i - 1][0], keys[i - 1][3])
        p = lerp(q, p, 1 - math.exp(-t / 2.6) * math.cos(t / 2.9)); dy = dq + (dy - dq) * min(1, t / 4)
    e = dict(EX[face])
    if e.get("eyes", "n") in ("n", "big", "half"):
        e["blink"] = {0: .5, 1: .1, 2: .1, 3: .5}.get((F + 17) % 71, 1.)
    s = F / FPS
    w = next((q for q in words if q[1] <= s < q[2]), None)
    talking = bool(words) and words[0][1] - .1 <= s <= words[-1][2]
    v = (.2, 1.) if talking else (1., 1.)
    if w:
        o, wd = viseme(w[0]); g = max(0, math.sin(min(1, (s - w[1]) / (w[2] - w[1]) * 1.2) * math.pi))
        if env:
            g = min(1, 1.25 * env[min(F, len(env) - 1)])       # real voice: loudness opens the mouth, the vowel shapes it
        v = (.2 + (o - .2) * g, 1 + (wd - 1) * g); p["head"] = p.get("head", 0) + 2.4 * math.sin(w[1] * 51) * g
        if e.get("mouth") == "grin" and k != "cheer":
            e["mouth"] = "talk"
    if t < 9 and i:
        x, y = e.get("brow", (0, 0)); e["brow"] = (x + 8 * math.exp(-t / 3), y)

    def where(f):
        for a, z in zip(path, path[1:]):
            if a[0] <= f < z[0]:
                u = (f - a[0]) / (z[0] - a[0]); u = u * u * (3 - 2 * u)
                return [a[j] + (z[j] - a[j]) * u for j in (1, 2, 3)]
        return path[0][1:] if f < path[0][0] else path[-1][1:]
    x, y, size = where(F)
    lag = max(-120, min(120, -(x - where(max(0, F - 3))[0]) * 1.5)) + 30 * math.exp(-t / 6) * math.sin(t / 2.2) * (1 if i % 2 else -1)
    S = skia.Surface(int(CW * SC), int(CH * SC)); c = S.getCanvas(); c.clear(0); c.scale(SC, SC); c.translate(OX - 382, OY - 1212)
    _rig.draw(c, p, e, v, F, hairlag=lag, cap=cap)
    Image.fromarray(S.toarray(colorType=skia.kRGBA_8888_ColorType)).save(f"{out}/{F:05d}.png", compress_level=1)
    d = math.exp(-t / 4) * math.cos(t / 1.8) if i else 0
    return [round(q, 3) for q in (x, y + dy * size, size / SC, 1 + .09 * d, 1 - .12 * d, dy)]


def prepare(props: dict, dur: float, w: int, h: int, text: str = "", lead: float = .35, speech: float = 0., env: list | None = None) -> dict:
    """Render Uni's frames into templates/remotion/public/uni/<hash>/ and return props ready for the composition."""
    props = json.loads(json.dumps(props))
    text = text or props.get("say", "")
    words = word_times(text, lead, lead + (speech or max(dur - lead - .6, .5))) if text else []
    for group in ("cards", "arrows", "pops", "fx", "zoom"):
        for it in props.get(group) or []:
            it["at"] = round(_at(it.get("at", 0), words, dur), 3)
            for g in it.get("grow") or []:
                g["at"] = round(_at(g["at"], words, dur), 3)
    keys, path = _plan(props, words, dur, w, h)
    n = round(dur * FPS)
    logo = ROOT / props["logo"] if props.get("logo") else None
    logo = str(logo) if logo and logo.exists() else None
    tag = hashlib.sha1(json.dumps([VERSION, keys, path, words, env, props.get("cap"), logo, n]).encode()).hexdigest()[:12]
    out = TEMPLATES / "remotion" / "public" / "uni" / tag
    man = out / "frames.json"
    if not man.exists():
        shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
        with Pool(2) as q:
            fr = q.map(_frame, [(F, keys, path, words, env, bool(props.get("cap")), logo, str(out)) for F in range(n)], chunksize=15)
        man.write_text(json.dumps(fr))
    props["rig"] = dict(dir=f"uni/{tag}", ox=OX * SC, oy=OY * SC, w=int(CW * SC), h=int(CH * SC), frames=json.loads(man.read_text()))
    return props


def clean() -> None:
    shutil.rmtree(Path(TEMPLATES) / "remotion" / "public" / "uni", ignore_errors=True)
