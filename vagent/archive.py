"""Đóng gói một dự án video để lưu trên Drive và sửa tiếp ở phiên khác, không dựng lại từ đầu.

    python3 -m vagent.archive pack projects/<slug>/project.yaml [--version 2] [--code RG-001]
        → projects/<slug>/dist/
            xuat-ban/   <video>.mp4, .srt, contact sheet
            source/     project.yaml, script.txt, build-cache.tar.gz (cảnh đã render + giọng đã đọc)
            README.md   tóm tắt + bảng cảnh + cách sửa
            project.json  manifest máy đọc (cảnh, thời lượng, phiên bản, file)
    python3 -m vagent.archive restore <build-cache.tar.gz> projects/<slug>
        → giải nén build/ và giọng đọc vào cache; sau đó `vagent.build --only <cảnh>` chỉ dựng lại cảnh cần sửa.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import tarfile
from pathlib import Path

import subprocess

import yaml

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache"
SKIP = (".remotion.mp4", "picture.mp4", "muxed.mp4", "mix.wav", "narration.wav")
LIMIT = 7_000_000  # Drive connector: ~7.5 MB of file per call (10 MB request incl. encoding)


def _fit_mp4(src: Path, dst: Path) -> str:
    """Copy src, or re-encode it to fit LIMIT (same size/fps, slightly lower bitrate). Returns a note."""
    if src.stat().st_size <= LIMIT:
        shutil.copy(src, dst)
        return ""
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)],
                               capture_output=True, text=True).stdout or 1)
    vk = int((LIMIT * 8 * 0.94) / dur / 1000) - 128
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-c:v", "libx264", "-preset", "medium", "-b:v", f"{vk}k",
                    "-maxrate", f"{int(vk * 1.4)}k", "-bufsize", f"{vk * 2}k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                    "-movflags", "+faststart", str(dst)], check=True)
    return f"{src.name}: bản giao nén còn {dst.stat().st_size // 1024} KB ({vk} kbps) cho vừa giới hạn tải 10 MB; bản gốc giữ ở máy dựng." + \
        (" Video dài, chất lượng giảm rõ — nên giao bằng cách khác." if vk < 900 else "")


def _split(path: Path, size: int = LIMIT) -> list[str]:
    """Split a file into .partNN pieces under the upload limit (removes the original)."""
    if path.stat().st_size <= size:
        return [path.name]
    names, data = [], path.read_bytes()
    for k in range(0, len(data), size):
        part = path.with_name(f"{path.name}.part{k // size + 1:02d}")
        part.write_bytes(data[k:k + size]); names.append(part.name)
    path.unlink()
    return names


def _scenes(spec: dict, manifest: list) -> list[dict]:
    dur = {m["id"]: m for m in manifest}
    out = []
    for i, sc in enumerate(spec.get("scenes", [])):
        sid = sc.get("id", f"s{i+1:02d}")
        prm = sc.get("params", {})
        out.append({"id": sid, "type": sc.get("type"), "composition": prm.get("composition") or prm.get("scene") or "",
                    "narration": (sc.get("narration") or "").strip(), "start": round(dur.get(sid, {}).get("start", 0), 2),
                    "duration": round(dur.get(sid, {}).get("duration", 0), 2),
                    "transition": sc.get("transition", spec.get("transition")), "camera": sc.get("camera", spec.get("camera"))})
    return out


def pack(spec_path: Path, version: int = 1, code: str = "") -> Path:
    base = spec_path.parent
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    name = spec.get("output") or base.name
    work, out = base / "build", base / "output"
    dist = base / "dist"
    if dist.exists():
        shutil.rmtree(dist)
    (dist / "xuat-ban").mkdir(parents=True)
    (dist / "source").mkdir()
    pub, notes = [], []
    for f in sorted(out.glob(f"{name}*")):
        if f.suffix == ".mp4":
            n = _fit_mp4(f, dist / "xuat-ban" / f.name)
            if n: notes.append(n)
            pub.append(f.name)
        elif f.suffix in (".srt", ".jpg"):
            shutil.copy(f, dist / "xuat-ban" / f.name)
            pub.append(f.name)
    shutil.copy(spec_path, dist / "source" / "project.yaml")
    manifest = json.loads((work / "manifest.json").read_text()) if (work / "manifest.json").exists() else []
    scenes = _scenes(spec, manifest)
    (dist / "source" / "script.txt").write_text("\n\n".join(f"[{s['id']}] {s['narration']}" for s in scenes), encoding="utf-8")

    keys = json.loads((work / "tts_keys.json").read_text()) if (work / "tts_keys.json").exists() else {}
    with tarfile.open(dist / "source" / "build-cache.tar.gz", "w:gz") as tar:
        for f in sorted(work.iterdir()) if work.exists() else []:
            if f.is_file() and not f.name.endswith(SKIP):
                tar.add(f, arcname=f"build/{f.name}")
        for sid, k in keys.items():
            w = CACHE / "tts" / f"{k}.wav"
            if w.exists():
                tar.add(w, arcname=f"tts/{k}.wav")
        for d in ("input", "voice", "media"):
            if (base / d).exists():
                tar.add(base / d, arcname=d)

    cache_parts = _split(dist / "source" / "build-cache.tar.gz")
    total = round(sum(s["duration"] for s in scenes), 1)
    info = {"code": code, "title": spec.get("title", name), "slug": base.name, "version": version,
            "brand": spec.get("brand"), "format": spec.get("format", "landscape"), "style": spec.get("style"),
            "recipe": spec.get("recipe"), "duration_s": total, "packed_at": dt.datetime.now().isoformat(timespec="seconds"),
            "publish": pub, "cache_parts": cache_parts, "notes": notes, "scenes": scenes}
    (dist / "project.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")

    rows = "\n".join(f"| `{s['id']}` | {s['composition']} | {s['start']}s · {s['duration']}s | {s['narration'][:90]} |" for s in scenes)
    readme = f"""# {info['title']}

