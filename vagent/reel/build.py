"""reel.yaml → video footage người nói đã edit (cắt tự động, camera, đồ hoạ thương hiệu, phụ đề từng từ, SFX, nhạc).

Mốc thời gian neo theo LỜI NÓI, không theo giây: `at: "inbox"` = lúc người nói nói "inbox" (sau khi đã cắt),
nên sửa cắt/đổi thứ tự clip không làm lệch đồ hoạ. Xem docs/REEL.md cho đầy đủ cú pháp.
"""
from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
from pathlib import Path

import yaml

from .. import brand as brandmod
from . import cut as cutmod
from . import hand as handmod
from . import engine as E
from . import gfx, seg as segmod
from . import words as wordsmod

ROOT = Path(__file__).resolve().parents[2]
SFX_DIR = ROOT / "assets" / "sfx"
FORMATS = {"vertical": (1080, 1920), "horizontal": (1920, 1080), "square": (1080, 1080), "portrait": (1080, 1350)}
DEFAULT_DUR = {"timer": 30.0, "comment_cta": 3.0, "board": 30.0, "hook": 2.4, "lower_third": 3.2, "question": 3.5, "behind": 3.0, "popup": 1.8, "chips": 3.0, "checks": 3.5,
               "logos": 3.0, "image": 4.0, "video": 4.0, "stat": 2.6}
AUTO_TR = ["whip", "zoom", "flash", "glitch"]


class Spec:
    def __init__(self, path: Path):
        self.path = path
        self.d = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        self.base = path.resolve().parent

    def __getitem__(self, k): return self.d[k]
    def get(self, k, default=None): return self.d.get(k, default)

    def src(self, key) -> Path:
        p = Path(self.d["sources"][key])
        return p if p.is_absolute() else (self.base / p)


# ---------- chỉnh sửa từ Bàn dựng ----------
def _merge(a: dict, b: dict) -> dict:
    out = dict(a)
    for k, v in (b or {}).items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_edits(sp: "Spec") -> dict:
    """edits.json cạnh reel.yaml (Bàn dựng ghi) + khoá `edits:` trong reel.yaml; file ghi đè khoá.
    beats {"<i>": {text, items, value, label, x, y, scale, t0, t1, hidden}} · add_beats [{do, t0, t1, text…}] · captions {size, y, style, cues {"<i>": "chữ"}}
    segs {"<i>": {zoom, dx, dy, mirror, removed}} · music {gain} · outro {headline, cta}."""
    e = dict(sp.get("edits") or {})
    f = sp.base / "edits.json"
    if f.exists():
        e = _merge(e, json.loads(f.read_text(encoding="utf-8")) or {})
    for k in ("beats", "segs"):
        e[k] = {str(i): v for i, v in (e.get(k) or {}).items()}
    cap = dict(e.get("captions") or {}); cap["cues"] = {str(i): v for i, v in (cap.get("cues") or {}).items()}
    e["captions"] = cap
    return e


TEXT_KEYS = ("text", "items", "value", "label", "name", "role", "title", "headline", "cta", "keyword", "note", "sub")
MOTION_KEYS = ("anim", "exit", "follow")


# ---------- neo thời gian theo lời nói ----------
class Timeline:
    def __init__(self, words: list[dict], total: float):
        self.words, self.total = words, total
        self.toks = [wordsmod.norm(w["w"]) for w in words]

    def find(self, phrase: str, after: float = -1) -> tuple[float, float]:
        m = re.match(r"^(.*?)(?:#(\d+))?\s*([+-]\s*[\d.]+)?$", phrase.strip())
        text, occ, off = m.group(1).strip(), int(m.group(2) or 1), float((m.group(3) or "0").replace(" ", ""))
        if text in ("start", "đầu", ""): return 0.0 + off, 0.0 + off
        if text in ("end", "cuối"): return self.total + off, self.total + off
        pat = [wordsmod.norm(x) for x in text.split()]
        pat = [p for p in pat if p]
        hits = []
        for i in range(len(self.toks) - len(pat) + 1):
            if self.toks[i:i + len(pat)] == pat and self.words[i]["t0"] >= after - 1e-3:
                hits.append((self.words[i]["t0"], self.words[i + len(pat) - 1]["t1"]))
        if not hits:
            # khớp lỏng: cụm ghép liền (vd "unitutor" vs "uni tutor")
            joined = "".join(pat)
            for i in range(len(self.toks)):
                acc = ""
                for j in range(i, min(i + 4, len(self.toks))):
                    acc += self.toks[j]
                    if acc == joined and self.words[i]["t0"] >= after - 1e-3:
                        hits.append((self.words[i]["t0"], self.words[j]["t1"])); break
        if len(hits) < occ:
            raise ValueError(f"không tìm thấy lời '{text}' (lần {occ}) trong transcript — xem file *.transcript.txt")
        a, b = hits[occ - 1]
        return a + off, b + off

    def at(self, v) -> float:
        return float(v) if isinstance(v, (int, float)) else self.find(str(v))[0]

    def until(self, v, t0: float, kind: str) -> float:
        if v is None: return min(self.total, t0 + DEFAULT_DUR.get(kind, 2.5))
        if isinstance(v, (int, float)): return float(v)
        s = str(v).strip()
        if re.fullmatch(r"\+\s*[\d.]+", s): return t0 + float(s[1:])
        return self.find(s, after=t0)[1] + 0.15


# ---------- phụ đề ----------
END_P = {"nhé", "nha", "nhá", "ạ", "à", "đó", "đấy", "nhỉ", "luôn", "rồi", "thôi", "vậy", "ha", "hen", "nè", "á"}
START_W = {"hãy", "nhưng", "nên", "vì", "còn", "thì", "để", "nếu", "khi", "mà", "và", "các", "bạn"}


