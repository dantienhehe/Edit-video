"""Cắt tay theo từng câu (đã nghe/đối chiếu kịch bản) trên input/filled_x100.mp4, bỏ mọi tiếng thừa, sắp đúng thứ tự kịch bản,
nén khoảng lặng trong câu, rồi tăng tốc x1.3 → input/edit_x130.mp4 + lời đã căn (words_edit.json) + clips.json cho reel.yaml.
Mốc từ lấy từ ASR theo cụm ngắn (words_raw.json, theo giây video thô) — sherpa chạy cả file bị trôi ~1 s.
Chạy: python3 projects/86hsk-ueh-online/cut_edit.py"""
import json
import subprocess
from pathlib import Path

P = Path(__file__).resolve().parent
SRC = P / "input/filled_x100.mp4"
WORDS = []
for _w in json.loads((P / "words_raw.json").read_text()):  # 2 cụm ASR chồng mép → bỏ từ lặp lùi thời gian
    if not WORDS or _w["t0"] > WORDS[-1]["t0"] + 0.02: WORDS.append(_w)
SPEED = 1.3
GAP = 0.30      # khoảng lặng trong câu dài hơn thế thì cắt
KEEP = 0.12     # chừa lại bao nhiêu ở mỗi chỗ cắt trong câu

# (bắt đầu, kết thúc) theo giây video thô — thứ tự = thứ tự trong video. Bỏ: "hai" 0.4, lần nói đầu 7–14, "hai ba" 15,
# "…lại" 20–22, "một hai bạn" 58–60, "dạ" 73, câu "thứ tư" nói vấp 87.9–89.5, "ạ" 99.7, "này/hay" 133.6, im lặng 121–133.
RANGES = [
    ("hook",   1.45,   5.35),   # Sinh viên UEH muốn có CV nổi bật
    ("san",   16.40,  20.15),   # săn cơ hội thực tập tốt hay là muốn ứng tuyển vào các tập đoàn đa quốc gia
    ("hsk",   23.35,  34.00),   # Ngoài chuyên ngành … bài tập nhóm, thuyết trình
    ("hsk_b", 34.78,  47.45),   # (bỏ âm "deadline" nói nuốt, nghe như "ba" 34.3–34.7) và hàng loạt hoạt động khác … nhiều bạn sinh viên
    ("p1",    47.70,  57.80),   # Thứ nhất … lịch học trên trường
    ("p2",    60.40,  64.65),   # Thứ hai … chẳng khác gì học offline cả
    ("p2b",   65.40,  72.60),   # Mỗi buổi học … ngay trên lớp
    ("p3",    74.00,  78.25),   # Thứ ba … theo sát
    ("p3b",   79.75,  87.90),   # ("ừ" 79.1–79.7 bỏ) Tài liệu … trong quá trình học
    ("p4",    92.50,  99.62),   # Với phương pháp Domino … từng từ lẻ
    ("p5",   117.10, 121.20),   # Cuối cùng … rõ ràng  (đưa lên trước "Nhờ vậy" như kịch bản)
    ("kq",   104.75, 106.90),   # Nhờ vậy dù lựa chọn hình thức học online
    ("kq2",  111.75, 116.15),   # (bỏ 106.9–111.75: giọng nền chen, "được học online" lặp, vế "ẵm trọn 250+ HSK 3, HSK 4" bị chồng tiếng gốc)
                                #  sẵn sàng làm đẹp CV … mơ ước — con số 250+ giữ bằng chữ trên màn hình + Bảng vàng
    ("cta",  134.40, 145.00),   # Sinh viên UEH ơi … tháng này nè
]
BROLL = [(50.9, 58.1), (96.4, 100.5), (100.5, 108.6), (108.6, 117.1)]  # khung đã phủ B-roll trong filled_x100


