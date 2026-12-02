"""Brand kits: brands/<name>/brand.yaml -> theme, fonts, logos, mascot, pronunciations.

Usage in project.yaml:
  brand: unigroup          # folder in brands/
  sub_brand: uniwrite      # optional; auto-detected from title/narration aliases if omitted
"""
from __future__ import annotations

import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .common import ROOT

BRANDS = ROOT / "brands"


@dataclass
class Brand:
    key: str
    dir: Path
    data: dict
    sub: str | None = None
    theme: dict = field(default_factory=dict)

    @property
    def font(self) -> str:
        return self.data.get("fonts", {}).get("family", "Be Vietnam Pro")

    @property
    def fonts_dir(self) -> Path:
        return self.dir / "fonts"

    @property
    def sub_data(self) -> dict:
        return self.data.get("sub_brands", {}).get(self.sub or "", {})

    @property
    def logo(self) -> Path | None:
        rel = self.sub_data.get("logo") or self.data.get("sub_brands", {}).get(self.key, {}).get("logo")
        return (self.dir / rel) if rel else None

    @property
    def pronunciations(self) -> dict:
        return self.data.get("pronunciations", {})

    def mascot(self, pose: str) -> Path:
        m = self.data["mascot"]
        return self.dir / m["dir"] / m["poses"].get(pose, pose if pose.endswith(".png") else f"{pose}.png")

    def allowed_colors(self) -> set[str]:
        p = self.data["palette"]
        cols = {v.upper() for k, v in p.items() if isinstance(v, str)}
        for lst in p.get("tints", {}).values():
            cols |= {c.upper() for c in lst}
        return cols

    def check_colors(self, *texts: str) -> list[str]:
        """Return hex colours used in templates/params that are NOT in the brand palette."""
        allowed = self.allowed_colors()
        bad = set()
        for t in texts:
            for c in re.findall(r"#[0-9A-Fa-f]{6}\b", t):
                if c.upper() not in allowed:
                    bad.add(c.upper())
        return sorted(bad)


def detect_sub_brand(data: dict, *texts: str) -> str | None:
    blob = " ".join(texts).lower()
    best, pos = None, 10 ** 9
    for key, sb in data.get("sub_brands", {}).items():
        for alias in sb.get("aliases", []) + [sb.get("display", key)]:
            i = blob.find(alias.lower())
            if i != -1 and i < pos and key != "unigroup":
                best, pos = key, i
    return best


def deep_merge(a: dict, b: dict) -> dict:
    """b wins; dicts merge recursively, everything else is replaced."""
    out = dict(a)
    for k, v in (b or {}).items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def read_brand(key: str) -> dict:
    """brand.yaml with `extends: <parent>` resolved (a brand family shares the parent's kit)."""
    data = yaml.safe_load((BRANDS / key / "brand.yaml").read_text(encoding="utf-8"))
    if data.get("extends"):
        data = deep_merge(read_brand(data["extends"]), data)
    return data


def load(key: str | None, sub: str | None = None, *texts: str) -> Brand | None:
    """key may be 'unigroup' or 'unigroup/uniwrite' (brand/sub-brand)."""
    if not key:
        return None
    if "/" in key:
        key, sub = key.split("/", 1)
    d = BRANDS / key
    data = read_brand(key)
    sub = sub or detect_sub_brand(data, *texts) or key
    sb = data.get("sub_brands", {}).get(sub, {})
    theme = dict(data.get("theme", {}))
    if sb.get("accent"):
        theme["accent"] = sb["accent"]
    theme.update(sb.get("theme", {}))
    return Brand(key, d, data, sub, theme)


def brand_voice(b: Brand | None) -> dict:
    """Default voice of the brand, overridden by the sub-brand's `voice`."""
    if not b:
        return {}
    return deep_merge(b.data.get("voice", {}), b.sub_data.get("voice", {}))


def sync_to_remotion(b: Brand, remotion_dir: Path) -> None:
    """Copy brand fonts/logos/mascot into the Remotion public/ folder (staticFile needs them there)."""
    dst = remotion_dir / "public" / "brands" / b.key
    for sub in ("fonts", "logos", "mascot", "people"):
        src = b.dir / sub
        if src.exists():
            shutil.copytree(src, dst / sub, dirs_exist_ok=True)


def install_fonts(b: Brand) -> None:
    """Make brand fonts visible to Manim/Pango (user font dir) — idempotent."""
    import platform
    import subprocess

    home = Path.home()
    target = home / ("Library/Fonts" if platform.system() == "Darwin" else ".local/share/fonts")
    target.mkdir(parents=True, exist_ok=True)
    changed = False
    for f in b.fonts_dir.glob("*.ttf"):
        if not (target / f.name).exists():
            shutil.copy(f, target / f.name)
            changed = True
    if changed and shutil.which("fc-cache"):
        subprocess.run(["fc-cache", "-f"], capture_output=True)