def make_cues(words, max_words=6, gap=0.3, max_dur=2.8):
    """chia phụ đề theo nhịp nói: ngắt ở khoảng nghỉ, sau từ đệm cuối câu (nhé, nha…), trước từ mở câu (hãy, nhưng…);
    không để cụm 1 từ mồ côi."""
    cues, buf = [], []
    for i, w in enumerate(words):
        buf.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        nn = wordsmod.norm(nxt["w"]) if nxt else ""
        soft = len(buf) >= 3 and (w["w"].lower() in END_P or (nxt is not None and nxt["w"].lower() in START_W and len(buf) >= 4))
        brk = (len(buf) >= max_words or nxt is None or (nxt["t0"] - w["t1"] > gap and len(buf) >= 2) or w["w"].endswith((".", "?", "!", ","))
               or soft or buf[-1]["t1"] - buf[0]["t0"] > max_dur or (nxt is not None and nxt.get("range") != w.get("range")))
        if (len(buf) >= max_words - 1 and nxt is not None and nxt["w"].lower() in END_P and not soft
                and nxt.get("range") == w.get("range") and nxt["t0"] - w["t1"] <= gap):
            brk = False  # để từ đệm "nhé/nha" ở cùng dòng
        # đủ số từ nhưng từ kế tiếp khép cụm (ngay sau nó là từ mở câu / hết lời) → cho thêm 1 từ
        n2 = words[i + 2] if i + 2 < len(words) else None
        if (len(buf) == max_words and nxt is not None and nxt.get("range") == w.get("range") and nxt["t0"] - w["t1"] <= gap
                and (n2 is None or n2["w"].lower() in START_W or n2["t0"] - nxt["t1"] > gap)):
            brk = False
        if len(buf) > max_words + 1: brk = True
        _ = nn
        if brk:
            t1 = min(w["t1"] + 0.25, nxt["t0"] - 0.02) if nxt else w["t1"] + 0.4
            cues.append((buf[0]["t0"], max(t1, w["t1"]), buf)); buf = []
    return cues


def cap_text(w: str, first: bool) -> str:
    return (w[:1].upper() + w[1:]) if first else w


def write_srt(cues, path: Path):
    def ts(t):
        h, r = divmod(max(t, 0), 3600); m, s = divmod(r, 60)
        return f"{int(h):02d}:{int(m):02d}:{s:06.3f}".replace(".", ",")
    out = []
    for i, (a, b, ws) in enumerate(cues, 1):
        out.append(f"{i}\n{ts(a)} --> {ts(b)}\n" + " ".join(cap_text(w["w"], j == 0) for j, w in enumerate(ws)) + "\n")
    path.write_text("\n".join(out), encoding="utf-8")


class _Zone:
    """vùng cấm (mặt người nói) dùng như một lớp đã đặt."""
    behind, z, group = False, 99, -1

    def __init__(self, x, y, w, h, t0, t1):
        self.pos, self.size, self.t0, self.t1 = (x, y), (int(w) + 60, int(h) + 60), t0, t1


def _box(o):
    w, h = o.size
    return o.pos[0] - w / 2 + 30, o.pos[1] - h / 2 + 30, o.pos[0] + w / 2 - 30, o.pos[1] + h / 2 - 30


def place(ovs, margin=16, zones=(), hide=None):
    """tránh đè: nhóm đồ hoạ (cùng 1 nhịp) hiện sau mà chồng lên lớp đang hiện hoặc lên mặt → dời cả nhóm xuống dưới.
    Nếu dời xuống chạm vùng phụ đề (> 70% khung) thì thử dời lên trên vật cản."""
    placed = [z for z in zones if not z.behind]
    groups: dict = {}
    for o in [o for o in ovs if not o.behind and o.z >= 2]:
        groups.setdefault(getattr(o, "group", id(o)), []).append(o)
    for g in sorted(groups.values(), key=lambda g: min(o.t0 for o in g)):
        t0, t1 = min(o.t0 for o in g), max(o.t1 for o in g)
        orig = [o.pos for o in g]
        results = []
        for direction in (1, -1):
            for o, p0 in zip(g, orig): o.pos = p0
            ok = True
            for _ in range(8):
                bx = [_box(o) for o in g]
                X0, Y0, X1, Y1 = min(b[0] for b in bx), min(b[1] for b in bx), max(b[2] for b in bx), max(b[3] for b in bx)
                hit = None
                for p in placed:
                    if p.t1 <= t0 + 0.05 or p.t0 >= t1 - 0.05: continue
                    px0, py0, px1, py1 = _box(p)
                    if X0 < px1 and px0 < X1 and Y0 < py1 and py0 < Y1: hit = (py0, py1); break
                if hit is None: break
                dy = (hit[1] - Y0 + margin) if direction == 1 else (hit[0] - Y1 - margin)
                for o in g: o.pos = (o.pos[0], o.pos[1] + dy)
            else:
                ok = False
            bx = [_box(o) for o in g]
            inside = max(b[3] for b in bx) <= E.H * 0.72 and min(b[1] for b in bx) >= E.H * 0.06
            inframe = max(b[3] for b in bx) <= E.H * 0.95 and min(b[1] for b in bx) >= E.H * 0.06
            results.append((ok and inside, ok and inframe, [o.pos for o in g]))
            if ok and inside: break
        if not results[-1][0]:  # không chỗ sạch phía trên vùng phụ đề → xuống vùng phụ đề (ẩn phụ đề lúc đó), không thì giữ gốc
            pick = next((r[2] for r in results if r[1]), None)
            for o, p in zip(g, pick or orig): o.pos = p
            if pick is not None and hide is not None: hide.append((t0, t1))
        placed += g


