"""Export the narration of a project, one block per scene, to paste into GenMax / ElevenLabs / any TTS website.

  python -m vagent.script projects/abstract-uniwrite/project.yaml
  -> projects/abstract-uniwrite/script_for_voice.txt

Then save each generated clip as <project>/voice/<scene id>.mp3 and set in project.yaml:
  voice: { engine: files, dir: voice }
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

from . import brand as brandmod
from .tts import apply_pronunciations


def main():
    spec_path = Path(sys.argv[1]).resolve()
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    b = brandmod.load(spec.get("brand"), spec.get("sub_brand"))
    pron = {**(b.pronunciations if b else {}), **(spec.get("pronunciations") or {})}
    out = [f"# {spec.get('title', '')}\n# Lưu mỗi đoạn thành file: voice/<ID>.mp3 (cùng một giọng, cùng tốc độ)\n"]
    for i, sc in enumerate(spec["scenes"]):
        t = (sc.get("narration") or "").strip()
        if not t:
            continue
        sid = sc.get("id", f"s{i+1:02d}")
        spoken = apply_pronunciations(t, pron)
        out.append(f"=== {sid} ===\n{t}\n" + (f"(nếu giọng đọc sai tên riêng, dán bản này: {spoken})\n" if spoken != t else ""))
    f = spec_path.parent / "script_for_voice.txt"
    f.write_text("\n".join(out), encoding="utf-8")
    print(f)


if __name__ == "__main__":
    main()
