"""Giao video thẳng từ cloud qua trang studio: cắt file thành mảnh byte ≤ 19 MB (giới hạn asset của artifact là 20 MiB).

    python3 -m vagent.deliver split <video.mp4> [-o dist/deliver] [--mb 19]
    python3 -m vagent.deliver record <manifest.json> <assetId1> <assetId2> ...   → in JSON để ghi vào jobs/<id>.deliver
    python3 -m vagent.deliver join <manifest.json>                               → ghép lại (kiểm tra)

Mảnh đặt tên `<tên>.partNN.mp4` (đuôi .mp4 để kho asset nhận đúng loại video; từng mảnh KHÔNG phát riêng được).
Phiên Claude tải từng mảnh bằng Artifact (publish, url trang studio, asset: true, file_paths=[...]) → lấy id từng mảnh
theo đúng thứ tự → ghi `jobs/<id>.deliver = {name, size, mime, sha1, parts: [assetId...], at}`.
Trang ghép: fetch("/_blob/"+id) từng mảnh → new Blob(parts, {type: mime}) → downloads.save({filename: name, data: blob}).
Bản xem trước Bàn dựng: proxy.mp4 (≤ 19 MB, một mảnh) + timeline.json (asset JSON) → `jobs/<id>.editor = {proxy, timeline}`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import time
from pathlib import Path

PART_MB = 19.0


def split(video: Path, out_dir: Path | None = None, mb: float = PART_MB) -> Path:
    video = Path(video)
    out_dir = Path(out_dir or video.parent / "deliver")
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob(f"{video.stem}.part*.mp4"): old.unlink()
    size = video.stat().st_size
    chunk = int(mb * 1024 * 1024)
    parts, h = [], hashlib.sha1()
    with open(video, "rb") as f:
        i = 1
        while True:
            b = f.read(chunk)
            if not b: break
            h.update(b)
            p = out_dir / f"{video.stem}.part{i:02d}.mp4"
            p.write_bytes(b); parts.append({"file": p.name, "size": len(b)}); i += 1
    man = {"name": video.name, "size": size, "mime": mimetypes.guess_type(video.name)[0] or "video/mp4",
           "sha1": h.hexdigest(), "parts": parts}
    mp = out_dir / f"{video.stem}.manifest.json"
    mp.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{video.name}: {size / 1048576:.1f} MB → {len(parts)} mảnh ≤ {mb:g} MB · {mp}")
    for x in parts: print("  ", out_dir / x["file"])
    return mp


def record(manifest: Path, ids: list[str]) -> dict:
    """manifest + id asset (đúng thứ tự mảnh) → giá trị ghi vào jobs/<id>.deliver."""
    m = json.loads(Path(manifest).read_text(encoding="utf-8"))
    if len(ids) != len(m["parts"]):
        raise SystemExit(f"cần {len(m['parts'])} id asset, nhận {len(ids)}")
    return {"name": m["name"], "size": m["size"], "mime": m["mime"], "sha1": m["sha1"], "parts": ids,
            "at": int(time.time() * 1000)}


def join(manifest: Path, out: Path | None = None) -> Path:
    manifest = Path(manifest)
    m = json.loads(manifest.read_text(encoding="utf-8"))
    out = Path(out or manifest.parent / ("joined_" + m["name"]))
    h = hashlib.sha1()
    with open(out, "wb") as f:
        for x in m["parts"]:
            b = (manifest.parent / x["file"]).read_bytes(); h.update(b); f.write(b)
    ok = h.hexdigest() == m["sha1"]
    print(f"{out} · {'khớp sha1' if ok else 'SAI sha1'}")
    if not ok: raise SystemExit(1)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vagent.deliver", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("split"); s.add_argument("video"); s.add_argument("-o", "--out"); s.add_argument("--mb", type=float, default=PART_MB)
    s = sp.add_parser("record"); s.add_argument("manifest"); s.add_argument("ids", nargs="+")
    s = sp.add_parser("join"); s.add_argument("manifest"); s.add_argument("-o", "--out")
    a = ap.parse_args(argv)
    if a.cmd == "split": split(Path(a.video), Path(a.out) if a.out else None, a.mb)
    elif a.cmd == "record": print(json.dumps(record(Path(a.manifest), a.ids), ensure_ascii=False))
    else: join(Path(a.manifest), Path(a.out) if a.out else None)


if __name__ == "__main__":
    main()