# ---------- dựng ----------
def build(spec_path: Path, out_dir: Path | None = None, sheet_only: bool = False, transcript_only: bool = False, log=print,
          editor_only: bool = False, quality: str | None = None):
    """editor_only: chỉ xuất dữ liệu Bàn dựng (timeline.json + proxy.mp4), không render hình đầy đủ.
    quality: preview (720p nhẹ để duyệt) · 720p · 1080p (mặc định) · 4k — đồ hoạ tự co giãn theo cạnh ngắn."""
    from ..common import scaled, set_quality
    sp = Spec(spec_path)
    ed = load_edits(sp)
    if ed.get("beats") or ed.get("segs") or ed.get("captions", {}).get("cues") or ed.get("music") or ed.get("outro"):
        log(f"áp chỉnh sửa Bàn dựng: {len(ed.get('beats', {}))} đồ hoạ, {len(ed.get('segs', {}))} đoạn, "
            f"{len(ed['captions'].get('cues', {}))} phụ đề")
    out_dir = out_dir or (sp.base / "output")
    out_dir.mkdir(parents=True, exist_ok=True)
    cache = sp.base / ".reel-cache"; cache.mkdir(exist_ok=True)
    name = sp.get("name") or spec_path.stem
    fmt = sp.get("format", "vertical")
    W, H = FORMATS.get(fmt, FORMATS["vertical"])
    if re.fullmatch(r"\d+x\d+", str(fmt)): W, H = (int(v) for v in str(fmt).split("x"))
    qk = set_quality(quality or sp.get("quality"))
    W, H = scaled(W, H, qk["key"])
    fname = name + qk["suffix"]
    b = brandmod.load(sp.get("brand"), sp.get("sub_brand"), sp.get("title", ""))
    E.setup(W, H, b)

    # 1) lời nói từng clip → cắt → EDL
    cutopt = {"silence": 0.35, "fillers": True, "retakes": True, **(sp.get("cut") or {})}
    clips = sp.get("clips") or [{"src": k} for k in sp["sources"]]
    cam_opt = {"auto": True, "shake": 0.8, "zoom": [1.0, 1.08], "push": 0.04, "punch_every": 5.0, **(sp.get("camera") or {})}
    segs, all_words, edl = [], [], []
    t_out = 0.0
    transcript = []
    mirror_all = sp.get("mirror", False)
    seg_counter = [0]  # chỉ số đoạn toàn cục (khớp `segs` trong timeline.json / edits.json)
    for ci, c in enumerate(clips):
        path = sp.src(c["src"])
        ws = wordsmod.get(path, cache, b, sp.get("fix"))
        transcript.append(f"## clip {ci + 1} — {c['src']} ({path.name})\n" + wordsmod.pretty(ws))
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                                   capture_output=True, text=True).stdout.strip())
        tl_src = Timeline(ws, dur)
        lo = tl_src.find(str(c["from"]))[0] if isinstance(c.get("from"), str) else float(c.get("from", 0))
        hi = tl_src.find(str(c["to"]), after=lo)[1] + 0.05 if isinstance(c.get("to"), str) else float(c.get("to", dur))
        if c.get("raw"):  # không cắt: giữ nguyên đoạn
            ranges = [(lo, hi)]
            ow = [{**w, "src_t0": w["t0"], "t0": w["t0"] - lo, "t1": w["t1"] - lo, "range": 0} for w in ws if lo <= w["t0"] <= hi]
            st = {"src": round(hi - lo, 2), "out": round(hi - lo, 2), "cuts": 0}
        else:
            ranges, ow, st = cutmod.plan(ws, dur, keep=(lo, hi), **{k: cutopt[k] for k in ("silence", "fillers", "retakes")})
        log(f"clip {ci + 1} {c['src']}: {st}")
        mir = c.get("mirror", mirror_all)
        mids = [(a + bb) / 2 for a, bb in ranges][:6] or [(lo + hi) / 2]
        fb = segmod.face_box(path, mids, W, H, mir)
        anchor = (fb[0], fb[1]) if fb else (0.5, 0.38)
        face = fb
        log(f"  mặt: {fb}")
        zooms = cam_opt["zoom"]
        rstart: list = []   # giờ ra (output) của từng đoạn, None = đã xoá
        rseg: list = []     # chỉ số seg của từng đoạn
        roff, acc = [], 0.0  # vị trí đoạn trong thời gian đã cắt của clip
        first_kept = True
        for k, (a, bb) in enumerate(ranges):
            roff.append(acc); acc += bb - a
            gi = seg_counter[0]; seg_counter[0] += 1
            se = ed["segs"].get(str(gi)) or {}
            if se.get("removed"):
                rstart.append(None); rseg.append(None); continue
            z = zooms[k % len(zooms)] if cam_opt["auto"] else 1.0
            if se.get("zoom") is not None: z = float(se["zoom"])
            cam = dict(scale0=z, scale1=z + cam_opt["push"], shake=cam_opt["shake"], ax=anchor[0], ay=anchor[1], punches=[], moves=[])
            cam.update(c.get("camera") or {})
            if se.get("zoom") is not None: cam.update(scale0=z, scale1=z + cam_opt["push"])
            if se.get("dx") is not None: cam["x"] = float(se["dx"]) * W
            if se.get("dy") is not None: cam["y"] = float(se["dy"]) * H
            tr = "cut"
            if first_kept and ci > 0:
                tr = c.get("transition", AUTO_TR[(ci - 1) % len(AUTO_TR)])
            first_kept = False
            sg = E.Seg(path, a, bb, cam, tr=tr, name=f"c{ci + 1}r{k + 1}", mirror=bool(se.get("mirror", c.get("mirror", mirror_all))))
            sg.out0 = t_out; sg.clip = ci; sg.face = face; sg.gi = gi; sg.srckey = c["src"]
            rstart.append(t_out); rseg.append(len(segs)); segs.append(sg)
            edl.append({"clip": ci + 1, "src": c["src"], "in": a, "out": bb, "t": round(t_out, 3), "i": gi})
            t_out += bb - a
        for w in ow:
            r = w["range"]
            if rstart[r] is None: continue
            all_words.append({**w, "t0": round(rstart[r] + w["t0"] - roff[r], 3), "t1": round(rstart[r] + w["t1"] - roff[r], 3),
                              "range": (ci, r), "seg": rseg[r]})
    speech_end = t_out
    (out_dir / f"{name}.transcript.txt").write_text("\n\n".join(transcript), encoding="utf-8")
    (out_dir / f"{name}.edit.txt").write_text(wordsmod.pretty(all_words), encoding="utf-8")
    (out_dir / f"{name}.words.json").write_text(json.dumps([{k: w[k] for k in ("w", "t0", "t1") if k in w} | ({"fix": True} if w.get("fix") else {})
                                                            | {"r": list(w["range"]) if isinstance(w.get("range"), tuple) else w.get("range")} for w in all_words],
                                                           ensure_ascii=False), encoding="utf-8")
    log(f"transcript → {out_dir / (name + '.transcript.txt')} · sau cắt: {speech_end:.1f}s")
    if transcript_only: return out_dir / f"{name}.edit.txt"

    # 2) outro
    oc = sp.get("outro")
    if oc and ed.get("outro"): oc = {**oc, **{k: v for k, v in ed["outro"].items() if v is not None}}
    logo = b.logo if b else None
    if oc:
        od = float(oc.get("dur", 4.0))
        plate = cache / f"outro_{W}x{H}.mp4"
        png = gfx.outro_plate(cache / f"outro_{W}x{H}.png", logo, "", "")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(png), "-t", f"{od + 0.5:.2f}", "-r", "30",
                        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(plate)], check=True)
        sg = E.Seg(plate, 0, od, dict(scale0=1.0, scale1=1.0), tr=oc.get("transition", "flash"), name="outro")
        sg.out0 = t_out; sg.clip = -1; segs.append(sg); t_out += od
    total = t_out
    tl = Timeline(all_words, speech_end)

    # 3) đồ hoạ theo nhịp lời nói
    ovs, sfx, hide, leaks, flashes = [], [], [], [], []
    if logo and sp.get("watermark", True):
        o, _ = gfx.watermark(0.2, speech_end - 0.05, logo); ovs += o
    beat_ovs = []  # (chỉ số beat, kind, beat, [Ov]) — cho timeline.json
    all_beats = list(sp.get("beats") or [])
    for a in ed.get("add_beats") or []:  # đồ hoạ mới thêm từ Bàn dựng (gợi ý được chấp nhận): t0/t1 theo giây sau cắt
        if not a.get("do") or a.get("do") not in gfx.KINDS and a.get("do") not in ("punch", "flash", "sfx"): continue
        t0a = float(a.get("t0", 0)); nb = {"at": t0a, "do": a["do"], "until": float(a.get("t1", t0a + 2.5)), "auto": True}
        nb.update({k: a[k] for k in TEXT_KEYS + MOTION_KEYS + ("color", "name") if a.get(k) is not None})
        all_beats.append(nb)
    sp.d["_beats_all"] = all_beats
    for bi, bt0 in enumerate(all_beats):
        be = ed["beats"].get(str(bi)) or {}
        if be.get("hidden"): continue
        bt = {**bt0, **{k: be[k] for k in TEXT_KEYS if be.get(k) is not None}, **{k: be[k] for k in MOTION_KEYS if be.get(k)}}
        kind = bt["do"]
        any_removed = any((v or {}).get("removed") for v in ed["segs"].values())
        try:
            t0 = float(be["t0"]) if be.get("t0") is not None else tl.at(bt.get("at", 0))
            if kind not in ("punch", "flash", "leak", "sfx"):
                t1_ = float(be["t1"]) if be.get("t1") is not None else tl.until(bt.get("until"), t0, kind)
        except ValueError as e:
            if not any_removed: raise
            log(f"⚠ bỏ đồ hoạ #{bi} ({kind}): lời neo nằm trong đoạn đã xoá — {e}"); continue
        if kind == "punch":
            for sg in segs:
                if sg.out0 <= t0 < sg.out0 + sg.dur: sg.cam["punches"].append((t0 - sg.out0, bt.get("amount", 0.08), bt.get("hold", 1.6)))
            sfx.append((t0, bt.get("sfx", "whoosh_low"), -14)); continue
        if kind == "flash": flashes.append((t0, bt.get("dur", 0.18))); sfx.append((t0, bt.get("sfx", "impact"), -12)); continue
        if kind == "leak": leaks.append((t0 - 0.3, t0 + 0.5, bt.get("side", "r"))); continue
        if kind == "sfx": sfx.append((t0, bt["name"], bt.get("db", -10))); continue
        t1 = max(t1_, t0 + 0.3)
        args = {k: v for k, v in bt.items() if k not in ("at", "do", "until", "sfx", "auto", "why", "anim", "exit", "follow")}
        if kind in ("board", "checks") and args.get("marks"):
            args["marks"] = [tl.at(m) for m in args["marks"]]
        if kind == "timer" and "start" not in args:
            args["start"] = round(t1 - t0, 2)
        if kind == "logos":
            args["files"] = [str((sp.base / f) if not Path(f).is_absolute() else f) if not str(f).startswith("brand:") else
                             str(b.dir / "logos" / (str(f)[6:] + ".png")) for f in args.get("files", [])]
        if kind in ("image", "video"):
            p = Path(args["path"]); args["path"] = str(p if p.is_absolute() else sp.base / p)
            if E.H > E.W and bt.get("split", True):  # dọc: đẩy người xuống nửa dưới
                for sg in segs:
                    if sg.out0 - 0.5 < t1 and sg.out0 + sg.dur > t0:
                        sg.cam["moves"].append((t0 - sg.out0, t1 - sg.out0, 0.19 * E.H, 0.0))
        if kind == "behind" and "x" not in bt:
            sg = next((g for g in segs if g.out0 <= t0 < g.out0 + g.dur), None)
            if sg is not None and getattr(sg, "face", None):
                fx = sg.face[0]
                if abs(fx - 0.5) > 0.12:  # mặt lệch một bên → chữ nằm phía trống, chỉ khuất một phần
                    edge = fx + sg.face[2] / 2 if fx < 0.5 else 1 - (fx - sg.face[2] / 2)
                    args["x"] = (edge + 1) / 2 if fx < 0.5 else (1 - edge) / 2
                    args["fit"] = min(0.94, (1 - edge) * 1.5)
        o, s = gfx.KINDS[kind](t0, t1, **args)
        moved = be.get("x") is not None or be.get("y") is not None
        if be.get("scale") and float(be["scale"]) != 1.0:
            k_ = float(be["scale"]); cx, cy = o[0].pos if o else (0, 0)
            for x in o:
                if isinstance(x, E.VidOv): continue
                x.im = x.im.resize((max(1, int(x.im.width * k_)), max(1, int(x.im.height * k_))), gfx.Image.LANCZOS)
                x.rgb, x.a = E.to_np(x.im); x._blur = {}
                x.pos = (cx + (x.pos[0] - cx) * k_, cy + (x.pos[1] - cy) * k_)
        if moved and o:  # dời cả nhóm: tâm lớp đầu → (x, y) tỉ lệ khung; không tự né nữa
            cx, cy = o[0].pos
            nx = float(be["x"]) * E.W if be.get("x") is not None else cx
            ny = float(be["y"]) * E.H if be.get("y") is not None else cy
            for x in o: x.pos = (x.pos[0] + nx - cx, x.pos[1] + ny - cy)
        for x in o:
            if bt.get("anim"): x.anim = bt["anim"]
            if bt.get("exit"): x.out = bt["exit"]
            x.group = id(bt); x.free = moved or ("y" in bt) or kind in ("behind", "image", "video", "question", "lower_third")
            if bt.get("follow"): x.follow = str(bt["follow"]); x.free = True
        ovs += o
        beat_ovs.append((bi, kind, bt, o))
        if bt.get("sfx") is not False: sfx += [(a, (bt["sfx"] if isinstance(bt.get("sfx"), str) else n), g) for a, n, g in s]
        if kind in ("question",) or bt.get("hide_captions"): hide.append((t0, t1))
        if kind in ("image", "video"): hide.append((t0, t1)) if E.H <= E.W else None
    zones = []
    for sg in segs:
        if getattr(sg, "face", None) and sg.clip >= 0:
            fx, fy, fw, fh = sg.face
            z = max(sg.cam.get("scale0", 1), sg.cam.get("scale1", 1))  # zoom làm mặt to ra
            zones.append(_Zone(fx * E.W, fy * E.H, fw * E.W * z * 1.1, fh * E.H * z * 1.25, sg.out0, sg.out0 + sg.dur))
    fixed = [o for o in ovs if getattr(o, "free", False)]
    place([o for o in ovs if not getattr(o, "free", False)], zones=(zones if sp.get("avoid_face", True) else []) + fixed, hide=hide)
    # punch tự động vào từ khoá (giãn cách ≥ punch_every giây) — che bớt cảm giác tĩnh
    kw = {k.lower() for k in ((sp.get("captions") or {}).get("keywords") or [])}
    kw |= {w["w"].lower() for w in all_words if w.get("fix")}
    if cam_opt["auto"] and cam_opt["punch_every"]:
        last = -99.0
        for w in all_words:
            if w["w"].lower() in kw and w["t0"] - last >= cam_opt["punch_every"] and w["t0"] > 0.8:
                sg = segs[w["seg"]]
                if w["t0"] - sg.out0 < sg.dur - 0.6:
                    sg.cam["punches"].append((w["t0"] - sg.out0, 0.06, 1.2)); last = w["t0"]
    # chuyển cảnh giữa các clip: loé sáng + tiếng
    TRS = {"whip": "swoosh_fast", "zoom": "whoosh", "flash": "impact", "glitch": "error"}
    for sg in segs[1:]:
        if sg.tr in TRS:
            sfx.append((sg.out0 - 0.08, TRS[sg.tr], -12)); leaks.append((sg.out0 - 0.35, sg.out0 + 0.45, "r" if len(leaks) % 2 else "l"))
    if oc:
        so = segs[-1].out0
        contact = oc.get("contact", "")
        if contact == "auto": contact = (b.sub_data.get("contact", "") if b else "")
        o, s = gfx.outro(so, total, logo, oc.get("headline", ""), oc.get("cta", "Inbox ngay"), contact); ovs += o; sfx += s

    # 4) phụ đề
    copt = {"style": "box", "max_words": 6 if H > W else 8, "y": 0.75 if H > W else 0.86, "size": None, "karaoke": True,
            **(sp.get("captions") or {})}
    copt.update({k: v for k, v in ed["captions"].items() if k in ("size", "y", "style") and v is not None})
    raw_cues = make_cues(all_words, copt["max_words"])
    for ci_, txt in ed["captions"].get("cues", {}).items():  # sửa chữ phụ đề: chia lại thời gian từng từ theo độ dài
        i_ = int(ci_)
        if not (0 <= i_ < len(raw_cues)) or txt is None: continue
        a, bb, ws = raw_cues[i_]
        nw = str(txt).split()
        if not nw: raw_cues[i_] = (a, a + 0.01, []); continue
        s0, s1 = ws[0]["t0"], ws[-1]["t1"]
        L = sum(len(x) + 1 for x in nw); acc = 0.0; new_ws = []
        for x in nw:
            w0 = s0 + (s1 - s0) * acc / L; acc += len(x) + 1
            new_ws.append({"w": x, "t0": round(w0, 3), "t1": round(s0 + (s1 - s0) * acc / L, 3)})
        raw_cues[i_] = (a, bb, new_ws)
    raw_cues = [c_ for c_ in raw_cues if c_[2]]
    cues = [(a, bb, [(cap_text(w["w"], j == 0), w["t0"], w["t1"]) for j, w in enumerate(ws)], kw) for a, bb, ws in raw_cues]
    caps = None
    cap_size = int(copt["size"] or gfx.S(56 if copt["style"] == "bold" else 52))
    if copt["style"] != "none":
        caps = E.Captions(cues, int(H * float(copt["y"])), size=cap_size,
                          style=copt["style"], hide=hide, karaoke=copt["karaoke"])
    write_srt(raw_cues, out_dir / f"{name}.srt")

    # 5) mask chữ sau người
    behind = [o for o in ovs if o.behind]
    if behind and segmod.available() and not editor_only:
        for sg in segs:
            if sg.clip < 0: continue
            for o in behind:
                a, bb = max(o.t0, sg.out0), min(o.t1, sg.out0 + sg.dur)
                if bb <= a: continue
                s0, s1 = sg.tin + a - sg.out0, sg.tin + bb - sg.out0
                f = cache / f"mask_{Path(sg.src).stem}_{s0:.2f}_{s1:.2f}_{W}x{H}.npy"
                log(f"mask {sg.name} {s0:.2f}-{s1:.2f}")
                segmod.run(Path(sg.src), f, s0, s1, W, H)
                sg.masks.append((str(f), s0, s1))
    elif behind:
        log("⚠ thiếu models/u2net_human_seg.onnx → chữ 'sau người' sẽ nằm trước người (chạy setup/download_models.sh)")

    # 5b) điểm tay cho đồ hoạ `follow: hand`
    fol = [o for o in ovs if getattr(o, "follow", None)]
    if fol and handmod.available() and not editor_only:
        done = set()
        for sg in segs:
            if sg.clip < 0: continue
            for o in fol:
                a, bb = max(o.t0 - 0.1, sg.out0), min(o.t1 + 0.1, sg.out0 + sg.dur)
                if bb <= a: continue
                s0, s1 = sg.tin + a - sg.out0, sg.tin + bb - sg.out0
                key = (sg.name, round(s0, 2), round(s1, 2), o.follow)
                if key in done: continue
                done.add(key)
                side = {"hand_l": "l", "hand_r": "r"}.get(o.follow, "")
                f = cache / f"hand_{Path(sg.src).stem}_{s0:.2f}_{s1:.2f}_{side or 'a'}_{W}x{H}.npy"
                log(f"bám tay {sg.name} {s0:.2f}-{s1:.2f}")
                handmod.run(Path(sg.src), f, s0, s1, W, H, side=side)
                sg.hands.append((str(f), s0, s1, o.follow))
    elif fol:
        log("⚠ thiếu models/hand_landmarker.task hoặc mediapipe → chữ theo tay đứng yên (chạy setup/download_models.sh)")

    music_opt = sp.get("music")
    if music_opt and (ed.get("music") or {}).get("gain") is not None: music_opt = {**music_opt, "gain": float(ed["music"]["gain"])}
    tl_path = write_timeline(out_dir / f"{name}.timeline.json", W, H, total, segs, beat_ovs, raw_cues, copt, cap_size, music_opt, oc,
                             speech_end, sp, name)
    log(f"timeline → {tl_path}")
    if editor_only:
        mix = audio(segs, total, sfx, music_opt, cache, sp.get("voice_gain") or [], passthrough=bool((sp.get("audio") or {}).get("passthrough")))
        px = make_proxy(segs, mix, total, out_dir / f"{name}.proxy.mp4", W, H, cache, log)
        log(f"PROXY → {px}")
        return px
    look = {"grade": True, "vignette": True, "grain": True, **(sp.get("look") or {})}
    json.dump({"total": total, "speech_end": speech_end, "edl": edl, "sfx": sfx}, open(out_dir / f"{name}.edl.json", "w"),
              ensure_ascii=False, indent=1)

    # 6) xem nhanh: contact sheet ở các mốc đồ hoạ
    if sheet_only:
        ts = sorted({round(o.t0 + min(0.9, (o.t1 - o.t0) / 2), 2) for o in ovs if o.t1 - o.t0 < 30} | {round(sg.out0 + 0.4, 2) for sg in segs})
        ts = [t for t in ts if t < total][:24]
        tmpd = cache / "sheet"; shutil.rmtree(tmpd, ignore_errors=True); tmpd.mkdir()
        _, _, shots = E.render(segs, ovs, tmpd / "f", caps, look=look, leaks=leaks, flashes=flashes,
                               frames=[int(t * E.FPS) for t in ts], log=log)
        sheet = out_dir / f"{name}_sheet.jpg"
        cols = 6 if H > W else 4
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-pattern_type", "glob", "-i", str(tmpd / "f_*.jpg"),
                        "-vf", f"scale={360 if H > W else 480}:-2,tile={cols}x{math.ceil(len(shots) / cols)}:padding=6:color=white",
                        "-frames:v", "1", str(sheet)], check=True)
        log(f"SHEET → {sheet} ({len(shots)} khung: {', '.join(f'{t:.1f}s' for t in ts)})")
        return sheet

    # 7) hình
    # cache hình: cùng spec + cùng file nguồn + cùng mã engine → dùng lại (sửa nhạc/SFX không phải render lại)
    import hashlib
    hsh = hashlib.sha1(spec_path.read_bytes())
    if (sp.base / "edits.json").exists(): hsh.update((sp.base / "edits.json").read_bytes())
    for f in sorted(Path(__file__).parent.glob("*.py")): hsh.update(f.read_bytes())
    for k in sp["sources"]:
        st_ = sp.src(k).stat(); hsh.update(f"{k}{st_.st_size}{int(st_.st_mtime)}".encode())
    hsh.update(json.dumps(sp.get("music"), sort_keys=True, default=str).encode() * 0)
    hsh.update(f"{W}x{H}/{qk['crf']}".encode())
    key = hsh.hexdigest()[:12]
    vid = cache / f"video_{key}.mp4"
    if vid.exists():
        log(f"hình: dùng lại bản đã render ({vid.name})")
    else:
        tmpv = cache / "video.tmp.mp4"
        E.render(segs, ovs, tmpv, caps, look=look, leaks=leaks, flashes=flashes, log=log)
        # giữ 3 bản gần nhất (bản xem trước + bản cuối không xoá lẫn nhau)
        for old in sorted(cache.glob("video_*.mp4"), key=lambda f: f.stat().st_mtime)[:-2]: old.unlink()
        tmpv.replace(vid)
    # 8) tiếng
    mix = audio(segs, total, sfx, music_opt, cache, sp.get("voice_gain") or [], passthrough=bool((sp.get("audio") or {}).get("passthrough")))
    try:
        make_proxy(segs, mix, total, out_dir / f"{name}.proxy.mp4", W, H, cache, log)
    except Exception as e:  # noqa: BLE001 — proxy chỉ để xem trước, không chặn bản chính
        log(f"⚠ không tạo được proxy: {e}")
    mix = _master(mix, log)
    final = out_dir / f"{fname}.mp4"
    tmp = out_dir / f"{fname}.tmp.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid), "-i", str(mix), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(tmp)], check=True)
    tmp.replace(final)
    lufs = subprocess.run(["ffmpeg", "-i", str(final), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", lufs)
    log(f"DONE {final} · {W}x{H} · {total:.1f}s · LUFS {m[-1] if m else '?'}")
    if qk["key"] == "preview":  # bản xem trước: người duyệt xem bằng mắt, không soi lỗi tự động
        return final
    try:  # trợ lý soi lỗi tự chạy sau mỗi lần dựng → <tên>_qc.md cạnh video
        from .. import qc
        tlf = out_dir / f"{name}.timeline.json"
        rep = qc.audit(final, tlf if tlf.exists() else None)
        (out_dir / f"{fname}_qc.md").write_text(qc.report_md(rep), encoding="utf-8")
        (out_dir / f"{fname}_qc.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
        log(f"SOI LỖI: {rep['loi']} lỗi, {rep['canh_bao']} cảnh báo → {name}_qc.md")
        for i in rep["issues"][:8]:
            log(f"  [{i['muc']}] {'' if i['t'] is None else str(i['t']) + 's · '}{i['loi']}" + (f" → {i['sua']}" if i["sua"] else ""))
    except Exception as e:  # noqa: BLE001
        log(f"⚠ soi lỗi: {e}")
    return final


def write_timeline(path: Path, W, H, total, segs, beat_ovs, raw_cues, copt, cap_size, music, oc, speech_end, sp, name) -> Path:
    """dữ liệu cho Bàn dựng trên trang studio: toạ độ x/y theo tỉ lệ khung (tâm lớp đầu của nhóm), w/h theo px."""
    def r(v, n=3): return round(float(v), n)
    out_segs = []
    for sg in segs:
        if sg.clip < 0: continue
        out_segs.append({"i": sg.gi, "out0": r(sg.out0), "dur": r(sg.dur), "tin": r(sg.tin), "tout": r(sg.tout), "src": sg.srckey,
                         "zoom": r(sg.cam.get("scale0", 1.0)), "ax": r(sg.cam.get("ax", 0.5)), "ay": r(sg.cam.get("ay", 0.38)),
                         "dx": r(sg.cam.get("x", 0) / W), "dy": r(sg.cam.get("y", 0) / H), "mirror": bool(sg.mirror)})
    overlays = []
    for bi, kind, bt, o in beat_ovs:
        if not o: continue
        x0 = min(v.pos[0] - v.size[0] / 2 for v in o); x1 = max(v.pos[0] + v.size[0] / 2 for v in o)
        y0 = min(v.pos[1] - v.size[1] / 2 for v in o); y1 = max(v.pos[1] + v.size[1] / 2 for v in o)
        ov = {"beat": bi, "kind": kind, "t0": r(min(v.t0 for v in o)), "t1": r(max(v.t1 for v in o)),
              "x": r(o[0].pos[0] / W, 4), "y": r(o[0].pos[1] / H, 4), "w": int(x1 - x0), "h": int(y1 - y0),
              "cx": r((x0 + x1) / 2 / W, 4), "cy": r((y0 + y1) / 2 / H, 4), "color": bt.get("color"), "behind": bool(o[0].behind)}
        for k in TEXT_KEYS + MOTION_KEYS + ("start", "end"):
            if bt.get(k) is not None: ov[k] = bt[k]
        ov["anim"] = ov.get("anim") or o[0].anim
        overlays.append(ov)
    cues = [{"i": i, "t0": r(a), "t1": r(b), "words": [[w["w"], r(w["t0"]), r(w["t1"])] for w in ws]} for i, (a, b, ws) in enumerate(raw_cues)]
    data = {"name": name, "title": sp.get("title", ""), "mode": sp.get("mode", "reel"), "W": W, "H": H, "fps": E.FPS, "total": r(total), "speech_end": r(speech_end),
            "segs": out_segs, "overlays": overlays, "cues": cues,
            "captions": {"style": copt["style"], "size": cap_size, "y": r(copt["y"])},
            "music": {"gain": (music or {}).get("gain", -21) if music else None, "style": (music or {}).get("style")},
            "outro": ({"t0": r(speech_end), "t1": r(total), "headline": oc.get("headline", ""), "cta": oc.get("cta", "Inbox ngay")} if oc else None),
            "beats": [{k: v for k, v in b_.items() if k in ("at", "do", "until") or k in TEXT_KEYS + MOTION_KEYS} for b_ in (sp.get("_beats_all") or sp.get("beats") or [])]}
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


def make_proxy(segs, mix: Path, total: float, out: Path, W, H, cache: Path, log=print, limit_mb: float = 19.0) -> Path:
    """bản xem trước nhẹ cho Bàn dựng: footage đã cắt theo EDL (chưa đồ hoạ) + tiếng đã trộn; 540x960 / 960x540, ≤ limit_mb."""
    pw, ph = (540, 960) if H > W else (960, 540) if W > H else (720, 720)
    if W * H != 0 and abs(W / H - pw / ph) > 0.02: pw, ph = (int(round(540 * W / H / 2)) * 2, 540) if W > H else (540, int(round(540 * H / W / 2)) * 2)
    kbps = int(min(1600, max(250, limit_mb * 8 * 1024 * 0.92 / max(total, 1) - 96)))
    tmpd = cache / "proxy"; shutil.rmtree(tmpd, ignore_errors=True); tmpd.mkdir()
    parts = []
    for i, sg in enumerate(segs):
        p = tmpd / f"p{i:03d}.mp4"
        if sg.clip < 0:
            cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=white:s={pw}x{ph}:r=30", "-t", f"{sg.dur:.3f}"]
        else:
            vf = f"scale={pw}:{ph}:force_original_aspect_ratio=increase,crop={pw}:{ph},fps=30" + (",hflip" if sg.mirror else "")
            cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{sg.tin:.3f}", "-t", f"{sg.dur:.3f}", "-i", str(sg.src), "-an", "-vf", vf]
        subprocess.run(cmd + ["-c:v", "libx264", "-preset", "veryfast", "-b:v", f"{kbps}k", "-maxrate", f"{int(kbps * 1.3)}k",
                              "-bufsize", f"{kbps * 2}k", "-pix_fmt", "yuv420p", "-g", "30", str(p)], check=True)
        parts.append(p)
    lst = tmpd / "list.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
    tmp = out.with_suffix(".tmp.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(mix), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "96k", "-ac", "2", "-shortest", "-movflags", "+faststart", str(tmp)], check=True)
    tmp.replace(out)
    mb = out.stat().st_size / 1048576
    log(f"proxy {pw}x{ph} · {kbps} kbps · {mb:.1f} MB")
    return out


def audio(segs, total, sfx, music, cache: Path, voice_gain, passthrough: bool = False) -> Path:
    """passthrough: video đã dựng xong (chế độ wrap) — giữ nguyên tiếng gốc (đã có nhạc), không lọc giọng,
    không fade ở chỗ nối liền mạch giữa 2 cảnh."""
    parts = []
    for i, sg in enumerate(segs):
        p = cache / f"a{i:03d}.wav"
        d = sg.dur
        if sg.clip < 0:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{d:.3f}", str(p)], check=True)
        else:
            vols = [f"volume=enable='between(t,{max(a - sg.tin, 0):.3f},{bb - sg.tin:.3f})':volume={g}dB"
                    for (src, a, bb, g) in voice_gain if Path(str(src)).stem == Path(str(sg.src)).stem and bb > sg.tin and a < sg.tout]
            prev_ok = i > 0 and segs[i - 1].src == sg.src and abs(segs[i - 1].tout - sg.tin) < 0.02
            next_ok = i + 1 < len(segs) and segs[i + 1].src == sg.src and abs(segs[i + 1].tin - sg.tout) < 0.02
            fades = [] if not passthrough else None
            if passthrough:
                fades = ([] if prev_ok else ["afade=t=in:d=0.015"]) + ([] if next_ok else [f"afade=t=out:st={max(d - 0.025, 0):.3f}:d=0.025"])
            else:
                fades = [f"afade=t=in:d=0.015,afade=t=out:st={max(d - 0.025, 0):.3f}:d=0.025"]
            af = ",".join(vols + fades) or "anull"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{sg.tin:.3f}", "-t", f"{d:.3f}", "-i", str(sg.src), "-vn", "-af", af,
                            "-ar", "48000", "-ac", "2", str(p)], check=True)
        parts.append(p)
    lst = cache / "alist.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
    voice = cache / "voice.wav"
    chain = ("anull" if passthrough else
             "highpass=f=80,afftdn=nf=-28,equalizer=f=3000:t=q:w=1.2:g=2,acompressor=threshold=-22dB:ratio=3:attack=5:release=90:makeup=2,"
             "loudnorm=I=-16:TP=-1.5:LRA=9")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-af", chain,
                    "-ar", "48000", str(voice)], check=True)
    ins = ["-i", str(voice)]
    flt, mixin = [], ["[v]"]
    flt.append("[0:a]asplit=2[v][vsc]")
    n = 1
    mp = None
    if music:
        mp = music.get("path")
        if not mp:
            try:
                from .. import music as musicmod
                mf = cache / f"music_{music.get('style', 'upbeat')}_{int(total)}.wav"
                mp = mf if mf.exists() else musicmod.bed(music.get("style", "upbeat"), total + 1, mf)
            except Exception as e:  # noqa: BLE001
                print(f"⚠ không tạo được nhạc nền ({e}) → bỏ nhạc"); mp = None
    if music and mp:
        ins += ["-stream_loop", "-1", "-i", str(mp)]
        flt.append(f"[{n}:a]atrim=0:{total:.3f},volume={music.get('gain', -21)}dB,afade=t=in:d=1.0,afade=t=out:st={max(total - 1.5, 0):.3f}:d=1.5[m0]")
        flt.append("[m0][vsc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[m]")
        mixin.append("[m]"); n += 1
    else:
        flt[-1] = "[0:a]anull[v]"
    for (t, nm, g) in sfx:
        f = SFX_DIR / f"{nm}.mp3"
        if not f.exists():
            f = SFX_DIR / f"{nm}.wav"
            if not f.exists(): continue
        ins += ["-i", str(f)]
        d = int(max(t, 0) * 1000)
        flt.append(f"[{n}:a]volume={g}dB,adelay={d}|{d}[s{n}]"); mixin.append(f"[s{n}]"); n += 1
    flt.append("".join(mixin) + f"amix=inputs={len(mixin)}:normalize=0:duration=first,loudnorm=I=-16:TP=-1.5:LRA=11,alimiter=limit=0.84[out]")
    mix = cache / "mix.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(flt), "-map", "[out]", "-ar", "48000", str(mix)], check=True)
    return mix