Mã dự án: **{code or '—'}** · phiên bản **v{version}** · {info['format']} · {total} giây · thương hiệu `{info['brand']}` · phong cách `{info['style']}`

## Thư mục
- `xuat-ban/` video, phụ đề .srt, contact sheet
- `source/project.yaml` storyboard (nguồn để sửa), `source/script.txt` lời dẫn từng cảnh
- `source/build-cache.tar.gz*` (có thể chia `.part01`, `.part02`…) cảnh đã render + giọng đã đọc (để sửa 1 cảnh không phải dựng lại tất cả)
- `project.json` thông tin máy đọc

## Cảnh
| Cảnh | Composition | Thời điểm | Lời dẫn |
|---|---|---|---|
{rows}

## Cách sửa (cho Claude)
Nói: **"sửa dự án {code or info['slug']}: <yêu cầu>"**. Claude chỉ cần đọc file này + `project.yaml`, không cần đọc lại cuộc chat:
1. Tải `source/project.yaml` và `source/build-cache.tar.gz` về `projects/{info['slug']}/`.
2. `python3 -m vagent.archive restore build-cache.tar.gz projects/{info['slug']}` (nếu có nhiều phần: tải hết `.partNN` cùng thư mục, lệnh tự ghép)
3. Sửa đúng cảnh trong `project.yaml` → `python3 -m vagent.build projects/{info['slug']}/project.yaml --only <cảnh>`
4. `python3 -m vagent.archive pack ... --version {version + 1} --code {code}` → tải lên thư mục này, ghi một dòng vào Sổ dự án.
"""
    (dist / "README.md").write_text(readme, encoding="utf-8")
    print(f"packed -> {dist}  ({total}s, {len(scenes)} cảnh, cache: {', '.join(cache_parts)})" + ("".join("\n  note: " + n for n in notes)))
    return dist


def restore(tgz: Path, project_dir: Path) -> None:
    project_dir.mkdir(parents=True, exist_ok=True)
    parts = sorted(tgz.parent.glob(tgz.name.split(".part")[0] + ".part*"))
    if parts:  # join .partNN pieces first
        joined = tgz.parent / tgz.name.split(".part")[0]
        joined.write_bytes(b"".join(p.read_bytes() for p in parts)); tgz = joined
    (CACHE / "tts").mkdir(parents=True, exist_ok=True)
    with tarfile.open(tgz) as tar:
        for m in tar.getmembers():
            if m.name.startswith("/") or ".." in Path(m.name).parts:
                continue  # never write outside the target
            dest = (CACHE if m.name.startswith("tts/") else project_dir)
            tar.extract(m, dest, filter="data")
    print(f"restored -> {project_dir}  (giọng đã đọc -> {CACHE / 'tts'})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pack"); p.add_argument("spec"); p.add_argument("--version", type=int, default=1); p.add_argument("--code", default="")
    r = sub.add_parser("restore"); r.add_argument("tgz"); r.add_argument("project_dir")
    a = ap.parse_args()
    if a.cmd == "pack":
        pack(Path(a.spec), a.version, a.code)
    else:
        restore(Path(a.tgz), Path(a.project_dir))
