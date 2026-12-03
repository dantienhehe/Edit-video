"""Tải footage từ link Google Drive (file hoặc thư mục) về `input/`.

    python3 -m vagent.fetch <link|id> [<link> ...] [-o projects/<slug>/input]

- File: tải thẳng qua `drive.usercontent.google.com/download?id=..&confirm=t` (vượt trang cảnh báo quét virus của file lớn),
  dự phòng bằng gdown.
- Thư mục: gdown.download_folder (tối đa ~50 file/thư mục, giới hạn của gdown).
- Link chưa chia sẻ công khai → báo rõ: đổi chia sẻ thành "Bất kỳ ai có đường liên kết".
In ra (và trả về) danh sách đường dẫn file đã tải.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import requests

PERM_MSG = ("không tải được {what} — có thể link chưa chia sẻ công khai. Mở Drive → Chia sẻ → Quyền truy cập chung → "
            "đổi thành \"Bất kỳ ai có đường liên kết\" (Người xem), rồi gửi lại link.")
UA = {"User-Agent": "Mozilla/5.0 (vagent.fetch)"}
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".mp3", ".wav", ".m4a", ".png", ".jpg", ".jpeg")


class FetchError(RuntimeError):
    pass


def parse(link: str) -> tuple[str, str]:
    """→ (kind 'file'|'folder', id). Nhận link file/thư mục/Docs, open?id=, uc?id=, hoặc id trần."""
    s = link.strip()
    if re.fullmatch(r"[\w-]{20,}", s): return "file", s
    m = re.search(r"/folders/([\w-]{10,})", s)
    if m: return "folder", m.group(1)
    m = re.search(r"/(?:file|document|presentation|spreadsheets)/d/([\w-]{10,})", s)
    if m: return "file", m.group(1)
    q = parse_qs(urlparse(s).query)
    if q.get("id"): return ("folder" if "folderview" in s else "file"), q["id"][0]
    raise FetchError(f"không nhận ra link Drive: {link}")


def _name_from(resp, fid: str) -> str:
    cd = resp.headers.get("content-disposition", "")
    m = re.search(r"filename\*=UTF-8''([^;]+)", cd) or re.search(r'filename="?([^";]+)"?', cd)
    if m:
        from urllib.parse import unquote
        return Path(unquote(m.group(1))).name
    return f"{fid}.mp4"


def fetch_file(fid: str, out_dir: Path, log=print) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    url = "https://drive.usercontent.google.com/download"
    params = {"id": fid, "export": "download", "confirm": "t"}
    try:
        r = requests.get(url, params=params, stream=True, timeout=60, headers=UA)
    except requests.RequestException as e:
        raise FetchError(f"không kết nối được Drive ({e}) — kiểm tra mạng / domain drive.usercontent.google.com") from e
    ctype = r.headers.get("content-type", "")
    if r.status_code in (401, 403, 404) or ("text/html" in ctype and "content-disposition" not in r.headers):
        body = r.text[:20000] if "text/html" in ctype else ""
        # trang xác nhận quét virus kiểu mới: form có uuid
        m = re.search(r'name="uuid" value="([^"]+)"', body)
        if m:
            params["uuid"] = m.group(1)
            r = requests.get(url, params=params, stream=True, timeout=60, headers=UA)
        else:
            try:  # dự phòng gdown
                import gdown
                p = gdown.download(id=fid, output=str(out_dir) + "/", quiet=True)
                if p: return Path(p)
            except Exception:  # noqa: BLE001
                pass
            raise FetchError(PERM_MSG.format(what=f"file {fid}"))
    if r.status_code != 200 or "content-disposition" not in r.headers:
        raise FetchError(PERM_MSG.format(what=f"file {fid}"))
    name = _name_from(r, fid)
    dst = out_dir / name
    tmp = dst.with_name(dst.name + ".part")
    total = int(r.headers.get("content-length") or 0)
    got = 0; last = 0
    with open(tmp, "wb") as f:
        for chunk in r.iter_content(1 << 20):
            f.write(chunk); got += len(chunk)
            if got - last > 50 << 20:
                log(f"  {name}: {got / 1048576:.0f}" + (f"/{total / 1048576:.0f}" if total else "") + " MB"); last = got
    tmp.replace(dst)
    log(f"✓ {dst} ({got / 1048576:.1f} MB)")
    return dst


def fetch_folder(fid: str, out_dir: Path, log=print) -> list[Path]:
    try:
        import gdown
    except ImportError as e:
        raise FetchError("cần gdown để tải thư mục: pip install --break-system-packages gdown") from e
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        files = gdown.download_folder(id=fid, output=str(out_dir), quiet=True, skip_download=True)
    except Exception as e:  # noqa: BLE001
        raise FetchError(PERM_MSG.format(what=f"thư mục {fid}") + f" ({type(e).__name__})") from e
    if not files:
        raise FetchError(PERM_MSG.format(what=f"thư mục {fid}") + " (hoặc thư mục trống)")
    out = []
    for gf in files:  # tải từng file bằng đường tải trực tiếp (vượt cảnh báo file lớn)
        rel = Path(gf.path)  # đường dẫn trong thư mục Drive
        if rel.suffix.lower() not in VIDEO_EXT:
            log(f"  bỏ qua {rel} (không phải video/âm thanh/ảnh)"); continue
        out.append(fetch_file(gf.id, out_dir / rel.parent, log))
    return out


def fetch(links, out_dir: Path, log=print) -> list[Path]:
    paths = []
    for ln in links:
        kind, fid = parse(ln)
        log(f"Drive {kind} {fid} → {out_dir}")
        paths += fetch_folder(fid, out_dir, log) if kind == "folder" else [fetch_file(fid, out_dir, log)]
    return paths


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vagent.fetch", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("links", nargs="+")
    ap.add_argument("-o", "--out", default="input")
    a = ap.parse_args(argv)
    try:
        ps = fetch(a.links, Path(a.out))
    except FetchError as e:
        print(f"✗ {e}", file=sys.stderr); sys.exit(2)
    for p in ps: print(p)


if __name__ == "__main__":
    main()
