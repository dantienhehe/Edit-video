"""Scaffold a new video project from a recipe.

  python3 -m vagent.new nckh-60s "Viết abstract 250 từ"                     # brand from the recipe
  python3 -m vagent.new acca-tip-30s "3 lỗi F7" --brand unigroup/unitutor
  python3 -m vagent.new --list

Creates projects/<slug>/ with project.yaml (recipe skeleton, TODOs to fill), brief.md, SOURCES.md, input/.
The build refuses to run while any TODO is left.
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from pathlib import Path

import yaml

from .common import ROOT

RECIPES = ROOT / "recipes"


def slugify(s: str) -> str:
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60] or "video"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("recipe", nargs="?")
    ap.add_argument("title", nargs="?")
    ap.add_argument("--brand")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args(argv)
    if a.list or not a.recipe:
        for f in sorted(RECIPES.glob("*.yaml")):
            r = yaml.safe_load(f.read_text(encoding="utf-8"))
            print(f"{r['name']:<18} {r.get('brand', '-'):<20} {r.get('style', '-'):<16} {r['description']}")
        return
    r = yaml.safe_load((RECIPES / f"{a.recipe}.yaml").read_text(encoding="utf-8"))
    title = a.title or "Video mới"
    d = ROOT / "projects" / slugify(title)
    if (d / "project.yaml").exists():
        sys.exit(f"Đã có {d}/project.yaml — sửa file đó, hoặc đặt tên khác.")
    (d / "input").mkdir(parents=True, exist_ok=True)
    spec = {"title": title, "recipe": r["name"], "brand": a.brand or r.get("brand"), "output": slugify(title).replace("-", "_"),
            "scenes": r.get("skeleton", [])}
    if not spec["brand"]:
        spec["brand"] = "TODO brand/sub-brand, ví dụ unigroup/uniwrite"
    head = (f"# {title}\n# Recipe: {r['name']} — {r['description']}\n# Style: {r.get('style')} · Lời dẫn: {r.get('words')} từ\n"
            f"# Quy tắc:\n" + "".join(f"#   {ln}\n" for ln in (r.get("rules") or "").strip().splitlines()) +
            "# Điền mọi TODO rồi chạy: python3 -m vagent.build " + str((d / 'project.yaml').relative_to(ROOT)) + "\n")
    (d / "project.yaml").write_text(head + yaml.safe_dump(spec, allow_unicode=True, sort_keys=False, width=160), encoding="utf-8")
    (d / "brief.md").write_text(f"# Brief — {title}\n\n- Người yêu cầu:\n- Người xem:\n- Mục tiêu / CTA:\n- Nội dung gốc: input/\n- Hạn:\n", encoding="utf-8")
    (d / "SOURCES.md").write_text("# Nguồn số liệu & trích dẫn\n\n| Cảnh | Thông tin | Nguồn (link) |\n|---|---|---|\n", encoding="utf-8")
    print(d / "project.yaml")


if __name__ == "__main__":
    main()