def _master(mix: Path, log=print) -> Path:
    """chốt âm lượng: đo LUFS + true peak của bản mix (loudnorm 1 lượt lệch với clip ngắn), bù gain về −16 LUFS,
    giới hạn đỉnh ~−2 dBFS chừa chỗ cho AAC (đỉnh liên mẫu) → tổng −16 ±0,5, true peak ≤ −1,5 dBTP."""
    def meas(f):
        e = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(f), "-af", "ebur128=peak=true", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
        i = re.findall(r"I:\s+(-?[\d.]+) LUFS", e); p = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)
        return (float(i[-1]) if i else None), (float(p[-1]) if p else None)
    try:
        I, P = meas(mix)
        if I is None or I < -60: return mix
        if abs(I + 16) <= 0.4 and P is not None and P <= -2.0: return mix
        cur = mix
        for k in range(2):
            out = mix.with_name(mix.stem + f".m{k}.wav")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(cur), "-af",
                            f"volume={-16 - I:.2f}dB,alimiter=limit=0.79:attack=1:release=60:level=false", str(out)], check=True)
            cur = out; I, P = meas(cur)
            if I is None or abs(I + 16) <= 0.4: break
        log(f"master: {I:.1f} LUFS · đỉnh {P:.1f} dBTP")
        return cur
    except Exception as e:  # noqa: BLE001
        log(f"⚠ master âm lượng: {e}")
        return mix
