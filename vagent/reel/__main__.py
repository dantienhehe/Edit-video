"""python -m vagent.reel <lệnh>

  words  <video> [--brand unigroup]          transcript từng từ (đã sửa tên riêng) — đọc để viết reel.yaml
  draft  <video...> -o reel.yaml [--brand ..] tạo reel.yaml khởi đầu (hook từ câu đầu, outro, phụ đề, nhạc)
  sheet  <reel.yaml>                          contact sheet các mốc đồ hoạ (nhanh, để duyệt bố cục)
  build  <reel.yaml>                          dựng video hoàn chỉnh → output/<tên>.mp4 + .srt + transcript (+ timeline.json, proxy.mp4)
  editor <reel.yaml>                          chỉ dữ liệu Bàn dựng: output/<tên>.timeline.json + .proxy.mp4 (nhanh, chưa đồ hoạ)
  (chỉnh sửa từ Bàn dựng: edits.json cạnh reel.yaml hoặc khoá `edits:` — xem docs/REEL.md)
"""
from __future__ import annotations

import argparse
from pathlib import Path

import yaml


def suggest_cmd(spec: Path, write: bool):
    import json
    from .build import build
    from .suggest import describe, suggest
    d = yaml.safe_load(spec.read_text(encoding="utf-8")) or {}
    name = d.get("name") or spec.stem
    build(spec, transcript_only=True)
    out = spec.resolve().parent / "output"
    ws = json.loads((out / f"{name}.words.json").read_text(encoding="utf-8"))
    total = ws[-1]["t1"] if ws else 0
    kws = (d.get("captions") or {}).get("keywords") or []
    beats = suggest(ws, total, d.get("hook") or "", d.get("speaker"), kws)
    print(describe(beats))
    if write:
        manual = [b for b in (d.get("beats") or []) if not b.get("auto")]
        hook_manual = any(b.get("do") == "hook" for b in manual)
        auto = [{k: v for k, v in b.items() if k != "t"} for b in beats if not (hook_manual and b["do"] == "hook")]
        d["beats"] = manual + auto
        spec.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=200), encoding="utf-8")
        print(f"→ ghi {len(auto)} beat tự động vào {spec}")
    return beats


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vagent.reel")
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("words"); s.add_argument("video"); s.add_argument("--brand")
    s = sp.add_parser("draft"); s.add_argument("videos", nargs="+"); s.add_argument("-o", "--out", default="reel.yaml")
    s.add_argument("--brand", default="unigroup"); s.add_argument("--sub"); s.add_argument("--format", default="vertical")
    s.add_argument("--title", default="")
    s = sp.add_parser("sheet"); s.add_argument("spec"); s.add_argument("--out")
    s = sp.add_parser("build"); s.add_argument("spec"); s.add_argument("--out")
    s = sp.add_parser("editor"); s.add_argument("spec"); s.add_argument("--out")
    s = sp.add_parser("transcript"); s.add_argument("spec")
    s = sp.add_parser("suggest", help="đề xuất beats theo sổ tay editor (docs/EDITOR.md)"); s.add_argument("spec")
    s.add_argument("--write", action="store_true", help="ghi vào reel.yaml (thay các beat auto cũ, giữ beat tay)")
    a = ap.parse_args(argv)
    from . import words as W
    if a.cmd == "words":
        from .. import brand as brandmod
        b = brandmod.load(a.brand) if a.brand else None
        ws = W.get(Path(a.video), Path(a.video).parent / ".reel-cache", b)
        print(W.pretty(ws))
        return
    if a.cmd == "draft":
        from .. import brand as brandmod
        out = Path(a.out)
        b = brandmod.load(a.brand, a.sub, a.title)
        srcs = {f"c{i + 1}": str(Path(v).resolve()) for i, v in enumerate(a.videos)}
        first = W.get(Path(a.videos[0]), Path(a.videos[0]).parent / ".reel-cache", b)
        sents = W.sentences(first)
        hook = " ".join(first[i]["w"] for i in sents[0][:7]) if sents else a.title
        d = {"name": out.stem, "title": a.title or hook, "brand": a.brand, "sub_brand": (b.sub if b else a.sub), "format": a.format,
             "sources": srcs, "clips": [{"src": k} for k in srcs],
             "cut": {"silence": 0.35, "fillers": True, "retakes": True},
             "camera": {"auto": True, "shake": 0.8},
             "beats": [{"at": "start+0.15", "do": "hook", "text": (a.title or hook).upper(), "until": "+2.4"}],
             "captions": {"style": "box", "keywords": []},
             "music": {"style": "upbeat", "gain": -21},
             "outro": {"headline": a.title or "", "cta": "Inbox ngay", "contact": "auto", "dur": 4}}
        d["beats"] = []
        if a.title: d["hook"] = a.title
        out.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=200), encoding="utf-8")
        suggest_cmd(out, True)
        print(f"→ {out}")
        return
    from .build import build
    if a.cmd == "suggest":
        suggest_cmd(Path(a.spec), a.write); return
    if a.cmd == "transcript":
        build(Path(a.spec), transcript_only=True); return
    build(Path(a.spec), Path(a.out) if getattr(a, "out", None) else None, sheet_only=(a.cmd == "sheet"), editor_only=(a.cmd == "editor"))


if __name__ == "__main__":
    main()