def runs(a, b):
    ws = [w for w in WORDS if a - 0.05 <= w["t0"] < b]
    out, cur = [], None
    for w in ws:
        s, e = w["t0"] - 0.06, min(w["t1"], w["t0"] + 0.5) + 0.10  # từ dài bất thường = tiếng nền bị tính là tiếng nói
        if cur and s - cur[1] <= GAP: cur[1] = max(cur[1], e)
        else:
            if cur: out.append(cur)
            cur = [s, e]
    if cur: out.append(cur)
    if not out: return [[a, b]]
    out[0][0], out[-1][1] = a, b
    # nối khoảng lặng: giữ KEEP giây ở chỗ cắt
    res = [out[0]]
    for s, e in out[1:]:
        if s - res[-1][1] < KEEP: res[-1][1] = e
        else: res[-1][1] += KEEP / 2; res.append([s - KEEP / 2, e])
    return [(round(s, 3), round(e, 3)) for s, e in res]


def main():
    segs, labels = [], []
    for lab, a, b in RANGES:
        for s, e in runs(a, b):
            segs.append((s, e)); labels.append(lab)
    # thời gian ra (trước tăng tốc)
    t, outs = 0.0, []
    for s, e in segs:
        outs.append(t); t += e - s
    total = t / SPEED
    # lời đã căn theo thời gian ra
    words = []
    for (s, e), o in zip(segs, outs):
        for w in WORDS:
            if s <= w["t0"] < e:
                words.append({"w": w["w"], "t0": round((o + w["t0"] - s) / SPEED, 3),
                              "t1": round((o + min(w["t1"], e) - s) / SPEED, 3)})
    # mốc câu (để đặt clip + chuyển cảnh) và khung B-roll theo thời gian ra
    def to_out(x):
        for (s, e), o in zip(segs, outs):
            if s <= x <= e: return (o + x - s) / SPEED
        return None
    starts, seen = [], set()
    for lab, o in zip(labels, outs):
        if lab not in seen: seen.add(lab); starts.append((lab, round(o / SPEED, 3)))
    broll = []
    for a, b in BROLL:
        pts = [((o + max(a, s) - s) / SPEED, (o + min(b, e) - s) / SPEED) for (s, e), o in zip(segs, outs) if s < b and e > a]
        if pts: broll.append((round(min(p[0] for p in pts), 3), round(max(p[1] for p in pts), 3)))
    # dựng file: cắt từng đoạn (seek chính xác, mã hoá lại) → ghép → tăng tốc
    parts = P / "build/cut_parts"; parts.mkdir(parents=True, exist_ok=True)
    for f in parts.glob("*.mp4"): f.unlink()
    lst = []
    for i, (s, e) in enumerate(segs):
        d = e - s; f = parts / f"p{i:03d}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s:.3f}", "-i", str(SRC), "-t", f"{d:.3f}",
                        "-af", f"afade=t=in:d=0.012,afade=t=out:st={max(d - 0.02, 0):.3f}:d=0.02", "-r", "30",
                        "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                        "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(f).replace(".mp4", ".mkv")], check=True)
        lst.append(f"file '{str(f).replace('.mp4', '.mkv')}'\n")
    (parts / "list.txt").write_text("".join(lst))
    out = P / "input/edit_x130.mp4"; tmp = out.with_suffix(".tmp.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(parts / "list.txt"),
                    "-vf", f"setpts=PTS/{SPEED},fps=30", "-af", f"atempo={SPEED}",
                    "-c:v", "libx264", "-crf", "17", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", str(tmp)], check=True)
    tmp.rename(out)
    (P / "words_edit.json").write_text(json.dumps(words, ensure_ascii=False))
    (P / "build/clips.json").write_text(json.dumps({"total": total, "starts": starts, "broll": broll, "segs": len(segs)}, ensure_ascii=False, indent=1))
    # nạp lời vào cache của reel (tên theo kích thước + mtime file nguồn)
    st = out.stat(); cache = P / ".reel-cache"; cache.mkdir(exist_ok=True)
    (cache / f"{out.stem}.{st.st_size}.{int(st.st_mtime)}.words.json").write_text(json.dumps(words, ensure_ascii=False))
    print(f"✓ {out.name}: {len(segs)} đoạn, {total:.1f}s · câu: {starts} · B-roll: {broll}")


if __name__ == "__main__":
    main()
