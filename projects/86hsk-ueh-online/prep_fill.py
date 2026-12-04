"""Phủ 4 đoạn màn hình xám của video thô bằng B-roll (lớp học online HSK1 buổi 3, bảng vàng thành tích),
giữ nguyên tiếng, rồi tăng tốc x1.3 theo brief → input/filled_x130.mp4 (nguồn cho reel.yaml).
Chạy: python3 projects/86hsk-ueh-online/prep_fill.py"""
import subprocess
from pathlib import Path

P = Path(__file__).resolve().parent
RAW = P / "input/raw.mp4"
CLASS = P / "broll/hsk1_buoi3.mp4"
COVER = P.parents[1] / "brands/86hsk/raw/cover.png"
TMP = P / "broll/panels"; TMP.mkdir(parents=True, exist_ok=True)
RED = "0xB5110C"
SPEED = 1.3


def run(cmd):
    subprocess.run(cmd, check=True)


def class_panel(name, ss, dur, ff=1.0):
    """màn hình lớp online (webcam + slide) đặt giữa khung dọc nền đỏ thương hiệu; ff = tua nhanh"""
    out = TMP / f"{name}.mp4"
    vf = (f"setpts=(PTS-STARTPTS)/{ff},crop=1520:1060:200:0,scale=1040:-2,pad=iw+12:ih+12:6:6:white,"
          f"fps=30[p];color=c={RED}:s=1080x1920:r=30[bg];[bg][p]overlay=(W-w)/2:(H-h)/2-40:shortest=1,"
          f"zoompan=z='1+0.0009*on':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=30")
    run(["ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-t", f"{dur * ff + 0.5:.2f}", "-i", str(CLASS),
         "-filter_complex", vf, "-t", f"{dur:.2f}", "-an", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
         "-pix_fmt", "yuv420p", str(out)])
    return out


def image_panel(name, dur):
    """bảng vàng thành tích học viên (nửa phải ảnh cover) trên nền đỏ, zoom chậm"""
    out = TMP / f"{name}.mp4"
    vf = (f"crop=iw*0.48:ih:iw*0.52:0,scale=1080:-2[p];color=c={RED}:s=1080x1920:r=30[bg];"
          f"[bg][p]overlay=0:(H-h)/2-40,zoompan=z='1+0.0012*on':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=30")
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-t", f"{dur:.2f}", "-i", str(COVER), "-filter_complex", vf,
         "-t", f"{dur:.2f}", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(out)])
    return out


def freeze_panel(name, at, dur):
    """giữ khung hình người nói ngay sau đoạn xám, đẩy máy nhẹ"""
    out = TMP / f"{name}.mp4"
    png = TMP / f"{name}.png"
    run(["ffmpeg", "-v", "error", "-y", "-ss", str(at), "-i", str(RAW), "-frames:v", "1", str(png)])
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-t", f"{dur:.2f}", "-i", str(png), "-vf",
         "zoompan=z='1.06-0.0015*on':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=30",
         "-t", f"{dur:.2f}", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(out)])
    return out


# (bắt đầu, kết thúc) theo giây của video thô — đo bằng độ lệch chuẩn khung hình ≈ 0 (màn hình xám)
GAPS = [
    (50.9, 58.1, lambda d: class_panel("g1_lop_online", 2405, d)),           # "2 buổi/tuần, học tại nhà"
    (96.4, 105.6, None),                                                       # chia đôi bên dưới
    (110.4, 117.1, lambda d: image_panel("g4_bang_vang", d)),                  # "sẵn sàng làm đẹp CV… mức lương"
    (121.4, 133.6, lambda d: freeze_panel("g5_freeze", 133.7, d)),             # phần lớn im lặng, bị cắt; giữ đầu câu CTA
]
SPLIT = [(96.4, 100.5, lambda d: class_panel("g2_chu_han", 3604, d)),           # "học chữ Hán… theo hệ thống"
         (100.5, 105.6, lambda d: class_panel("g3_chua_bai", 6560, d, ff=12))]  # "nhờ vậy dù học online" (tua nhanh cô chữa bài)


def main():
    items = [(a, b, f) for a, b, f in GAPS if f] + SPLIT
    ins, chain, last = ["-i", str(RAW)], [], "[0:v]"
    for k, (a, b, f) in enumerate(items, 1):
        p = f(b - a)
        ins += ["-itsoffset", f"{a:.2f}", "-i", str(p)]
        nxt = f"[v{k}]"
        chain.append(f"{last}[{k}:v]overlay=0:0:eof_action=pass:enable='between(t,{a:.2f},{b:.2f})'{nxt}")
        last = nxt
    chain.append(f"{last}setpts=PTS/{SPEED}[vo];[0:a]atempo={SPEED}[ao]")
    out = P / "input/filled_x130.mp4"
    tmp = out.with_suffix(".tmp.mp4")
    run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(chain), "-map", "[vo]", "-map", "[ao]",
         "-r", "30", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", str(tmp)])
    tmp.rename(out)
    print("✓", out)


if __name__ == "__main__":
    main()
